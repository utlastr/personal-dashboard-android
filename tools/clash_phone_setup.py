"""Manage only Dashboard's own Clash file profile through the normal Android UI."""
import json
from pathlib import Path
import subprocess
import sys
import time
from phone_control import NO_WINDOW

PACKAGE = 'com.github.metacubex.clash.meta'
PROFILE = 'PD-Tokyo-Japan'
ID = PACKAGE + ':id/'
ROOT = Path(__file__).resolve().parents[1]


def labels(phone):
    return [n.get('text', '') for n in phone.tree().iter('node')]


def click(phone, **selector):
    for attempt in range(3):
        try:
            return phone.click(**selector)
        except RuntimeError:
            if attempt == 2:
                raise
            time.sleep(.5)


def launch(phone, package):
    output = phone.shell('cmd', 'package', 'resolve-activity', '--brief', '-a',
                         'android.intent.action.MAIN', '-c', 'android.intent.category.LAUNCHER', package)
    component = next((row.strip() for row in reversed(output.splitlines())
                      if '/' in row and ' ' not in row.strip()), None)
    if component is None:
        raise RuntimeError('Application launcher not found')
    phone.shell('am', 'start', '-W', '-n', component)


def ensure(phone):
    policy = phone.shell('dumpsys', 'window', 'policy')
    if 'showing=true' in policy:
        return {'verified': False, 'deferred': True, 'status': 'Unlock the phone to complete Clash setup.'}
    focus = phone.shell('dumpsys', 'window')
    if not any(package + '/' in focus for package in (PACKAGE, 'local.personaldashboard.mobile')):
        return {'verified': False, 'deferred': True,
                'status': 'Open Dashboard to complete the requested Clash check.'}
    try:
        launch(phone, PACKAGE)
        if 'Profile' not in labels(phone):
            # Never navigate an unknown editor or confirmation dialog blindly.
            raise RuntimeError('Clash is not on its main screen')
        click(phone, text='Profile')
        existing = PROFILE in labels(phone)
        if existing:
            click(phone, resource=ID+'menu_view', within_text=PROFILE)
            click(phone, text='Edit')
        else:
            click(phone, resource=ID+'add_view')
            click(phone, text='Import from File')
        click(phone, text='Browse Files')
        click(phone, resource=ID+'menu_view', within_text='Configuration.yaml')
        click(phone, text='Import')
        if 'PersonalDashboard-Tokyo-Only.yaml' not in labels(phone):
            click(phone, description='Show roots', allow_label=True)
            click(phone, text='Download')
        click(phone, text='PersonalDashboard-Tokyo-Only.yaml')
        if 'Configuration.yaml' not in labels(phone):
            raise RuntimeError('Configuration import did not finish')
        phone.shell('input', 'keyevent', 'KEYCODE_BACK')
        if not existing:
            click(phone, text='New Profile')
            result = subprocess.run([sys.executable, str(ROOT/'tools/phone_control.py'),
                                     '--serial', phone.serial, 'type', '--id', ID+'text_field', PROFILE],
                                    capture_output=True, text=True, timeout=45, creationflags=NO_WINDOW)
            if result.returncode:
                raise RuntimeError('Could not name the managed Clash profile')
            click(phone, text='OK')
        click(phone, description='Save')
        click(phone, text=PROFILE)
        phone.shell('input', 'keyevent', 'KEYCODE_BACK')
        main = labels(phone)
        if PROFILE+' Activated' not in main:
            raise RuntimeError('Clash did not activate the managed profile')
        if 'Rule Mode' not in main:
            raise RuntimeError('Clash mode override must be set to Rule')
        if 'Stopped' in main:
            click(phone, text='Stopped')
        click(phone, text='Logs')
        logs, responses = [], {}
        for host in ('chatgpt.com', 'claude.ai', 'www.bilibili.com', 'www.taptap.cn'):
            try:
                responses[host] = phone.shell('curl', '--proxy', 'http://127.0.0.1:7890',
                    '--max-time', '5', '--retry', '2', '--retry-all-errors', '--retry-delay', '2',
                    '-sS', '-o', '/dev/null', '-w', '%{http_code}', 'https://'+host).strip()
            except RuntimeError:
                responses[host] = 'unavailable'
            logs.extend(labels(phone))
        expected = {'chatgpt.com': 'using Tokyo-Only[', 'claude.ai': 'using Tokyo-Only[',
                    'www.bilibili.com': 'using DIRECT', 'www.taptap.cn': 'using DIRECT'}
        matched = {host: any(host+':443' in row and rule in row for row in logs)
                   for host, rule in expected.items()}
        try:
            trace = phone.shell('curl', '--proxy', 'http://127.0.0.1:7890', '--max-time', '5',
                                '--retry', '2', '--retry-all-errors', '--retry-delay', '2',
                                '-sS', 'https://www.cloudflare.com/cdn-cgi/trace')
        except RuntimeError:
            trace = ''
        exit_info = dict(row.split('=', 1) for row in trace.splitlines() if '=' in row)
        good = all(matched.values()) and exit_info.get('loc') == 'JP'
        return {'verified': good, 'routingVerified': all(matched.values()),
                'profile': PROFILE, 'matched': matched, 'responses': responses,
                'country': exit_info.get('loc', ''), 'colo': exit_info.get('colo', ''),
                'checked': int(time.time()*1000),
                'status': 'AI uses Tokyo/Japan rules; domestic checks use DIRECT. Exit: Japan.' if good
                          else 'Routing rules verified; exit check unavailable.' if all(matched.values())
                          else 'Profile activated; some routing or exit checks need attention.'}
    finally:
        launch(phone, 'local.personaldashboard.mobile')
