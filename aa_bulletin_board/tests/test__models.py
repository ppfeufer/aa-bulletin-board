"""
Tests for aa_bulletin_board.models
"""

# Third Party
from faker import Faker

# Alliance Auth
from allianceauth.tests.auth_utils import AuthUtils
from allianceauth.utils.testing import NoSocketsTestCase

# AA Bulletin Board
from aa_bulletin_board.models import Bulletin, get_sentinel_user
from aa_bulletin_board.tests.fixtures.randomise import random_id

fake = Faker()


class TestGetSentinelUser(NoSocketsTestCase):
    """
    Tests for the get_sentinel_user function.
    """

    def test_should_create_user_when_it_does_not_exist(self) -> None:
        """
        Test that the sentinel user is created if it does not exist.

        :return:
        """

        user = get_sentinel_user()

        self.assertEqual(first=user.username, second="deleted")

    def test_should_return_user_when_it_does(self) -> None:
        """
        Test that the sentinel user is returned if it already exists.

        :return:
        """

        AuthUtils.create_user(username="deleted")

        user = get_sentinel_user()

        self.assertEqual(first=user.username, second="deleted")


class TestBulletinSave(NoSocketsTestCase):
    """
    Tests for the save method of the Bulletin model.
    """

    def setUp(self) -> None:
        """
        Set up test data for bulletin save tests, including a user.

        :return:
        """

        super().setUp()
        self.user = AuthUtils.create_user(
            username="William Riker",
            disconnect_signals=True,
        )
        AuthUtils.add_main_character_2(
            user=self.user,
            name="William Riker",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )

    def test_should_clean_content(self) -> None:
        """
        Test that the content of the bulletin is cleaned of potentially harmful HTML.

        :return:
        """

        bulletin = Bulletin.objects.create(
            title="Unknown Bulletin",
            content=(
                '<p onclick="alert(1)">Live long and prosper</p>'
                "<script>alert(1)</script>"
            ),
            created_by=self.user,
        )

        self.assertEqual(
            first=bulletin.content,
            second="<p>Live long and prosper</p>",
        )

    def test_should_translate_russian_letters_in_slug(self) -> None:
        """
        Test that Russian letters in the bulletin title are correctly transliterated in the slug.

        :return:
        """

        bulletin = Bulletin.objects.create(
            title="дрифтерке, рорки в док",
            content=f"<p>{fake.sentence()}</p>",
            created_by=self.user,
        )

        self.assertEqual(first=bulletin.slug, second="drifterke-rorki-v-dok")


class TestGetBulletinSlugFromTitle(NoSocketsTestCase):
    """
    Tests for generating unique slugs from bulletin titles.
    """

    def setUp(self) -> None:
        """
        Set up test data for generating unique slugs, including a user.

        :return:
        """

        super().setUp()

        self.user = AuthUtils.create_user(
            username="Jean-Luc Picard",
            disconnect_signals=True,
        )
        AuthUtils.add_main_character_2(
            user=self.user,
            name="Jean-Luc Picard",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )

    def test_should_create_unique_slugs(self) -> None:
        """
        Test that unique slugs are generated for bulletins with the same title.

        :return:
        """

        bulletin = Bulletin.objects.create(
            title="Priority Directive",
            content=f"<p>{fake.sentence()}</p>",
            created_by=self.user,
        )
        bulletin_2 = Bulletin.objects.create(
            title="Priority Directive",
            content=f"<p>{fake.sentence()}</p>",
            created_by=self.user,
        )
        bulletin_3 = Bulletin.objects.create(
            title="Priority Directive",
            content=f"<p>{fake.sentence()}</p>",
            created_by=self.user,
        )

        self.assertEqual(first=bulletin.slug, second="priority-directive")
        self.assertEqual(first=bulletin_2.slug, second="priority-directive-1")
        self.assertEqual(first=bulletin_3.slug, second="priority-directive-2")


class TestBulletinStr(NoSocketsTestCase):
    """
    Tests for the string representation of the Bulletin model.
    """

    def test_should_return_bulletin_title(self) -> None:
        """
        Test that the string representation of the bulletin returns its title.

        :return:
        """

        bulletin = Bulletin(title="Priority Directive")

        self.assertEqual(first=str(bulletin), second="Priority Directive")
