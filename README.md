# Personal Dashboard Android

## USB Phone Operations

`python tools/phone_control.py status` discovers the single attached authorized
phone and reports its actual model and lock state. Multiple devices require
`--serial SERIAL` before the command. Use `layout` to inspect the current screen,
then `click --id ID`, `click --text TEXT` or `click --description DESCRIPTION`.
Clicks require a unique enabled target in a freshly queried hierarchy. Reinspect
with `layout` after each action. `key KEYCODE_BACK`, `key KEYCODE_HOME` and
`key KEYCODE_WAKEUP` operate navigation. `push SOURCE DESTINATION` and
`pull SOURCE DESTINATION` transfer accessible files. `screenshot` writes PNG to
stdout, allowing in-memory inspection without saving a screenshot copy.
`app PACKAGE` opens its launcher activity; `type --id FIELD VALUE` replaces a
focused, non-password ASCII field; `scroll --id CONTAINER up` scrolls the current
container. `click --within-text LABEL --id ID` scopes repeated controls to a
unique observed row. `--allow-label` explicitly taps a visible label's own bounds
when OEM metadata omits a usable clickable parent. Screen-wide ancestors are
rejected, and hierarchies must match the focused window before control proceeds.

This uses USB ADB, not Windows mouse automation. It requires the phone's existing
USB debugging trust and an unlocked screen for protected foreground tasks.
It does not grant access to other apps' private directories, root the device,
disable authentication or enable network ADB. This is a reusable command entry
point. The existing desktop mobile service now includes a USB companion.

## 0.1.19 Device Setup Checks

Manual and scheduled update checks queue a per-phone setup check before contacting
GitHub. The desktop mobile service checks connected, USB-authorized phones every
20 seconds and after reconnecting. It grants Dashboard's declared recovery
permission, usage access and its own battery exemption when missing, then reads
the actual state back. It preserves all other accessibility services and only
recovers Dashboard accessibility after the user has previously enabled it.
First-time USB trust, secure unlock and OEM restricted-setting confirmation may
still require normal system confirmation. It never enables network ADB or root.

Manual checks also prepare the approved Tokyo residential / Tokyo or Japan
dedicated nodes from the existing PC profile and verify the transferred file's
SHA-256. On an unlocked phone with Dashboard in front, the companion uses Clash's
normal local-file import screens to update only `PD-Tokyo-Japan`, preserving
other profiles. It checks Rule mode and live log matches for ChatGPT, Claude,
Bilibili and TapTap, plus the exit country. Background checks stage the file but
do not open Clash screens. Unavailable devices retain a pending request; failed
checks report attention required and are never presented as verified.
Provider node labels do not prove residential status or a specific city.
Node credentials stay in `.local/mobile-proxy/`, outside APKs and source archives.
The setup content provider accepts only Dashboard's UID and the authorized USB
shell UID. It exposes setup metadata, not files, tokens or arbitrary commands.
This companion needs the desktop service running; the phone cannot grant itself
ADB trust or protected permissions when the PC is shut down.

## 0.1.17 History Retention

New installations use the Android ID scoped to device, Android user and signing
key as their sync identity. Existing paired IDs are retained. Reinstalling an
older random-ID installation still needs explicit device reconciliation; a
factory reset, Android-user change or signing-key change can create a new identity.
Pairing settings must be entered again after uninstalling.

Initial collection requests up to 30 days of events, but Android documents that
event details are only kept for a few days. This is a request window, not a
promise of 30 recoverable days. Collection remains subject to usage permission,
JobScheduler delays, OEM battery management and force-stop restrictions.

The authenticated PC sync service keeps sessions independently of the phone,
deduplicates overlapping re-collected intervals per device/package, and provides
paged history restoration to paired phones. Daily SQLite snapshots are written
to `.local/mobile-service/backups`; history and snapshots are not pruned.
This protects already-synced records from phone uninstall, not unsynced records
or PC disk loss. A separate-disk backup is still needed for disk-loss protection.

The PC device overview now adds all known device durations and app totals.
Simultaneous use of two devices counts twice; this is device-hours, not a union
of wall-clock time. Missing devices and read failures are not fabricated as usage.

References: https://developer.android.com/reference/android/app/usage/UsageStatsManager#queryEvents(long,long)
and https://docs.python.org/3/library/sqlite3.html#sqlite3.Connection.backup

Android companion for the local Personal Dashboard.

The mobile collector reuses the ActivityWatch Android data engine and session
parsing approach under MPL-2.0, while the mobile interface and device identity
are Personal Dashboard code. A phone keeps sessions locally, mirrors
them into its local ActivityWatch store, and can upload them to the PC service
when a paired server is configured.

Each phone is either a work phone or a personal phone. This is a device
identity, not a session or application category. The phone shows only its own
daily or weekly usage total and app usage. Existing purpose labels are
ignored in summaries; historical records and sync IDs are preserved.
The PC overview displays the PC, work phone and personal phone side by side.

Build output:

`output/PersonalDashboard-0.1.15.apk` (Android 9+, ARM64 and x86_64)

0.1.15 gives each game its own saved countdown, one extension and ten-minute
cooldown. Existing 0.1.13/0.1.14 state migrates only to its original game.
Dashboard displays separate cards; switching games does not reset another
game's timer. Game entry now uses a scrollable form, labeled fields, duration
presets, and system-bar/cutout/keyboard insets. Dashboard uses native insets too.
Design references: Android edge-to-edge Views guidance and Material 3 text-field
guidelines (https://developer.android.com/develop/ui/views/layout/edge-to-edge
and https://m3.material.io/components/text-fields/guidelines).

Some OEM phones remove accessibility authorization after force-stop. If a user
has enabled protection and the optional WRITE_SECURE_SETTINGS permission was
granted during device setup, the foreground protection service restores its
own accessibility entry, preserving other services. Recovery resumes after
Dashboard is reopened; no app can execute while force-stopped. Without this
optional permission, ordinary accessibility operation remains available, but
OEM-revoked authorization must be restored manually. Turn off App limits to
disable recovery. This permission is not granted by an ordinary APK install.

0.1.14 opens the public accessibility settings overview instead of OEM service
details that can open to an error page. Usage access also opens its public
overview. Unsupported actions fall back to system settings. Validate these
routes with `python tools/test-game-limits.py --settings`.

0.1.13 adds a required goal and duration gate for Android-classified games and
manually added game packages. The continuous timer survives app restarts, allows
one extension from Dashboard (including immediately after expiry), and applies
a ten-minute cooldown after the final deadline (per game in 0.1.15). Expired games are sent
to Home; this does not kill the game process. Reboot invalidates the timer and
starts a fresh cooldown without restoring the extension. Accessibility must stay
enabled. System force-stop or revoked permissions cannot be prevented.

Bilibili and Douyin open behind a search-only accessibility cover. The search
button finds the app's accessible search control; unsupported versions remain
covered. Selected Home/Recommend/Follow tabs restore the cover. Actual third-party
app versions require device validation; custom views without accessible selected
tab labels may not be recognized after entering search. Existing time windows
still apply. This is an overlay, not a modification of third-party APKs.

PowerShell-free build: `python tools/build-apk.py`.
Isolated emulator regression: `python tools/test-game-limits.py`.

The PC sync service is in `tools/mobile_service.py`. Data sync requires pairing.
Updates are independent and use public GitHub Releases in
`utlastr/personal-dashboard-android`; no PC connection or GitHub login is needed.

Run `tools/start-mobile-service.ps1` on the PC. In the phone settings enter
`http://192.168.1.244:5668` and the code in
`.local/mobile-service/pairing-token.txt`. Use a trusted LAN. The PC address
may change. Android usage-access permission must be enabled manually.

Collection runs on opening the app and with Android JobScheduler (minimum
15 minutes, subject to Android battery restrictions). Closed sessions only
are committed. Apps are not split into work and personal categories.
The phone shows local data; the PC receives phone buckets in
its ActivityWatch dashboard. PC activity history is not downloaded to phones.

Updates use the official GitHub Releases API for both metadata and asset
downloads, avoiding release website download gateways that can return HTTP 504.
Updates are checked daily by a persisted network job, independently of the screen.
Android power management or force stopping can delay background execution.
The device menu offers a forced manual check. New APKs download
automatically and are checked for SHA-256, package, version and signing identity.
Android 12+ self-updates request installation without user action. Android may
still require installation permission or confirmation; the device menu shows the
required action. Android 9-11 need confirmation. No installer screen opens
unsolicited from a background job. Grant this app permission to install updates
once when prompted. Initial upgrade from 0.1.0/0.1.1 must be installed manually.

The only homepage tabs are Day and Week. Dates can be selected or stepped;
weeks run Monday through Sunday in the phone's time zone. Tap an app for
24-hour duration or session-frequency distributions. Week also offers seven
daily duration bars. Sessions crossing hour/day boundaries are clipped to each
bin; repeated daylight-saving hours are combined without losing elapsed time.
System home launchers are excluded from new collection and historical reports.
App rows show their display names without package-name subtitles.

Daily app limits are enabled by default: Bilibili 22:00 inclusive to 23:00
exclusive; Douyin 16:30 inclusive to 18:00 exclusive, using phone local time.
The connected phone's `com.bilibili.app.in` variant is included.
The device menu shows actual capabilities and an enable/disable checkbox.
Ordinary phones require the user to enable the accessibility service once.
On ColorOS, also enable Personal Dashboard under Settings → Apps → Auto launch.
The battery optimization exemption is separate: on the connected ColorOS 16
phone, swiping away an app without Auto launch caused Athena to force-stop its
package and Android cleared its accessibility entry. With Auto launch enabled,
two real swipe-away/reopen cycles retained the entry and rebound the service.
The device menu shows this setup step and links to Dashboard's public app info.
This does not change global system optimization or other apps' permissions.
It observes foreground package names only and returns home outside the window,
including when the time window ends while an app is open; icons remain visible.
Without accessibility or hiding permission, the interface reports inactive
limits instead of claiming protection. This is voluntary self-control, not
tamper-proof parental control; system force-stop or permission revocation stops it.

If the app already holds device/profile owner or delegated package-access
authority, it uses DevicePolicyManager application hiding. It never attempts
device-owner provisioning, root access or resetting the phone. A profile owner
only controls its own Android profile. Each boundary schedules an alarm;
exact-alarm permission is requested through the device menu when needed.
Without exact-alarm access Android may delay icon changes. Boot, time-zone/time
changes, package replacement, new target installs and a persistent recovery job
reconcile state. Disabling restores only packages this app hid, not preexisting
administrator restrictions. Revoked management permission can prevent restoring
previously hidden packages and is reported explicitly.

To publish, increment AndroidManifest.xml and Updates.VERSION/NAME, build with
the same signing key, test, and run `tools/publish-release.ps1`.
The script pushes source and creates a GitHub release containing the APK,
manifest and matching source archive. A source commit alone is not a release.
Keep `.local/personal-dashboard-release.jks` private and backed up.

Build: `powershell -ExecutionPolicy Bypass -File tools/build-apk.ps1`.
Run `tools/fetch-engine.ps1` first to download and verify the pinned native engine.
The source archive includes the matching bundled dashboard assets for rebuilding
when the PC frontend checkout is absent.

Version 0.1.1 fixes daily Android totals: rawQuery binds selectionArgs as TEXT,
so scalar MAX(start, ?) incorrectly selected the midnight parameter for every
session. The query now casts parameters to INTEGER and clips both day bounds.
Regression tests cover multiple sessions, midnight, future timestamps and a
private replay of the connected phone's records. No usage data reset is needed.

USB diagnostics can use `adb -s DEVICE reverse tcp:5668 tcp:5668`; then the
phone service address is `http://127.0.0.1:5668` with the same pairing token.
This tunnel lasts only while the relevant ADB connection remains available.
For Wi-Fi use the PC LAN address and the scoped firewall rule. A continuously
available HTTPS server or private network is needed for unattended remote sync;
this release does not deploy either.
Build tool paths are recorded in that script. Native libraries come from the
official ActivityWatch Android v0.14.3 release; upstream source is checked
out under vendor/aw-android (tag v0.14.3). The source archive excludes private
keys, pairing tokens and personal records.
