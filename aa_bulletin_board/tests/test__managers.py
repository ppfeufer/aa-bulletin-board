"""
Tests for aa_bulletin_board.managers
"""

# Third Party
from faker import Faker

# Alliance Auth
from allianceauth.groupmanagement.models import Group
from allianceauth.tests.auth_utils import AuthUtils
from allianceauth.utils.testing import NoSocketsTestCase

# AA Bulletin Board
from aa_bulletin_board.models import Bulletin
from aa_bulletin_board.tests.fixtures.randomise import random_id

fake = Faker()


class TestBulletinManagerUserHasAccess(NoSocketsTestCase):
    """
    Test access to the module
    """

    def setUp(self) -> None:
        """
        Set up test data for bulletin access tests, including users with and without access.

        :return:
        """

        super().setUp()

        self.group = Group.objects.create(name="Starfleet Officers")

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

        # User can manage bulletins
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

    def test_should_return_bulletin_for_user_with_perm_manage_bulletins(self) -> None:
        """
        Test that a user with "aa_bulletin_board.manage_bulletins" can see all bulletins

        :return:
        :rtype:
        """

        # given
        bulletin = Bulletin.objects.create(
            title="Deflector Operations",
            content=f"<p>{fake.sentence()}</p>",
            created_by=self.user_without_access,
        )

        # when
        result = Bulletin.objects.user_has_access(user=self.user_with_management_access)

        # then
        self.assertIn(member=bulletin, container=result)

    def test_should_return_restricted_bulletin_for_user_with_perm_manage_bulletins(
        self,
    ) -> None:
        """
        Test that a user with "aa_bulletin_board.manage_bulletins"
        can see all bulletins, even restricted

        :return:
        :rtype:
        """

        # given
        bulletin = Bulletin.objects.create(
            title="Deflector Operations",
            content=f"<p>{fake.sentence()}</p>",
            created_by=self.user_without_access,
        )
        bulletin.groups.add(self.group)

        # when
        result = Bulletin.objects.user_has_access(user=self.user_with_management_access)

        # then
        self.assertIn(member=bulletin, container=result)

    def test_should_return_bulletin_with_no_groups(self) -> None:
        """
        Test that any user with access can se non-restricted bulletins

        :return:
        :rtype:
        """

        # given
        bulletin = Bulletin.objects.create(
            title="Deflector Operations",
            content=f"<p>{fake.sentence()}</p>",
            created_by=self.user_without_access,
        )

        # when
        result = Bulletin.objects.user_has_access(user=self.user_with_basic_access)

        # then
        self.assertIn(member=bulletin, container=result)

    def test_should_return_bulletin_for_group_member(self) -> None:
        """
        Test that group restricted bulletins are visible for users who have this group

        :return:
        :rtype:
        """

        # given
        bulletin = Bulletin.objects.create(
            title="Deflector Operations",
            content=f"<p>{fake.sentence()}</p>",
            created_by=self.user_without_access,
        )
        bulletin.groups.add(self.group)
        self.user_without_access.groups.add(self.group)

        # when
        result = Bulletin.objects.user_has_access(user=self.user_without_access)

        # then
        self.assertIn(member=bulletin, container=result)

    def test_should_not_return_bulletin_for_non_group_member(self) -> None:
        """
        Test that group restricted bulletins are not visible for
        users who don't have this group

        :return:
        :rtype:
        """

        # given
        bulletin = Bulletin.objects.create(
            title="Deflector Operations",
            content=f"<p>{fake.sentence()}</p>",
            created_by=self.user_with_basic_access,
        )
        bulletin.groups.add(self.group)

        # when
        result = Bulletin.objects.user_has_access(user=self.user_with_basic_access)

        # then
        self.assertNotIn(member=bulletin, container=result)
