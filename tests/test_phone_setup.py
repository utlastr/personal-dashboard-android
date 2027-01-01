import base64
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import phone_control
import phone_setup


class ControlTests(unittest.TestCase):
    def test_adb_children_do_not_open_console_windows(self):
        listing = Mock(stdout='List of devices attached\ntest\tdevice\n')
        command = Mock(returncode=0, stdout=b'ok')
        with patch.object(phone_control.subprocess, 'run', side_effect=[listing, command]) as run:
            phone = phone_control.Phone('test')
            self.assertEqual(phone.adb('get-state'), b'ok')
        for call in run.call_args_list:
            self.assertEqual(call.kwargs['creationflags'], phone_control.NO_WINDOW)

    def phone(self, xml):
        phone = phone_control.Phone.__new__(phone_control.Phone)
        phone.serial = 'test'
        phone.tree = lambda: ET.fromstring(xml)
        phone.shell = Mock(return_value='')
        return phone

    def test_duplicate_labels_refuse_input(self):
        phone = self.phone('<hierarchy><node text="Install" clickable="true" enabled="true" bounds="[0,0][100,100]"/>'
                           '<node text="Install" clickable="true" enabled="true" bounds="[100,0][200,100]"/></hierarchy>')
        with self.assertRaises(RuntimeError):
            phone.click(text='Install')
        phone.shell.assert_not_called()

    def test_label_mode_targets_label_not_full_screen_ancestor(self):
        phone = self.phone('<hierarchy><node clickable="true" enabled="true" bounds="[0,0][1080,2412]">'
                           '<node text="file.yaml" enabled="true" bounds="[20,300][200,350]"/></node></hierarchy>')
        with self.assertRaises(RuntimeError):
            phone.click(text='file.yaml')
        phone.click(text='file.yaml', allow_label=True)
        phone.shell.assert_called_once_with('input', 'tap', '110', '325')

    def test_row_scope_does_not_select_other_profile_menu(self):
        phone = self.phone('<hierarchy><node><node text="original"/><node resource-id="menu" clickable="true" enabled="true" bounds="[0,0][50,50]"/></node>'
                           '<node><node text="managed"/><node resource-id="menu" clickable="true" enabled="true" bounds="[0,100][50,150]"/></node></hierarchy>')
        phone.click(resource='menu', within_text='managed')
        phone.shell.assert_called_once_with('input', 'tap', '25', '125')


class SetupTests(unittest.TestCase):
    def test_companion_separates_devices_and_ignores_untrusted_usb(self):
        companion = phone_setup.Companion()
        phones = {'a': Mock(serial='a'), 'b': Mock(serial='b')}
        phones['b'].shell.return_value = 'Result: Bundle[{accepted=true}]'
        state = {'requested': 4, 'acknowledged': 3}
        report = {'status': 'complete', 'checks': {'usage': True}}
        def repair(phone, value):
            if phone.serial == 'a':
                raise RuntimeError('device disconnected')
            return report
        listing = Mock(stdout='List of devices attached\na\tdevice\nb\tdevice\nc\tunauthorized\n')
        with patch.object(phone_setup.subprocess, 'run', return_value=listing), \
                patch.object(phone_setup, 'Phone', side_effect=lambda serial: phones[serial]) as selector, \
                patch.object(phone_setup, 'snapshot', return_value=state), \
                patch.object(phone_setup, 'repair', side_effect=repair):
            companion.poll()
        self.assertEqual(selector.call_count, 2)
        self.assertEqual(companion.seen, {'b'})
        self.assertIn('a', companion.retry)
        encoded = phones['b'].shell.call_args.args[-1]
        self.assertRegex(encoded, r'^report:s:[A-Za-z0-9+/=]+$')
        self.assertEqual(json.loads(base64.b64decode(encoded.split(':', 2)[2])), report)

    def test_current_permissions_do_not_write_system_settings(self):
        state = {'usage': True, 'permissions': {'recoveryGranted': True,
                 'backgroundAllowed': True, 'accessibilityGranted': True}}
        phone = Mock()
        with patch.object(phone_setup, 'snapshot', return_value=state):
            report = phone_setup.repair(phone, state)
        phone.shell.assert_not_called()
        phone.adb.assert_not_called()
        self.assertEqual(report['actions'], [])
        self.assertTrue(all(report['checks'].values()))

    def test_failed_permission_is_not_reported_as_repaired(self):
        state = {'usage': False, 'permissions': {'recoveryGranted': True,
                 'backgroundAllowed': True, 'accessibilityGranted': True}}
        phone = Mock()
        phone.shell.side_effect = RuntimeError('denied')
        with patch.object(phone_setup, 'snapshot', return_value=state):
            report = phone_setup.repair(phone, state)
        self.assertFalse(report['checks']['usage'])
        self.assertEqual(report['errors'], ['Usage access'])
        self.assertEqual(report['actions'], [])

    def test_snapshot_reads_one_json_payload(self):
        phone = Mock()
        phone.shell.return_value = 'Row: 0 payload=' + json.dumps({'requested': 9, 'acknowledged': 8})
        self.assertEqual(phone_setup.snapshot(phone)['requested'], 9)


if __name__ == '__main__':
    unittest.main()
