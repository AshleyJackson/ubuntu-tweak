import unittest
from unittest.mock import patch

import dbus
from defer import DeferredException

from ubuntutweak.policykit.widgets import PolkitAction


class TestPolkitAction(unittest.TestCase):
    @patch('ubuntutweak.policykit.widgets.dbus.Interface')
    @patch('ubuntutweak.policykit.widgets.dbus.SystemBus')
    def test_authorized_reply_completes_deferred(self, system_bus, interface):
        system_bus.return_value.get_unique_name.return_value = ':1.42'
        authority = interface.return_value
        result = PolkitAction('com.ubuntu-tweak.daemon').do_authenticate()
        self.assertFalse(result.called)

        call = authority.CheckAuthorization.call_args
        self.assertEqual(('system-bus-name', {'name': ':1.42'}), call.args[0])
        self.assertEqual('com.ubuntu-tweak.daemon', call.args[1])
        self.assertEqual(1, call.args[3])
        call.kwargs['reply_handler'](dbus.Struct(
            (True, False, dbus.Dictionary({}, signature='ss')),
            signature='bba{ss}'))
        self.assertTrue(result.called)
        self.assertIsNone(result.result)

    @patch('ubuntutweak.policykit.widgets.dbus.Interface')
    @patch('ubuntutweak.policykit.widgets.dbus.SystemBus')
    def test_denied_reply_completes_with_error(self, system_bus, interface):
        authority = interface.return_value
        result = PolkitAction('com.ubuntu-tweak.daemon').do_authenticate()
        authority.CheckAuthorization.call_args.kwargs['reply_handler'](
            (False, False, {}))
        self.assertTrue(result.called)
        self.assertIsInstance(result.result, DeferredException)
        with self.assertRaisesRegex(dbus.DBusException, 'not granted'):
            result.result.raise_exception()

    @patch('ubuntutweak.policykit.widgets.dbus.Interface')
    @patch('ubuntutweak.policykit.widgets.dbus.SystemBus')
    def test_dbus_error_completes_with_error(self, system_bus, interface):
        authority = interface.return_value
        result = PolkitAction('com.ubuntu-tweak.daemon').do_authenticate()
        authority.CheckAuthorization.call_args.kwargs['error_handler'](
            dbus.DBusException('authority unavailable'))
        self.assertTrue(result.called)
        self.assertIsInstance(result.result, DeferredException)
        with self.assertRaisesRegex(dbus.DBusException, 'authority unavailable'):
            result.result.raise_exception()

    @patch('ubuntutweak.policykit.widgets.dbus.SystemBus',
           side_effect=dbus.DBusException('bus unavailable'))
    def test_bus_connection_error_completes_with_error(self, system_bus):
        result = PolkitAction('com.ubuntu-tweak.daemon').do_authenticate()
        self.assertTrue(result.called)
        self.assertIsInstance(result.result, DeferredException)
        with self.assertRaisesRegex(dbus.DBusException, 'bus unavailable'):
            result.result.raise_exception()
