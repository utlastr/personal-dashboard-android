"""Build the signed Android APK without PowerShell. Uses the existing local SDK/key."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import uuid
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SDK = Path('D:/Users/KLEI/tmp/keep-analysis-tools')
JDK = SDK / 'jdk21/jdk-21.0.12.1+1'
BT = SDK / 'build-tools35/android-15'
PLATFORM = SDK / 'platform35/android-35/android.jar'
ENV = dict(os.environ, JAVA_HOME=str(JDK))
ENV['PATH'] = str(JDK / 'bin') + os.pathsep + ENV['PATH']

def run(*args):
    subprocess.run([str(x) for x in args], check=True, env=ENV)

def build():
    work = ROOT / '.local' / ('build-' + uuid.uuid4().hex[:8])
    for folder in ('classes', 'dex', 'aligned', 'assets'):
        (work / folder).mkdir(parents=True)
    shutil.copytree(ROOT / 'app/assets', work / 'assets', dirs_exist_ok=True)
    front = Path('D:/Users/KLEI/Projects/PC/personal-dashboard')
    asset = work / 'assets/dashboard'
    for folder in ('js', 'css', 'fonts', 'health-plus', 'stopwatch'):
        shutil.copytree(front / folder, asset / folder, dirs_exist_ok=True)
    for name in ('index.html', 'dark.css', 'logo.png', 'manifest.json', 'activity-performance.js',
                 'activity-privacy.js', 'activity-privacy.css', 'icon-client.js', 'browser-public-suffix.js', 'browser-url-identity.js'):
        shutil.copy2(front / name, asset / name)
    for path in asset.rglob('*'):
        if path.suffix in ('.js', '.html'):
            path.write_text(path.read_text(encoding='utf-8-sig').replace('http://127.0.0.1:5611', 'http://127.0.0.1:5667'), encoding='utf-8')
    shutil.copy2(ROOT / 'vendor/aw-android/LICENSE', asset / 'MPL-2.0.txt')
    sources = list((ROOT / 'app/src').rglob('*.java'))
    args = work / 'javac.args'
    args.write_text('\n'.join('"' + str(p).replace('\\', '/') + '"' for p in sources), encoding='utf-8')
    run(JDK / 'bin/javac.exe', '-encoding', 'UTF-8', '-source', '8', '-target', '8', '-classpath', PLATFORM, '-d', work / 'classes', '@' + str(args))
    dexargs = work / 'd8.args'
    dexargs.write_text('\n'.join(str(p).replace('\\', '/') for p in (work / 'classes').rglob('*.class')), encoding='utf-8')
    run(BT / 'd8.bat', '--min-api', '28', '--lib', PLATFORM, '--output', work / 'dex', '@' + str(dexargs))
    run(BT / 'aapt2.exe', 'compile', '--dir', ROOT / 'app/res', '-o', work / 'res.zip')
    run(BT / 'aapt2.exe', 'link', '-o', work / 'unsigned.apk', '-I', PLATFORM, '--manifest', ROOT / 'app/AndroidManifest.xml', work / 'res.zip')
    with zipfile.ZipFile(work / 'unsigned.apk', 'a', zipfile.ZIP_DEFLATED) as apk:
        apk.write(work / 'dex/classes.dex', 'classes.dex')
        for path in (work / 'assets').rglob('*'):
            if path.is_file(): apk.write(path, path.relative_to(work).as_posix())
        for abi in ('arm64-v8a', 'x86_64'):
            apk.write(ROOT / 'app/lib' / abi / 'libaw_server.so', 'lib/' + abi + '/libaw_server.so')
    manifest = ET.parse(ROOT / 'app/AndroidManifest.xml').getroot()
    ns = '{http://schemas.android.com/apk/res/android}'
    name, code = manifest.attrib[ns + 'versionName'], int(manifest.attrib[ns + 'versionCode'])
    output = ROOT / 'output' / ('PersonalDashboard-' + name + '.apk')
    run(BT / 'zipalign.exe', '-f', '4', work / 'unsigned.apk', work / 'aligned/unsigned-aligned.apk')
    run(BT / 'apksigner.bat', 'sign', '--ks', ROOT / '.local/personal-dashboard-release.jks', '--ks-pass', 'pass:personal-dashboard-local', '--ks-key-alias', 'personal-dashboard', '--out', output, work / 'aligned/unsigned-aligned.apk')
    run(BT / 'apksigner.bat', 'verify', '--verbose', output)
    (ROOT / 'output/update-manifest.json').write_text(json.dumps(dict(versionCode=code, versionName=name, packageName='local.personaldashboard.mobile', apk=output.name, sha256=hashlib.sha256(output.read_bytes()).hexdigest()), indent=2), encoding='utf-8')
    print(output)

if __name__ == '__main__':
    build()
