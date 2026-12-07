"""Package matching sources and publish verified assets through the GitHub API."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import zipfile

ROOT=Path(__file__).resolve().parents[1]
manifest=json.loads((ROOT/'output/update-manifest.json').read_text(encoding='utf-8-sig'))
apk=ROOT/'output'/manifest['apk']
assert hashlib.sha256(apk.read_bytes()).hexdigest()==manifest['sha256']
version=manifest['versionName']
source=ROOT/'output'/('PersonalDashboard-'+version+'-source.zip')
build=max((p for p in (ROOT/'.local').glob('build-*') if (p/'aligned/unsigned-aligned.apk').exists()),key=lambda p:p.stat().st_mtime)
upstream=ROOT/'.local/ActivityWatch-Android-v0.14.3-source.zip'
subprocess.run(['git','-C',str(ROOT/'vendor/aw-android'),'archive','--format=zip','--output='+str(upstream),'v0.14.3'],check=True)
with zipfile.ZipFile(source,'w',zipfile.ZIP_DEFLATED) as archive:
    for folder in ('app/src','app/res','tools','tests'):
        for path in (ROOT/folder).rglob('*'):
            if path.is_file() and '__pycache__' not in path.parts: archive.write(path,path.relative_to(ROOT).as_posix())
    for path in (build/'assets').rglob('*'):
        if path.is_file(): archive.write(path,'app/'+path.relative_to(build).as_posix())
    for name in ('README.md','.gitignore','app/AndroidManifest.xml'): archive.write(ROOT/name,name)
    archive.write(ROOT/'vendor/aw-android/LICENSE','vendor/MPL-2.0.txt')
    archive.write(upstream,'vendor/'+upstream.name)
token=os.environ.get('GH_TOKEN','')
if not token:
    auth=subprocess.run(['gh','auth','token'],capture_output=True,text=True)
    if auth.returncode==0: token=auth.stdout.strip()
if not token:
    auth=subprocess.run(['git','credential','fill'],input='protocol=https\nhost=github.com\n\n',capture_output=True,text=True,env=dict(os.environ,GCM_INTERACTIVE='Never'))
    for line in auth.stdout.splitlines():
        if line.startswith('password='): token=line.split('=',1)[1]
if not token: raise RuntimeError('GitHub authorization unavailable')
def api(url,method='GET',body=None,file=None):
    args=['curl.exe','--silent','--show-error','--fail-with-body','--connect-timeout','10','--max-time','100','--config','-','-X',method,url]
    headers='header = "Authorization: Bearer '+token+'"\nheader = "Accept: application/vnd.github+json"\n'
    if body is not None:
        data=ROOT/'.local/release-request.json'; data.write_text(json.dumps(body),encoding='utf-8')
        args+=['-H','Content-Type: application/json','--data-binary','@'+str(data)]
    if file: args+=['-H','Content-Type: application/octet-stream','--data-binary','@'+str(file)]
    result=subprocess.run(args,input=headers,capture_output=True,text=True)
    if result.returncode: raise RuntimeError('GitHub request failed: '+result.stdout[:500]+result.stderr[:500])
    return json.loads(result.stdout) if result.stdout else {}
notes='Each game now has its own persistent goal, countdown, one extension and ten-minute cooldown; legacy sessions migrate to their original game. Rebuilt game-entry form and separate timer cards with system-bar, cutout and keyboard safe areas. Optional WRITE_SECURE_SETTINGS setup authorization enables accessibility recovery after reopening Dashboard on OEM phones that revoke it. This optional permission is not granted by a normal APK install; ordinary accessibility still works without it. Third-party search-only UI compatibility still requires real-app validation.'
release=api('https://api.github.com/repos/utlastr/personal-dashboard-android/releases','POST',dict(tag_name='v'+version,target_commitish='main',name='Personal Dashboard '+version,body=notes,draft=True))
for file in (apk,ROOT/'output/update-manifest.json',source):
    result=api(release['upload_url'].split('{')[0]+'?name='+file.name,'POST',file=file)
    if result.get('size')!=file.stat().st_size: raise RuntimeError('Asset size mismatch')
release=api(release['url'],'PATCH',dict(draft=False,make_latest='true'))
print(release['html_url'])
