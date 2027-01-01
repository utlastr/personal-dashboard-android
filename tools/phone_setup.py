"""Idempotent USB setup checks used by the Dashboard desktop service."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

from phone_control import ADB, NO_WINDOW, Phone

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = 'local.personaldashboard.mobile'
AUTHORITY = 'content://' + PACKAGE + '.setup'
REMOTE_PROFILE = '/sdcard/Download/PersonalDashboard-Tokyo-Only.yaml'


def snapshot(phone):
    output = phone.shell('content', 'query', '--uri', AUTHORITY + '/state')
    prefix = 'payload='
    if prefix not in output:
        raise RuntimeError('Dashboard 0.1.19 or later is required')
    return json.loads(output.partition(prefix)[2].strip())


def repair(phone, state):
    actions, errors = [], []
    permissions = state.get('permissions', {})
    operations = []
    if not state.get('usage'):
        operations.append(('Usage access', ('cmd', 'appops', 'set', PACKAGE, 'GET_USAGE_STATS', 'allow')))
    if not permissions.get('recoveryGranted'):
        operations.append(('Dashboard recovery permission', ('pm', 'grant', PACKAGE, 'android.permission.WRITE_SECURE_SETTINGS')))
    if not permissions.get('backgroundAllowed'):
        operations.append(('Dashboard background exemption', ('dumpsys', 'deviceidle', 'whitelist', '+' + PACKAGE)))
    for label, command in operations:
        try:
            output = phone.shell(*command)
            if any(word in output.lower() for word in ('exception', 'error:', 'denied')):
                raise RuntimeError('Android denied the operation')
            actions.append(label)
        except Exception:
            errors.append(label)
    refreshed = snapshot(phone)
    if state.get('manual') and not refreshed.get('permissions', {}).get('accessibilityGranted'):
        from phone_permissions import enable_accessibility
        if enable_accessibility(phone):
            actions.append('Dashboard accessibility')
        else:
            errors.append('Dashboard accessibility needs normal system confirmation')
        refreshed = snapshot(phone)
    checks = {'usage': bool(refreshed.get('usage')),
              'recovery': bool(refreshed.get('permissions', {}).get('recoveryGranted')),
              'background': bool(refreshed.get('permissions', {}).get('backgroundAllowed')),
              'accessibility': bool(refreshed.get('permissions', {}).get('accessibilityGranted'))}
    proxy = {'status': 'Clash configuration is not available on the dashboard PC.', 'verified': False}
    profile = ROOT / '.local/mobile-proxy/Tokyo-Only.yaml'
    if state.get('manual'):
        prepared = subprocess.run([sys.executable, str(ROOT/'tools/prepare-mobile-proxy.py')],
                                  capture_output=True, text=True, timeout=30, creationflags=NO_WINDOW)
        if prepared.returncode:
            return {'checked': int(time.time()*1000), 'status': 'Phone permission check complete.',
                    'checks': checks, 'actions': actions, 'errors': errors,
                    'proxy': {'verified': False, 'status': 'Could not prepare the approved PC proxy configuration.'}}
    if profile.is_file() and state.get('clashInstalled'):
        expected = hashlib.sha256(profile.read_bytes()).hexdigest()
        try:
            actual = phone.shell('sha256sum', REMOTE_PROFILE).split()[0]
        except Exception:
            actual = ''
        if actual != expected:
            phone.adb('push', str(profile), REMOTE_PROFILE)
        actual = phone.shell('sha256sum', REMOTE_PROFILE).split()[0]
        if actual != expected:
            raise RuntimeError('Phone proxy file verification failed')
        proxy = {'status': 'Tokyo/Japan rules copied and verified. Clash activation needs verification.',
                 'fileVerified': True, 'verified': False, 'sha256': expected}
        if state.get('manual'):
            from clash_phone_setup import ensure
            try:
                proxy.update(ensure(phone))
            except Exception as error:
                proxy['status'] = 'Clash check needs attention: ' + str(error)[:200]
        else:
            proxy['status'] = 'Tokyo/Japan rules staged. Use Check for updates while unlocked to verify Clash.'
    return {'checked': int(time.time() * 1000), 'status':
            'USB check complete.' if all(checks.values()) and not errors else 'USB check complete; some phone permissions need attention.',
            'checks': checks, 'actions': actions, 'errors': errors, 'proxy': proxy,
            'deferred': proxy.get('deferred', False)}


class Companion:
    def __init__(self):
        self.seen = set()
        self.retry = {}

    def poll(self):
        listing = subprocess.run([str(ADB), 'devices'], capture_output=True, text=True,
                                 check=True, timeout=15, creationflags=NO_WINDOW).stdout
        online = {row.split()[0] for row in listing.splitlines()[1:]
                  if len(row.split()) >= 2 and row.split()[1] == 'device'}
        for serial in sorted(online):
            if time.monotonic() < self.retry.get(serial, 0):
                continue
            try:
                phone = Phone(serial)
                state = snapshot(phone)
                request = state.get('requested', 0)
                if serial in self.seen and request <= state.get('acknowledged', 0):
                    continue
                report = repair(phone, state)
                result = phone.shell('content', 'call', '--uri', AUTHORITY,
                                     '--method', 'acknowledge', '--arg', str(request),
                                     '--extra', 'report:s:' + base64.b64encode(
                                         json.dumps(report, separators=(',', ':')).encode()).decode())
                if 'accepted=true' not in result:
                    raise RuntimeError('Dashboard did not acknowledge USB checks')
                if report.get('deferred'):
                    self.retry[serial] = time.monotonic() + 60
                    continue
                self.seen.add(serial)
                self.retry.pop(serial, None)
            except Exception as error:
                # A missing/old APK or locked device must not stop checks for other phones.
                reason = str(error).splitlines()[0][:180] if str(error) else type(error).__name__
                print('USB setup pending: ' + serial + ' (' + reason + ')', file=sys.stderr, flush=True)
                self.retry[serial] = time.monotonic() + 60
        self.seen.intersection_update(online)
        self.retry = {key: value for key, value in self.retry.items() if key in online}


def main():
    phone = Phone(sys.argv[1] if len(sys.argv) > 1 else None)
    state = snapshot(phone)
    print(json.dumps(repair(phone, state), ensure_ascii=True, indent=2))


if __name__ == '__main__':
    main()
