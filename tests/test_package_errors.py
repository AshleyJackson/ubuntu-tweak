import unittest
from types import SimpleNamespace
from unittest.mock import patch

from ubuntutweak.utils import package


class TransactionFailed(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


class NotAuthorizedError(Exception):
    pass


class TestAptWorkerErrors(unittest.TestCase):
    def setUp(self):
        self.worker = object.__new__(package.AptWorker)
        self.aptdaemon = SimpleNamespace(errors=SimpleNamespace(
            TransactionFailed=TransactionFailed,
            NotAuthorizedError=NotAuthorizedError))

    def _handle(self, error):
        with patch.object(package, 'aptdaemon', self.aptdaemon), \
             patch.object(package, 'AptErrorDialog') as dialog_class, \
             patch.object(package.Gdk, 'threads_enter'), \
             patch.object(package.Gdk, 'threads_leave'):
            self.worker._on_error(error)
        return dialog_class

    def test_transaction_failure_displays_original_exception(self):
        error = TransactionFailed('failed', 'installation failed')
        dialog_class = self._handle(error)
        dialog_class.assert_called_once_with(error)
        dialog_class.return_value.run.assert_called_once()
        dialog_class.return_value.hide.assert_called_once()

    def test_unknown_failure_displays_wrapped_exception(self):
        dialog_class = self._handle(ValueError('unexpected failure'))
        wrapped = dialog_class.call_args.args[0]
        self.assertIsInstance(wrapped, TransactionFailed)
        self.assertEqual(package.ERROR_UNKNOWN, wrapped.code)
        self.assertEqual('unexpected failure', str(wrapped))
        dialog_class.return_value.run.assert_called_once()
        dialog_class.return_value.hide.assert_called_once()

    def test_unauthorized_does_not_show_error_dialog(self):
        dialog_class = self._handle(NotAuthorizedError('cancelled'))
        dialog_class.assert_not_called()

    def test_missing_aptdaemon_logs_error_without_dialog(self):
        error = ValueError('transaction failed')
        with patch.object(package, 'aptdaemon', None), \
             patch.object(package, 'AptErrorDialog') as dialog_class, \
             patch.object(package.log, 'error') as log_error, \
             patch.object(package.Gdk, 'threads_enter'), \
             patch.object(package.Gdk, 'threads_leave'):
            self.worker._on_error(error)
        dialog_class.assert_not_called()
        log_error.assert_called_once_with('Package transaction failed: %s', error)
