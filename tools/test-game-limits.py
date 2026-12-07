"""Run game-limit regression tests on the isolated background Android emulator."""
import os
import runpy
import subprocess
import time
import sys
import json
from pathlib import Path

config=runpy.run_path(str(Path(__file__).with_name('build-apk.py')))
ROOT,SDK,JDK,BT,PLATFORM,run=[config[x] for x in ('ROOT','SDK','JDK','BT','PLATFORM','run')]
work=ROOT/'.local/game-tests'
work.mkdir(exist_ok=True)
adb=SDK/'android-sdk/platform-tools/adb.exe'
def device(*args):
    result=subprocess.run([str(adb),'-s','emulator-5592',*args],capture_output=True,text=True,encoding='utf-8',timeout=60)
    if result.returncode: raise RuntimeError(result.stderr+result.stdout)
    return result.stdout
if 'emulator-5592' not in subprocess.check_output([str(adb),'devices'],text=True):
    log=open(work/'emulator.log','w')
    subprocess.Popen([str(SDK/'android-sdk/emulator/emulator.exe'),'-avd','AndroidApps','-port','5592','-no-window','-no-audio','-no-boot-anim','-no-snapshot-save'],
        env=dict(os.environ,ANDROID_AVD_HOME=str(SDK/'avd')),stdout=log,stderr=log,creationflags=0x08000000)
for attempt in range(90):
    try:
        if device('shell','getprop','sys.boot_completed').strip()=='1': break
    except Exception: pass
    time.sleep(1)
else: raise RuntimeError('Background emulator did not boot')
release=json.loads((ROOT/'output/update-manifest.json').read_text(encoding='utf-8-sig'))
device('install','-r',str(ROOT/'output'/release['apk']))
classes=work/'classes'; classes.mkdir(exist_ok=True)
sources=list((ROOT/'app/src').rglob('*.java'))+[ROOT/'tests/GameTests.java',ROOT/'tests/PermissionSettingsTests.java',ROOT/'tests/fixture/LimitActivity.java']
args=work/'javac.args'; args.write_text('\n'.join(str(p).replace('\\','/') for p in sources),encoding='utf-8')
run(JDK/'bin/javac.exe','-encoding','UTF-8','-source','8','-target','8','-classpath',PLATFORM,'-d',classes,'@'+str(args))
def package(name,manifest,files):
    dex=work/(name+'-dex'); dex.mkdir(exist_ok=True)
    arg=work/(name+'.args'); arg.write_text('\n'.join(str(p).replace('\\','/') for p in files),encoding='utf-8')
    run(BT/'d8.bat','--min-api','28','--lib',PLATFORM,'--output',dex,'@'+str(arg))
    run(BT/'aapt2.exe','link','-I',PLATFORM,'--manifest',manifest,'-o',work/(name+'.apk'))
    run(JDK/'bin/jar.exe','uf',work/(name+'.apk'),'-C',dex,'classes.dex')
    run(BT/'zipalign.exe','-f','4',work/(name+'.apk'),work/(name+'-aligned.apk'))
    run(BT/'apksigner.bat','sign','--ks',ROOT/'.local/personal-dashboard-release.jks','--ks-pass','pass:personal-dashboard-local','--ks-key-alias','personal-dashboard','--out',work/(name+'-signed.apk'),work/(name+'-aligned.apk'))
    print(device('install','-r',str(work/(name+'-signed.apk'))))
manifest=work/'AndroidManifest.xml'
manifest.write_text((ROOT/'tests/fixture/AndroidManifest.xml').read_text().replace('fixture.template','fixture.game'),encoding='utf-8')
package('fixture',manifest,[classes/'fixture/LimitActivity.class'])
package('tests',ROOT/'tests/AndroidManifest.xml',list((classes/'local/personaldashboard/mobile').glob('*Tests*.class')))
test='PermissionSettingsTests' if '--settings' in sys.argv else 'GameTests'
if test=='GameTests':
    device('shell','settings','put','secure','enabled_accessibility_services','null')
    time.sleep(1)
output=device('shell','am','instrument','-w','local.personaldashboard.mobile.tests/local.personaldashboard.mobile.'+test)
(work/'result.txt').write_text(output,encoding='utf-8'); print(output)
if 'INSTRUMENTATION_CODE: -1' not in output or 'PASS:' not in output: raise RuntimeError('Game regression tests failed')
