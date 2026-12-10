import io
import logging
import unittest

from ubuntutweak.common import debug


class TestLoggingConfiguration(unittest.TestCase):
    def setUp(self):
        self.root_logger = logging.getLogger()
        self.previous_root_level = self.root_logger.level
        self.previous_console_level = debug.TweakLogger.CONSOLE_LEVEL

    def tearDown(self):
        self.root_logger.setLevel(self.previous_root_level)
        debug._set_console_level(self.previous_console_level)

    def _logger_with_captured_console(self, name):
        logger = logging.getLogger(name)
        console = next(handler for handler in logger.handlers
                       if handler is not debug.TweakLogger.LOG_FILE_HANDLER)
        stream = io.StringIO()
        previous_stream = console.stream
        console.setStream(stream)
        self.addCleanup(console.setStream, previous_stream)
        return logger, stream

    def test_default_console_logging_shows_info_and_higher(self):
        logger, stream = self._logger_with_captured_console(
            'tests.default_console_logging')

        debug.configure_logging()
        logger.debug('debug should be hidden')
        logger.info('info should be visible')

        output = stream.getvalue()
        self.assertIn('info should be visible', output)
        self.assertNotIn('debug should be hidden', output)

    def test_debug_option_shows_debug_console_logging(self):
        logger, stream = self._logger_with_captured_console(
            'tests.debug_console_logging')

        debug.configure_logging(debug=True)
        logger.debug('debug should be visible')

        self.assertIn('debug should be visible', stream.getvalue())
