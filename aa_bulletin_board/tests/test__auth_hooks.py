"""
Test auth_hooks
"""

# Standard Library
import importlib
import sys
import typing
from http import HTTPStatus

# Django
from django.urls import reverse

# Alliance Auth
from allianceauth.tests.auth_utils import AuthUtils
from allianceauth.utils.testing import NoSocketsTestCase

# AA Bulletin Board
from aa_bulletin_board.tests.fixtures.randomise import random_id


class TestAaBulletinBoardMenuItemRender(NoSocketsTestCase):
    """
    Test the app hook into allianceauth
    """

    def setUp(self) -> None:
        """
        Setup test parameters.

        :return:
        """

        super().setUp()

        # User cannot access bulletins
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

        # User can access bulletins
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
        self.user_with_basic_access = AuthUtils.add_permissions_to_user(
            perms=[
                AuthUtils.get_permission_by_name(perm="aa_bulletin_board.basic_access")
            ],
            user=self.user_with_basic_access,
        )

        self.html_menu = f"""
            <li class="d-flex flex-wrap m-2 p-2 pt-0 pb-0 mt-0 mb-0 me-0 pe-0">
                <i class="nav-link fa-solid fa-clipboard-list fa-fw align-self-center me-3 "></i>
                <a class="nav-link flex-fill align-self-center me-auto" href="{reverse(viewname='aa_bulletin_board:dashboard')}">
                    Bulletin Board
                </a>
            </li>
        """

    def login(self, user):
        """
        Login a test user

        :param user:
        :type user:
        :return:
        :rtype:
        """

        self.client.force_login(user=user)

    def test_render_hook_success(self) -> None:
        """
        Test should show the link to the app in the navigation to user with access

        :return:
        :rtype:
        """

        self.login(user=self.user_with_basic_access)

        response = self.client.get(path=reverse(viewname="authentication:dashboard"))

        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)
        self.assertContains(response=response, text=self.html_menu, html=True)

    def test_render_hook_fail(self) -> None:
        """
        Test should not show the link to the app in the
        navigation to user without access

        :return:
        :rtype:
        """

        self.login(user=self.user_without_access)

        response = self.client.get(path=reverse(viewname="authentication:dashboard"))

        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)
        self.assertNotContains(response=response, text=self.html_menu, html=True)

    def test_type_checking_block_imports_wsgi_request_when_enabled(self):
        """
        Ensure that when typing.TYPE_CHECKING is True at import time the
        module-level name `WSGIRequest` is present in the `auth_hooks`
        module namespace.

        :return:
        """

        module_name = "aa_bulletin_board.auth_hooks"
        orig_module = sys.modules.get(module_name)
        orig_flag = typing.TYPE_CHECKING

        try:
            # Ensure django is available for this check, otherwise skip.
            try:
                # Django
                import django.core.handlers.wsgi  # noqa: F401
            except Exception:
                self.skipTest(
                    reason="Django WSGIRequest unavailable in this environment"
                )

            if module_name in sys.modules:
                del sys.modules[module_name]

            typing.TYPE_CHECKING = True
            mod = importlib.import_module(name=module_name)

            self.assertTrue(expr=hasattr(mod, "WSGIRequest"))
        finally:
            typing.TYPE_CHECKING = orig_flag
            if orig_module is not None:
                sys.modules[module_name] = orig_module
            else:
                sys.modules.pop(module_name, None)

    def test_type_checking_block_does_not_import_wsgi_request_when_disabled(self):
        """
        Ensure that when typing.TYPE_CHECKING is False at import time the
        module-level name `WSGIRequest` is not present in the `auth_hooks`
        module namespace.

        :return:
        """

        module_name = "aa_bulletin_board.auth_hooks"
        orig_module = sys.modules.get(module_name)
        orig_flag = typing.TYPE_CHECKING

        try:
            if module_name in sys.modules:
                del sys.modules[module_name]

            typing.TYPE_CHECKING = False
            mod = importlib.import_module(name=module_name)

            self.assertFalse(expr=hasattr(mod, "WSGIRequest"))
        finally:
            typing.TYPE_CHECKING = orig_flag
            if orig_module is not None:
                sys.modules[module_name] = orig_module
            else:
                sys.modules.pop(module_name, None)
