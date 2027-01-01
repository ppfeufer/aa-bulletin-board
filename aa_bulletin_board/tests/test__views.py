"""
Tests for aa_bulletin_board.views
"""

# Standard Library
import ast
from http import HTTPStatus
from pathlib import Path

# Third Party
from django_webtest import WebTest
from faker import Faker

# Django
from django.contrib.messages import get_messages
from django.urls import reverse

# Alliance Auth
from allianceauth.groupmanagement.models import Group
from allianceauth.tests.auth_utils import AuthUtils
from allianceauth.utils.testing import NoSocketsTestCase

# AA Bulletin Board
from aa_bulletin_board.helper.string import string_cleanup
from aa_bulletin_board.models import Bulletin
from aa_bulletin_board.tests.fixtures.randomise import random_id

fake = Faker()


class TestViewsTypeCheckingBlock(NoSocketsTestCase):
    """
    Tests for the TYPE_CHECKING block in aa_bulletin_board.views.
    """

    @staticmethod
    def _get_type_checking_node() -> ast.If:
        """
        Retrieves the AST node corresponding to the TYPE_CHECKING block in views.py.

        :return: The AST If node for the TYPE_CHECKING block.
        :rtype: ast.If
        """

        source_path = Path(__file__).parents[1] / "views.py"
        module = ast.parse(source=source_path.read_text(encoding="utf-8"))

        for node in ast.walk(module):
            if (
                isinstance(node, ast.If)
                and isinstance(node.test, ast.Name)
                and node.test.id == "TYPE_CHECKING"
            ):
                return node

        raise AssertionError("TYPE_CHECKING block not found in views.py")

    def test_should_import_type_checking_names_when_enabled(self) -> None:
        """
        Tests that the TYPE_CHECKING block imports the expected names when enabled.

        :return:
        """

        node = self._get_type_checking_node()
        namespace = {"TYPE_CHECKING": True}

        exec(
            compile(
                source=ast.Module(body=[node], type_ignores=[]),
                filename="aa_bulletin_board/views.py",
                mode="exec",
            ),
            namespace,
        )

        self.assertIn(member="WSGIRequest", container=namespace)
        self.assertIn(member="HttpResponse", container=namespace)
        self.assertIn(member="HttpResponseRedirect", container=namespace)

    def test_should_not_import_type_checking_names_when_disabled(self) -> None:
        """
        Tests that the TYPE_CHECKING block does not import the expected names when disabled.

        :return:
        """

        node = self._get_type_checking_node()
        namespace = {"TYPE_CHECKING": False}

        exec(
            compile(
                source=ast.Module(body=[node], type_ignores=[]),
                filename="aa_bulletin_board/views.py",
                mode="exec",
            ),
            namespace,
        )

        self.assertNotIn(member="WSGIRequest", container=namespace)
        self.assertNotIn(member="HttpResponse", container=namespace)
        self.assertNotIn(member="HttpResponseRedirect", container=namespace)


class BulletinUITestMixin:
    """
    Mixin class providing setup for bulletin UI tests, including users with different access levels.
    """

    def setUp(self) -> None:
        """
        Sets up the test environment for bulletin UI tests, including creating users with different access levels.

        :return:
        """

        super().setUp()

        self.group = Group.objects.create(name="Starfleet Officers")
        self.user_without_access = AuthUtils.create_user(
            username="William Riker",
            disconnect_signals=True,
        )
        AuthUtils.add_main_character_2(
            user=self.user_without_access,
            name="William Riker",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )
        self.user_with_basic_access = AuthUtils.create_user(
            username="Jean-Luc Picard",
            disconnect_signals=True,
        )
        AuthUtils.add_main_character_2(
            user=self.user_with_basic_access,
            name="Jean-Luc Picard",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )
        basic_permission = AuthUtils.get_permission_by_name(
            perm="aa_bulletin_board.basic_access"
        )
        self.user_with_basic_access = AuthUtils.add_permissions_to_user(
            perms=[basic_permission],
            user=self.user_with_basic_access,
        )
        self.user_with_management_access = AuthUtils.create_user(
            username="Benjamin Sisko",
            disconnect_signals=True,
        )
        AuthUtils.add_main_character_2(
            user=self.user_with_management_access,
            name="Benjamin Sisko",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )
        self.user_with_management_access = AuthUtils.add_permissions_to_user(
            perms=[
                AuthUtils.get_permission_by_name(perm="aa_bulletin_board.basic_access"),
                AuthUtils.get_permission_by_name(
                    perm="aa_bulletin_board.manage_bulletins"
                ),
            ],
            user=self.user_with_management_access,
        )


class TestDashboard(BulletinUITestMixin, WebTest):
    """
    Tests for the dashboard view of the bulletin board.
    """

    def test_should_show_dashboard(self) -> None:
        """
        Tests that the dashboard page is shown for users with basic access.

        :return:
        """

        self.app.set_user(user=self.user_with_basic_access)

        page = self.app.get(
            url=reverse(viewname="aa_bulletin_board:dashboard"),
        )

        self.assertEqual(first=page.status_code, second=HTTPStatus.OK)

    def test_should_forbid_dashboard_without_basic_access(self) -> None:
        """
        Tests that the dashboard page is forbidden for users without basic access.

        :return:
        """

        self.app.set_user(user=self.user_without_access)

        page = self.app.get(
            url=reverse(viewname="aa_bulletin_board:dashboard"),
            status=HTTPStatus.FORBIDDEN,
        )

        self.assertEqual(first=page.status_code, second=HTTPStatus.FORBIDDEN)


class TestViewBulletin(BulletinUITestMixin, WebTest):
    """
    Tests for viewing individual bulletins.
    """

    def test_should_show_bulletin_page(self) -> None:
        """
        Tests that the bulletin page is shown for users with basic access.

        :return:
        """

        bulletin = Bulletin.objects.create(
            title="Priority Directive",
            content=f"<p>{fake.sentence()}</p>",
            created_by=self.user_with_basic_access,
        )
        self.app.set_user(user=self.user_with_basic_access)

        page = self.app.get(
            url=reverse(
                viewname="aa_bulletin_board:view_bulletin",
                args=[bulletin.slug],
            ),
        )

        self.assertEqual(first=page.status_code, second=HTTPStatus.OK)
        self.assertTemplateUsed(
            response=page,
            template_name="aa_bulletin_board/bulletin.html",
        )

    def test_should_redirect_when_bulletin_does_not_exist(self) -> None:
        """
        Tests that the user is redirected when trying to view a non-existent bulletin.

        :return:
        """

        self.app.set_user(user=self.user_with_basic_access)

        page = self.app.get(
            url=reverse(
                viewname="aa_bulletin_board:view_bulletin",
                args=["unknown-bulletin"],
            ),
        )

        self.assertEqual(first=page.status_code, second=HTTPStatus.FOUND)
        self.assertRedirects(response=page, expected_url="/bulletin-board/")


class TestCreateBulletin(BulletinUITestMixin, WebTest):
    """
    Tests for creating bulletins.
    """

    def test_should_show_create_bulletin_page(self) -> None:
        """
        Tests that the create bulletin page is shown for users with management access.

        :return:
        """

        self.app.set_user(user=self.user_with_management_access)

        page = self.app.get(
            url=reverse(viewname="aa_bulletin_board:create_bulletin"),
        )

        self.assertEqual(first=page.status_code, second=HTTPStatus.OK)
        self.assertTemplateUsed(
            response=page,
            template_name="aa_bulletin_board/edit-bulletin.html",
        )

    def test_should_clean_content_on_creation(self) -> None:
        """
        Tests that the content is cleaned when creating a bulletin.

        :return:
        """

        self.app.set_user(user=self.user_with_management_access)
        page = self.app.get(
            url=reverse(viewname="aa_bulletin_board:create_bulletin"),
        )
        dirty_message = (
            '<script>alert("test")</script>'
            '<p style="color:red" onclick="alert(2)">Live long and prosper</p>'
        )
        cleaned_message = string_cleanup(string=dirty_message)

        form = page.forms["aa-bulletin-board-bulletin-form"]
        form["title"] = "Directive Cleanup"
        form["content"] = dirty_message
        csrf_token = form["csrfmiddlewaretoken"].value
        self.app.set_cookie(name="csrftoken", value=csrf_token)

        form.submit().follow()

        bulletin = Bulletin.objects.last()
        self.assertEqual(first=bulletin.content, second=cleaned_message)

    def test_should_return_form_for_invalid_submission(self) -> None:
        """
        Tests that the form is returned when an invalid submission is made.

        :return:
        """

        self.app.set_user(user=self.user_with_management_access)
        page = self.app.get(
            url=reverse(viewname="aa_bulletin_board:create_bulletin"),
        )

        form = page.forms["aa-bulletin-board-bulletin-form"]
        form["content"] = "Live long and prosper"
        csrf_token = form["csrfmiddlewaretoken"].value
        self.app.set_cookie(name="csrftoken", value=csrf_token)

        page = form.submit()

        self.assertEqual(first=page.status_code, second=HTTPStatus.OK)
        self.assertTemplateUsed(
            response=page,
            template_name="aa_bulletin_board/edit-bulletin.html",
        )


class TestEditBulletin(BulletinUITestMixin, WebTest):
    """
    Tests for editing bulletins.
    """

    def test_should_show_edit_bulletin_page(self) -> None:
        """
        Tests that the edit bulletin page is shown for users with management access.

        :return:
        """

        bulletin = Bulletin.objects.create(
            title="Priority Directive",
            content=f"<p>{fake.sentence()}</p>",
            created_by=self.user_with_basic_access,
        )
        self.app.set_user(user=self.user_with_management_access)

        page = self.app.get(
            url=reverse(
                viewname="aa_bulletin_board:edit_bulletin",
                args=[bulletin.slug],
            ),
        )

        self.assertEqual(first=page.status_code, second=HTTPStatus.OK)
        self.assertTemplateUsed(
            response=page,
            template_name="aa_bulletin_board/edit-bulletin.html",
        )

    def test_should_redirect_when_bulletin_does_not_exist(self) -> None:
        """
        Tests that the user is redirected when trying to edit a non-existent bulletin.

        :return:
        """

        self.app.set_user(user=self.user_with_management_access)

        page = self.app.get(
            url=reverse(
                viewname="aa_bulletin_board:edit_bulletin",
                args=["unknown-bulletin"],
            ),
        )

        self.assertEqual(first=page.status_code, second=HTTPStatus.FOUND)
        self.assertRedirects(response=page, expected_url="/bulletin-board/")

    def test_should_clean_content_on_edit(self) -> None:
        """
        Tests that the content is cleaned when editing a bulletin.

        :return:
        """

        bulletin = Bulletin.objects.create(
            title="Priority Directive",
            content=f"<p>{fake.sentence()}</p>",
            created_by=self.user_with_basic_access,
        )
        self.app.set_user(user=self.user_with_management_access)
        page = self.app.get(
            url=reverse(
                viewname="aa_bulletin_board:edit_bulletin",
                args=[bulletin.slug],
            ),
        )
        dirty_message = (
            '<script>alert("test")</script>'
            '<p style="color:red" onclick="alert(2)">Live long and prosper</p>'
        )
        cleaned_message = string_cleanup(string=dirty_message)

        form = page.forms["aa-bulletin-board-bulletin-form"]
        form["title"] = "Directive Cleanup"
        form["content"] = dirty_message
        csrf_token = form["csrfmiddlewaretoken"].value
        self.app.set_cookie(name="csrftoken", value=csrf_token)

        form.submit().follow()

        bulletin.refresh_from_db()
        self.assertEqual(first=bulletin.content, second=cleaned_message)

    def test_should_return_form_for_invalid_submission(self) -> None:
        """
        Tests that the form is returned when an invalid submission is made.

        :return:
        """

        bulletin = Bulletin.objects.create(
            title="Priority Directive",
            content=f"<p>{fake.sentence()}</p>",
            created_by=self.user_with_basic_access,
        )
        self.app.set_user(user=self.user_with_management_access)
        page = self.app.get(
            url=reverse(
                viewname="aa_bulletin_board:edit_bulletin",
                args=[bulletin.slug],
            ),
        )

        form = page.forms["aa-bulletin-board-bulletin-form"]
        form["title"] = ""
        form["content"] = "Live long and prosper"
        csrf_token = form["csrfmiddlewaretoken"].value
        self.app.set_cookie(name="csrftoken", value=csrf_token)

        page = form.submit()

        self.assertEqual(first=page.status_code, second=HTTPStatus.OK)
        self.assertTemplateUsed(
            response=page,
            template_name="aa_bulletin_board/edit-bulletin.html",
        )


class TestRemoveBulletin(NoSocketsTestCase):
    """
    Tests for removing bulletins.
    """

    def setUp(self) -> None:
        """
        Sets up the test case with users having management access and without access.

        :return:
        """

        super().setUp()

        self.user_with_management_access = AuthUtils.create_user(
            username="Benjamin Sisko",
            disconnect_signals=True,
        )
        AuthUtils.add_main_character_2(
            user=self.user_with_management_access,
            name="Benjamin Sisko",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )
        self.user_with_management_access = AuthUtils.add_permissions_to_user(
            perms=[
                AuthUtils.get_permission_by_name(perm="aa_bulletin_board.basic_access"),
                AuthUtils.get_permission_by_name(
                    perm="aa_bulletin_board.manage_bulletins"
                ),
            ],
            user=self.user_with_management_access,
        )
        self.user_without_access = AuthUtils.create_user(
            username="William Riker",
            disconnect_signals=True,
        )
        AuthUtils.add_main_character_2(
            user=self.user_without_access,
            name="William Riker",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )

    def test_should_remove_bulletin(self) -> None:
        """
        Tests that a bulletin can be successfully removed by a user with management access.

        :return:
        """

        bulletin_title = "Deflector Operations"
        bulletin = Bulletin.objects.create(
            title=bulletin_title,
            content=f"<p>{fake.sentence()}</p>",
            created_by=self.user_without_access,
        )
        self.client.force_login(user=self.user_with_management_access)

        response = self.client.get(
            path=reverse(
                viewname="aa_bulletin_board:remove_bulletin",
                args=[bulletin.slug],
            ),
        )
        messages = list(get_messages(request=response.wsgi_request))

        self.assertEqual(first=response.status_code, second=HTTPStatus.FOUND)
        self.assertRedirects(response=response, expected_url="/bulletin-board/")
        self.assertEqual(first=len(messages), second=1)
        self.assertEqual(
            first=str(messages[0]),
            second=f'Bulletin "{bulletin_title}" deleted.',
        )

    def test_should_warn_when_bulletin_does_not_exist(self) -> None:
        """
        Tests that a warning message is shown when attempting to remove a non-existent bulletin.

        :return:
        """

        self.client.force_login(user=self.user_with_management_access)

        response = self.client.get(
            path=reverse(
                viewname="aa_bulletin_board:remove_bulletin",
                args=["unknown-bulletin"],
            ),
        )
        messages = list(get_messages(request=response.wsgi_request))

        self.assertEqual(first=response.status_code, second=HTTPStatus.FOUND)
        self.assertRedirects(response=response, expected_url="/bulletin-board/")
        self.assertEqual(first=len(messages), second=1)
        self.assertEqual(
            first=str(messages[0]),
            second="The bulletin you are trying to delete does not exist.",
        )
