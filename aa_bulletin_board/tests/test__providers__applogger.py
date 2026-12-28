"""
Tests for aa_bulletin_board.providers.applogger
"""

# Standard Library
import importlib
import logging
import sys
import typing

# Alliance Auth
from allianceauth.utils.testing import NoSocketsTestCase

# AA Bulletin Board
from aa_bulletin_board import __title__
from aa_bulletin_board.providers.applogger import AppLogger


class TestAppLoggerProcess(NoSocketsTestCase):
    """
    Test the AppLogger provider.
    """

    def test_adds_prefix_to_log_message(self):
        """
        Tests that the AppLogger correctly adds a prefix to log messages.

        :return:
        :rtype:
        """

        logger = logging.getLogger(name="starfleet_logger")
        app_logger = AppLogger(my_logger=logger)

        with self.assertLogs(logger="starfleet_logger", level="INFO") as log:
            app_logger.info("Starfleet systems operational")

        self.assertIn(
            member=f"[{__title__}] Starfleet systems operational",
            container=log.output[0],
        )

    def test_handles_empty_message(self):
        """
        Tests that the AppLogger handles an empty log message correctly.

        :return:
        :rtype:
        """

        logger = logging.getLogger(name="starfleet_logger")
        app_logger = AppLogger(my_logger=logger)

        with self.assertLogs(logger="starfleet_logger", level="INFO") as log:
            app_logger.info("")

        self.assertIn(member=f"[{__title__}] ", container=log.output[0])

    def test_type_checking_block_imports_typing_names_when_enabled(self):
        """
        Ensure that when typing.TYPE_CHECKING is True at import time, the
        module-level names `Any` and `MutableMapping` are present in the
        module namespace.

        :return:
        """

        module_name = "aa_bulletin_board.providers.applogger"
        orig_module = sys.modules.get(module_name)
        orig_flag = typing.TYPE_CHECKING

        try:
            if module_name in sys.modules:
                del sys.modules[module_name]

            typing.TYPE_CHECKING = True
            mod = importlib.import_module(name=module_name)

            self.assertTrue(expr=hasattr(mod, "Any"))
            self.assertTrue(expr=hasattr(mod, "MutableMapping"))
        finally:
            typing.TYPE_CHECKING = orig_flag
            if orig_module is not None:
                sys.modules[module_name] = orig_module
            else:
                sys.modules.pop(module_name, None)

    def test_type_checking_block_does_not_import_typing_names_when_disabled(self):
        """
        Ensure that when typing.TYPE_CHECKING is False at import time, the
        module-level names `Any` and `MutableMapping` are not present in the
        module namespace.

        :return:
        """

        module_name = "aa_bulletin_board.providers.applogger"
        orig_module = sys.modules.get(module_name)
        orig_flag = typing.TYPE_CHECKING

        try:
            if module_name in sys.modules:
                del sys.modules[module_name]

            typing.TYPE_CHECKING = False
            mod = importlib.import_module(name=module_name)

            self.assertFalse(expr=hasattr(mod, "Any"))
            self.assertFalse(expr=hasattr(mod, "MutableMapping"))
        finally:
            typing.TYPE_CHECKING = orig_flag
            if orig_module is not None:
                sys.modules[module_name] = orig_module
            else:
                sys.modules.pop(module_name, None)
