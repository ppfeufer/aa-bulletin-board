"""
Tests for aa_bulletin_board.helper.string
"""

# Alliance Auth
from allianceauth.utils.testing import NoSocketsTestCase

# AA Bulletin Board
from aa_bulletin_board.helper.string import string_cleanup


class TestStringCleanup(NoSocketsTestCase):
    """
    Tests for the string_cleanup function.
    """

    def test_should_clean_stored_xss_payloads(self) -> None:
        """
        Test that the string_cleanup function removes potentially harmful HTML attributes and tags from a string.

        :return:
        """

        dirty_message = (
            '<img src="x" onerror="alert(1)">'
            '<a href="javascript:alert(1)" onclick="alert(2)">Live long</a>'
            '<iframe src="https://example.com"></iframe>'
            '<svg onload="alert(3)"></svg>'
            '<p style="color:red" onclick="alert(4)">and prosper</p>'
        )

        cleaned_message = string_cleanup(string=dirty_message)

        self.assertNotIn(member="onerror", container=cleaned_message)
        self.assertNotIn(member="onclick", container=cleaned_message)
        self.assertNotIn(member="javascript:", container=cleaned_message)
        self.assertNotIn(member="iframe", container=cleaned_message)
        self.assertNotIn(member="svg", container=cleaned_message)
        self.assertNotIn(member="style=", container=cleaned_message)
        self.assertIn(member="Live long", container=cleaned_message)
        self.assertIn(member="and prosper", container=cleaned_message)
