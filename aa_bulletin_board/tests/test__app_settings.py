"""
Test the settings
"""

# Django
from django.test import override_settings

# Alliance Auth
from allianceauth.utils.testing import NoSocketsTestCase

# AA Bulletin Board
from aa_bulletin_board.app_settings import debug_enabled


class TestDebugEnabled(NoSocketsTestCase):
    """
    Test the settings
    """

    @override_settings(DEBUG=True)
    def test_debug_enabled_with_debug_true(self) -> None:
        """
        Test debug_enabled with DEBUG = True

        :return:
        :rtype:
        """

        self.assertTrue(expr=debug_enabled())

    @override_settings(DEBUG=False)
    def test_debug_enabled_with_debug_false(self) -> None:
        """
        Test debug_enabled with DEBUG = False

        :return:
        :rtype:
        """

        self.assertFalse(expr=debug_enabled())
