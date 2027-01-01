"""USB Android operations with explicit device selection and fresh UI lookup."""
import argparse
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys
import xml.etree.ElementTree as ET

ADB = Path('D:/Users/KLEI/tmp/android-platform-tools/platform-tools/adb.exe')
NO_WINDOW = subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0


class Phone:
    def __init__(self, serial=None):
        listing = subprocess.run([str(ADB), 'devices'], capture_output=True,
                                 text=True, check=True, timeout=15, creationflags=NO_WINDOW).stdout
        devices = dict(line.split()[:2] for line in listing.splitlines()[1:]
                       if len(line.split()) >= 2)
        if serial is None:
            if len(devices) != 1:
                raise RuntimeError('Expected one phone; use --serial. Devices: ' + str(devices))
            serial = next(iter(devices))
        if devices.get(serial) != 'device':
            raise RuntimeError('Phone is not authorized/online: ' + str(devices.get(serial)))
        self.serial = serial

    def adb(self, *args, timeout=30):
        result = subprocess.run([str(ADB), '-s', self.serial, *args],
                                capture_output=True, timeout=timeout, creationflags=NO_WINDOW)
        if result.returncode:
            raise RuntimeError(result.stderr.decode('utf-8', errors='replace').strip()
                               or result.stdout.decode('utf-8', errors='replace').strip())
        return result.stdout

    def shell(self, *args):
        return self.adb('shell', shlex.join(args)).decode('utf-8', errors='replace')

    def tree(self):
        for _ in range(3):
            raw = self.adb('exec-out', 'uiautomator', 'dump', '/dev/tty', timeout=45)
            text = raw.decode('utf-8', errors='replace')
            start, end = text.find('<hierarchy'), text.rfind('</hierarchy>')
            if start < 0 or end < 0:
                continue
            root = ET.fromstring(text[start:end + len('</hierarchy>')])
            focus = re.search(r'mCurrentFocus=Window\{[^\n]*?u\d+ ([\w.]+)/',
                              self.shell('dumpsys', 'window'))
            if focus and any(n.get('package') == focus[1] for n in root.iter('node')):
                return root
        raise RuntimeError('No stable hierarchy matching the current focused window')

    def click(self, resource=None, text=None, description=None, allow_label=False, within_text=None):
        if not any((resource, text, description)):
            raise RuntimeError('Supply --id, --text or --description from the observed layout')
        root = self.tree()
        parents = {child: parent for parent in root.iter() for child in parent}
        scope = root
        if within_text is not None:
            labels = [n for n in root.iter('node') if n.get('text') == within_text]
            if len(labels) != 1:
                raise RuntimeError('Expected one scope label')
            scope = labels[0]
            while scope is not None:
                if any((resource is None or n.get('resource-id') == resource)
                       and (text is None or n.get('text') == text)
                       and (description is None or n.get('content-desc') == description)
                       for n in scope.iter('node')):
                    break
                scope = parents.get(scope)
            if scope is None:
                raise RuntimeError('No matching control within the observed row')
        matches = {}
        for node in scope.iter('node'):
            if resource is not None and node.get('resource-id') != resource:
                continue
            if text is not None and node.get('text') != text:
                continue
            if description is not None and node.get('content-desc') != description:
                continue
            target = node
            if not allow_label:
                while target is not None and target.get('clickable') != 'true':
                    target = parents.get(target)
                if target is not None and target is not node:
                    a = [int(n) for n in re.findall(r'\d+', target.get('bounds', ''))]
                    b = [int(n) for n in re.findall(r'\d+', node.get('bounds', ''))]
                    if len(a) == len(b) == 4 and a[3]-a[1] > 1000 and (a[2]-a[0])*(a[3]-a[1]) > 12*max(1,(b[2]-b[0])*(b[3]-b[1])):
                        target = None
            if target is not None and target.get('enabled') == 'true':
                matches[target.get('bounds')] = target
        if len(matches) != 1:
            raise RuntimeError('Expected one clickable match, got ' + str(len(matches)))
        bounds = next(iter(matches))
        coords = [int(n) for n in re.findall(r'\d+', bounds or '')]
        if len(coords) != 4 or coords[2] <= coords[0] or coords[3] <= coords[1]:
            raise RuntimeError('Invalid control bounds')
        self.shell('input', 'tap', str((coords[0] + coords[2]) // 2),
                   str((coords[1] + coords[3]) // 2))
        return {'clicked': True, 'bounds': bounds, 'serial': self.serial}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial')
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('status')
    layout = commands.add_parser('layout')
    layout.add_argument('--package')
    click = commands.add_parser('click')
    click.add_argument('--id')
    click.add_argument('--text')
    click.add_argument('--description')
    click.add_argument('--within-text')
    click.add_argument('--allow-label', action='store_true',
                       help='Tap the unique observed label when an OEM list omits clickable metadata')
    key = commands.add_parser('key')
    key.add_argument('keycode', choices=['KEYCODE_WAKEUP', 'KEYCODE_HOME', 'KEYCODE_BACK'])
    commands.add_parser('screenshot', help='Write PNG bytes to stdout, without saving a file')
    app = commands.add_parser('app', help='Open the package launcher activity')
    app.add_argument('package')
    typing = commands.add_parser('type', help='Replace a uniquely identified non-password text field')
    typing.add_argument('--id', required=True)
    typing.add_argument('value')
    scroll = commands.add_parser('scroll', help='Scroll a uniquely identified current scroll container')
    scroll.add_argument('--id', required=True)
    scroll.add_argument('direction', choices=['up', 'down'])
    push = commands.add_parser('push')
    push.add_argument('source')
    push.add_argument('destination')
    pull = commands.add_parser('pull')
    pull.add_argument('source')
    pull.add_argument('destination')
    args = parser.parse_args()
    phone = Phone(args.serial)
    if args.command == 'screenshot':
        sys.stdout.buffer.write(phone.adb('exec-out', 'screencap', '-p'))
        return
    if args.command == 'status':
        result = {'serial': phone.serial,
                  'model': phone.shell('getprop', 'ro.product.model').strip(),
                  'adb_enabled': phone.shell('settings', 'get', 'global', 'adb_enabled').strip(),
                  'focus': [line.strip() for line in phone.shell('dumpsys', 'window').splitlines()
                            if 'mCurrentFocus=' in line or 'mFocusedApp=' in line],
                  'keyguard': [line.strip() for line in phone.shell('dumpsys', 'window', 'policy').splitlines()
                               if 'showing=' in line],
                  'shared_storage_readable': phone.shell('sh', '-c',
                      'if test -r /sdcard/Download; then echo yes; else echo no; fi').strip() == 'yes'}
    elif args.command == 'layout':
        result = []
        for node in phone.tree().iter('node'):
            if args.package and node.get('package') != args.package:
                continue
            if any(node.get(k) for k in ['text', 'content-desc']) or node.get('clickable') == 'true':
                item = {k: node.get(k) for k in ['package', 'text', 'resource-id', 'content-desc',
                                                'clickable', 'enabled', 'bounds']}
                if node.get('password') == 'true':
                    item['text'] = '[redacted]'
                result.append(item)
    elif args.command == 'click':
        result = phone.click(args.id, args.text, args.description, args.allow_label, args.within_text)
    elif args.command == 'key':
        phone.shell('input', 'keyevent', args.keycode)
        result = {'sent': args.keycode, 'serial': phone.serial}
    elif args.command == 'app':
        if not re.fullmatch(r'[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)+', args.package):
            raise RuntimeError('Invalid package name')
        resolved = phone.shell('cmd', 'package', 'resolve-activity', '--brief',
                               '-a', 'android.intent.action.MAIN', '-c',
                               'android.intent.category.LAUNCHER', args.package)
        component = next((row.strip() for row in reversed(resolved.splitlines())
                          if '/' in row and ' ' not in row.strip()), None)
        if component is None:
            raise RuntimeError('No launcher activity for this package')
        result = {'output': phone.shell('am', 'start', '-W', '-n', component)}
    elif args.command == 'scroll':
        nodes = [n for n in phone.tree().iter('node') if n.get('resource-id') == args.id
                 and n.get('scrollable') == 'true' and n.get('enabled') == 'true']
        if len(nodes) != 1:
            raise RuntimeError('Expected one current scroll container')
        b = [int(n) for n in re.findall(r'\d+', nodes[0].get('bounds', ''))]
        if len(b) != 4 or b[2] <= b[0] or b[3] <= b[1]:
            raise RuntimeError('Invalid scroll container bounds')
        x = (b[0] + b[2]) // 2
        top, bottom = b[1] + (b[3]-b[1]) // 4, b[3] - (b[3]-b[1]) // 4
        start, end = (bottom, top) if args.direction == 'up' else (top, bottom)
        phone.shell('input', 'swipe', str(x), str(start), str(x), str(end), '400')
        result = {'scrolled': args.direction, 'serial': phone.serial}
    elif args.command == 'type':
        if not args.value.isascii() or '%' in args.value or any(ord(c) < 32 for c in args.value):
            raise RuntimeError('ADB text entry supports printable ASCII without percent signs only')
        phone.click(resource=args.id, allow_label=True)
        fields = [n for n in phone.tree().iter('node') if n.get('focused') == 'true'
                  and n.get('resource-id') == args.id and n.get('password') != 'true'
                  and n.get('class', '').endswith('EditText')]
        if len(fields) != 1:
            raise RuntimeError('Expected one focused non-password EditText')
        previous = fields[0].get('text', '')
        if len(previous) > 1024:
            raise RuntimeError('Text field is too large to safely replace')
        phone.shell('input', 'keyevent', 'KEYCODE_MOVE_END')
        if previous:
            phone.shell('input', 'keyevent', *(['KEYCODE_DEL'] * len(previous)))
        if args.value:
            phone.shell('input', 'text', args.value.replace(' ', '%s'))
        result = {'typed': True, 'serial': phone.serial}
    else:
        result = {'output': phone.adb(args.command, args.source, args.destination).decode('utf-8', errors='replace')}
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, subprocess.SubprocessError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
