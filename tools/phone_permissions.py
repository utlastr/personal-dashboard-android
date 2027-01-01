"""Enable Dashboard's own accessibility service using normal Android settings."""
from clash_phone_setup import click, labels, launch

PACKAGE = 'local.personaldashboard.mobile'
TITLE = 'Personal Dashboard App Limits'


def enable_accessibility(phone):
    if 'showing=true' in phone.shell('dumpsys', 'window', 'policy'):
        return False
    if PACKAGE+'/' not in phone.shell('dumpsys', 'window'):
        return False
    try:
        for attempt in range(2):
            phone.shell('am', 'start', '-W', '-a', 'android.settings.ACCESSIBILITY_SETTINGS')
            visible = labels(phone)
            service_page = TITLE in visible and any(n.get('resource-id') == 'android:id/switch_widget'
                                                      for n in phone.tree().iter('node'))
            if not service_page:
                if 'Downloaded apps' in visible:
                    try:
                        click(phone, text='Downloaded apps')
                    except RuntimeError:
                        pass
                click(phone, text=TITLE)
            if 'App was denied access' in labels(phone):
                click(phone, text='Close')
                phone.shell('am', 'start', '-W', '-a', 'android.settings.APPLICATION_DETAILS_SETTINGS',
                            '-d', 'package:'+PACKAGE)
                click(phone, description='More options')
                click(phone, text='Allow restricted settings')
                continue
            root = phone.tree()
            if TITLE not in [n.get('text') for n in root.iter('node')]:
                return False
            switches = [n for n in root.iter('node') if n.get('resource-id') == 'android:id/switch_widget']
            if len(switches) != 1:
                return False
            if switches[0].get('checked') != 'true':
                click(phone, resource='android:id/switch_widget')
                click(phone, text='Allow')
            return True
        return False
    except RuntimeError:
        return False
    finally:
        launch(phone, PACKAGE)
