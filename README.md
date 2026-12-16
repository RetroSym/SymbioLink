# SymbioLink

[![PyPI](https://img.shields.io/pypi/v/symbiolink)](https://pypi.org/project/symbiolink/)
[![Python](https://img.shields.io/pypi/pyversions/symbiolink)](https://pypi.org/project/symbiolink/)
[![Tests](https://github.com/RetroSym/SymbioLink/actions/workflows/tests.yml/badge.svg)](https://github.com/RetroSym/SymbioLink/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**adb and scrcpy, for Symbian.** Android has `adb` (Android Debug Bridge) and
`scrcpy`. SymbioLink brings the same workflow to S60v3 and Symbian^3 phones:

| Android | Symbian (this package) | What it is |
|---|---|---|
| `adb` - Android Debug Bridge | **`symdb` - Symbian Debug Bridge** | command line: connect, files, screenshots, keys, text, device info |
| `scrcpy` | **`symcast`** | live screen mirror with full keypad control |

Both come from one Python package, and talk to the small **SymbioLink** app on
the phone over **Wi-Fi or a USB cable**. The name: *Symbian* comes from
*symbiosis*, the PC and the phone working together.

```sh
pip install symbiolink
symdb connect --usb          # or: symdb connect 192.168.1.20
symdb shell info
symcast --usb                # mirror and control the phone
```

> **Full functionality needs a developer-unlocked phone.** The phone app asks for
> `SwEvent` (key control) and `CommDD` (USB cable), which a stock phone will
> not grant, so a stock phone refuses the install. Turn on **Open4All**
> (RomPatcher+) or use a developer certificate first:
> [symbian-unlock-guide](https://github.com/RetroSym/symbian-unlock-guide).

Built for S60 3rd Edition (Symbian OS 9.1-9.3, FP1 and FP2), with touch-screen
Symbian^3 / Belle support added in 0.7.x. See [Supported devices](#supported-devices).

<p align="center">
  <a href="https://retrosym.github.io/SymbioLink/demo.html">
    <img src="https://github.com/RetroSym/SymbioLink/raw/main/docs/media/demo-play.jpg" width="720" alt="Watch the 20-second demo video">
  </a>
</p>

---

## Supported devices

| Phone | Family | Verified | Untested |
|---|---|---|---|
| Nokia N79 | S60 3rd Edition FP2 | everything, over Wi-Fi and USB | - |
| Nokia N82 | S60 3rd Edition FP1 | everything, over Wi-Fi and USB | - |
| Nokia 808 PureView | Symbian Belle | tested: touch control, screen mirror, typing, phone app | - |

For touch-screen phones (Symbian Anna and Belle), tested on the Nokia 808: touch
input (`symdb input tap/swipe/longpress/touch`), mouse as a finger in symcast
(click = tap, drag = swipe, hold = long press), a 808 key profile,
rotation-aware screen capture, a tabbed phone UI, and a PyS60 2.0 build
(`SymbioLink-pys60-2.0.sis`) for finger touch. Other Anna and Belle phones are
supported too.
Other S60 3rd Edition phones should work like the N79 and N82 but have not been
tried.

## Quick start

First find your phone, then follow the same column all the way down.

| | **S60v3** (N79, N82, ...) | **Anna / Belle** (808, ...) |
|---|---|---|
| 1. Unlock | [hack guide](https://github.com/RetroSym/symbian-unlock-guide), Open4All on | custom firmware or RomPatcher+, Open4All on |
| 2. Python | [**Python 1.4.5**](https://github.com/RetroSym/SymbioLink/raw/main/phone/vendor/PythonForS60_1_4_5_3rdEd.sis) | [**Python 2.0.0**](https://github.com/RetroSym/SymbioLink/raw/main/phone/vendor/Python_2.0.0.sis) |
| 3. SymbioLink | [**SymbioLink-S60v3.sis**](https://github.com/RetroSym/SymbioLink/releases/latest/download/SymbioLink-S60v3.sis) | [**SymbioLink-Anna-Belle.sis**](https://github.com/RetroSym/SymbioLink/releases/latest/download/SymbioLink-Anna-Belle.sis) |
| App name on the phone | SymbioLink S60v3 | SymbioLink Belle |

### 1. Unlock the phone (the "hack")

SymbioLink presses keys and installs apps, which a stock phone does not allow.
Turn on **Open4All** (RomPatcher+) before you install.

- S60v3: follow [symbian-unlock-guide](https://github.com/RetroSym/symbian-unlock-guide) (written for the N79 and N82).
- Anna / Belle: the phone needs custom firmware or RomPatcher+ with Open4All. The guide above does not cover these phones.

### 2. Install Python on the phone

- S60v3: [PythonForS60_1_4_5_3rdEd.sis](https://github.com/RetroSym/SymbioLink/raw/main/phone/vendor/PythonForS60_1_4_5_3rdEd.sis)
- Anna / Belle: [Python_2.0.0.sis](https://github.com/RetroSym/SymbioLink/raw/main/phone/vendor/Python_2.0.0.sis). It uses Nokia's Open C, which these phones normally have built in.

Copy it to the phone (memory card or Bluetooth) and open it in **Files**.

### 3. Install SymbioLink on the phone

- S60v3: [SymbioLink-S60v3.sis](https://github.com/RetroSym/SymbioLink/releases/latest/download/SymbioLink-S60v3.sis)
- Anna / Belle: [SymbioLink-Anna-Belle.sis](https://github.com/RetroSym/SymbioLink/releases/latest/download/SymbioLink-Anna-Belle.sis)

Open it the same way, on the **same drive** as Python.

### 4. Install the PC tools

Same for every phone (Python 3.9+, Linux):

```sh
pipx install symbiolink      # or: pip install symbiolink
symdb --version
```

USB cable only, once per PC: `symdb setup-udev --install` (shows the rule, asks, then installs it).

### 5. Connect

Open SymbioLink on the phone and leave it running. Then:

```sh
symcast --usb              # phone in PC Suite mode, over the cable
symcast 192.168.1.20       # or over Wi-Fi (the IP is on the app screen)
symcast --discover         # or let it find the phone on the LAN
symdb pair                 # Wi-Fi only, once: type the 6-digit code the phone shows
```

## Updating

1. PC: `pipx upgrade symbiolink` (or `pip install -U symbiolink`).
2. Phone, over the link: `symdb install-app`. It picks the right build for your phone.
3. On the phone, open the installer it names in **Files > Phone memory**.

Or download the new `.sis` for your phone from step 3 and open it. Keep Python installed.
If an install fails with -30478 after upgrading from 0.6.2 or older, uninstall
SymbioLink once (keep Python) and install the new one.

### Other ways to install the PC package

`symdb` and `symcast` land in `~/.local/bin`; add that folder to `PATH` if the shell
says *command not found*. Upgrade with `pipx upgrade symbiolink`. `SymbioLink.sis`
also ships inside the package (`symdb sis-path` prints where).

| How | Command | Use it when |
|---|---|---|
| pip | `pip install symbiolink` | you have a virtual environment or `--user` install |
| pipx (recommended for the commands) | `pipx install symbiolink` | you want `symdb` / `symcast` on your PATH in their own environment |
| uv tool | `uv tool install symbiolink` | same, with uv |
| uv project | `uv add symbiolink` | you use SymbioLink from your own Python code (see *Python API*) |
| Latest from GitHub | `pipx install git+https://github.com/RetroSym/SymbioLink.git` | you want `main` before the next release |

`symdb` and `symcast` land in `~/.local/bin` (pipx, uv tool or `pip install --user`); add that folder to `PATH` if the shell says *command not found*. From a clone: `uv tool install --editable .`.

Upgrade with `pipx upgrade symbiolink` (or `pip install -U symbiolink`,
`uv tool upgrade symbiolink`). Check with `symdb --version`.

<details>
<summary>Run from a clone (development)</summary>

```sh
git clone https://github.com/RetroSym/SymbioLink.git
cd SymbioLink
uv sync
uv run symdb --version
uv run symcast --fake        # a simulated phone, no hardware needed
```
</details>

## symdb commands

`symdb` mirrors the adb commands you know: `symdb devices`, `push`, `pull`, `install`, `shell`, `logcat`, `input`, `sms`, `contacts`, `camera`, `clip`, `backup`, `forward`, `reverse`, `pair`. The full adb-to-symdb table is in [docs/COMMANDS.md](https://github.com/RetroSym/SymbioLink/blob/main/docs/COMMANDS.md).

## scrcpy and symcast

| scrcpy | symcast | Notes |
|---|---|---|
| `scrcpy` | `symcast` | finds the phone itself: USB cable first, then the last Wi-Fi phone, then discovery; about 8-10 fps (the phone's JPEG encoding is the limit) |
| `scrcpy -s <serial>` | `symcast --usb` / `symcast 192.168.1.20` | pick the link explicitly |
| `scrcpy --record file.mp4` | `symcast ... --record file.avi` | MJPEG AVI via ffmpeg |
| mouse and keyboard | keyboard + clickable keypad; mouse = finger on touch-screen phones (0.7.0) | click = tap, drag = swipe, hold or right click = long press, wheel = scroll (0.7.5) |
| clipboard paste | Ctrl+V or **Paste PC clipboard** (0.7.5) | types the PC clipboard on the phone |
| `scrcpy --max-size` | `symcast --scale 2` | window scale; from 0.7.5 the window shrinks to fit the screen |

Keys in the symcast window: arrows = d-pad, Enter/Space = select, F1 / F2 =
left / right softkey (Esc = right softkey), F3 = call, F4 = end, F5 = menu,
Backspace/Delete = clear, 0-9 * # direct, PgUp/PgDn = volume, F6 = camera
key, Ctrl+T = type text, Ctrl+S =
screenshot to ~/Pictures, Ctrl+R = reconnect, H or ? = help overlay.

## Python API

`uv add symbiolink` (or `pip install symbiolink`) and script the phone:

```python
from symbiolink import connect

phone = connect("usb", 47020)            # or connect("192.168.1.20", 47020)
print(phone.info()["model"], phone.battery())

phone.write_file("E:\\Others\\notes.txt", data=b"hello from the PC")
print(phone.read_file("E:\\Others\\notes.txt"))
for entry in phone.ls("E:\\Others\\")["entries"]:
    print(entry["name"], entry["size"])

meta, jpeg = phone.screencap()
open("screen.jpg", "wb").write(jpeg)

phone.request("input.key", key="menu")   # press a key
phone.request("input.text", text="hi")   # type text
phone.close()
```

The wire protocol (SL/1) is documented in
[protocol/slproto.md](https://github.com/RetroSym/SymbioLink/blob/main/protocol/slproto.md) and [docs/PROTOCOL.md](https://github.com/RetroSym/SymbioLink/blob/main/docs/PROTOCOL.md).

> **Status: 0.7.6.** Wi-Fi and USB verified on real phones (connect, device
> info, file transfer, live mirror, every key, install, self-update). Touch control is
> verified on the Nokia 808. Remaining
> limits (about 10 fps, no reboot API, one client at a time) are listed below
> and in [docs/CHECKLIST.md](https://github.com/RetroSym/SymbioLink/blob/main/docs/CHECKLIST.md).

## What works today

State as of 0.7.2 (rows marked with a version were last verified then). "Verified" means run on a real phone: Nokia N79 (FP2) and
Nokia N82 (FP1), both over Wi-Fi and over the USB cable; "implemented" means
written and covered by the offline tests only.

| Area | State | Notes |
|---|---|---|
| SL/1 protocol, device server, `symdb`, Wi-Fi and USB | **verified** (N79, N82) | one client at a time; 115 PC tests + phone-side tests |
| Screen mirror, `rgb565z` delta format (default) | **verified** | phone 22-34 ms per frame vs ~110 ms for JPEG; sends nothing while the screen is still; JPEG kept as fallback |
| Key and text input, files, apps, processes, SIS install, self-update | **verified** | needs Open4All (see Requirements) |
| Clipboard (`symdb clip`), `symdb shell py`, SMS and contacts list, camera snapshot | **verified** (0.6.0) | |
| Pairing (`symdb pair`) | **verified** | trusted automatically over USB; 6-digit code pairing over Wi-Fi |
| Background server `symbiolinkd.exe` | **partly verified** | most ops verified; hand-over after the app exits not yet |
| USB relay with stale-data protection | **verified** (N79, N82) | reopens the port after every PC session; replaces a stale relay on start |
| Own Wi-Fi network picker | **verified** (N79, N82) | the system picker crashed the app in 0.6.0/0.6.1; repeated picks no longer do |
| Start at boot | **verified** (N82) | app, background server and USB relay come up after a restart |
| Port forwarding, reverse, HTTP proxy through the PC | **verified** (N79, N82) | `symdb forward`, `reverse`, `reverse --proxy` (HTTP and HTTPS); the PC's firewall must allow the phone to reach a forwarded PC port |
| Backup and restore (`symdb backup`, `symdb restore`), audio record | **verified** (N79, N82) | SMS restore is not possible on PyS60 |
| Notifications (`symdb notify`), SMS send, crash log | **implemented** | |
| `symcast --record out.mp4` | **verified** (N82) | writes H.264; a still screen records one frame (the delta format sends nothing then) |
| Drag and drop | **implemented** | |
| Bluetooth (`-s bt:MAC`), several phones (`-s`), libusb (`-s usblib`) | **implemented** | Windows/macOS untested |
| Touch injection (`symdb input tap/swipe/longpress/touch`, mouse in symcast) | **verified** (808) | Symbian^3 / Belle touch screens; follows screen rotation |
| Reboot | **unsupported** | no public API on S60 3rd Edition |

Open issues are tracked in [docs/CHECKLIST.md](https://github.com/RetroSym/SymbioLink/blob/main/docs/CHECKLIST.md) ("0.6.x open issues").

## More documentation

- [All symdb commands, side by side with adb](https://github.com/RetroSym/SymbioLink/blob/main/docs/COMMANDS.md)
- [Requirements and details](https://github.com/RetroSym/SymbioLink/blob/main/docs/DETAILS.md): ports, pairing and security, forwarding and the PC's internet, background server, Bluetooth, several phones, USB on Windows/macOS, Wi-Fi, the USB rule, trying it without a phone
- [How it fits together, hardware verification, roadmap](https://github.com/RetroSym/SymbioLink/blob/main/docs/HOW-IT-WORKS.md)
- [Protocol](https://github.com/RetroSym/SymbioLink/blob/main/docs/PROTOCOL.md), [architecture](https://github.com/RetroSym/SymbioLink/blob/main/docs/ARCHITECTURE.md), [development](https://github.com/RetroSym/SymbioLink/blob/main/docs/DEVELOPMENT.md)

## Limitations (read before filing a bug)

- **PyS60 1.4.5 on S60 3rd Edition.** Symbian^3 / Belle normally use PyS60 2.x
  (Python 2.5, `kf_` pyd names, touch events); 0.7.2 also ships
  `SymbioLink-pys60-2.0.sis` for it (see docs/PYS60-2.0.md). The Belle build is tested on
  the Nokia 808.
- **Frame rate is capped at about 10 fps** by the phone's JPEG encode.
- **One client at a time**, and the phone cannot tell who connected (PyS60 has
  no `getpeername`), hence the UDP announcement direction.
- **Keypad autolock** blocks injected keys until the phone is unlocked.
- **0.5.0 needs a developer-unlocked phone**: silent install (TrustedUI) and process kill
  (PowerMgmt) are system capabilities; a stock phone refuses the SIS.
- **No reboot**: the public S60 3rd SDKs have no restart API (`symdb reboot`
  says so). `symdb shell kill SysAp --force` may force a restart (untested:
  a dying system-critical process reboots the phone), but that is a crash, not an API.
- **Start at boot** works when SymbioLink is installed to `C:`.
- **Key injection needs `SwEvent`**, a system capability: a stock phone refuses
  a self-signed package that declares it. Use an Open4All phone or a developer
  certificate.
- **Authenticated, not encrypted (0.6).** Only paired PCs (and the USB cable)
  can send commands, but the session is not encrypted or integrity-protected
  after the handshake: someone who can take over TCP connections on the LAN
  can still read or inject traffic. Pair over USB on untrusted Wi-Fi.
- **Bluetooth and the libusb transport are new in 0.6** and only partly
  tested (see docs/CHECKLIST.md); Windows/macOS USB is untested.

## Scope

SymbioLink is verified on **S60 3rd Edition** phones (Symbian OS 9.1-9.3, FP1 and FP2): the Nokia N79 and N82. Symbian Anna and Belle are supported since 0.7.0 and tested on the Nokia 808. Other Symbian families use different UI layers, SDKs and security rules, so the phone app and the native module (`_symbiolink.pyd`, the USB relay, the capture and key-injection code) will not simply install or run on them.

| Family | Symbian OS | Example phones | Status here |
|---|---|---|---|
| S60 3rd Edition (+ FP1, FP2) | 9.1-9.3 | N79, N82, N95, E71 | **supported** (tested on N79, N82) |
| S60 5th Edition (Symbian^1) | 9.4 | 5800, N97 | not tried; touch screen, so key-only mirroring needs touch input |
| Symbian^3, Anna, Belle | 9.5 / 10.x | N8, E7, 808 PureView | **supported** (tested on 808): any screen size and rotation, touch input, 808 key profile, PyS60 2.0 build |
| S60 1st and 2nd Edition | 6.1-8.1 | 6600, 7650, N-Gage | not tried; no secure platform, different native ABI |
| UIQ 3 | 9.1-9.2 | P990, G900 | not tried; different UI and key model |
| Series 80, Series 90 | 6.x-7.x | 9500, 7710 | not tried |

(Phones listed are examples of each family, not a test list.)

**Want to help?** If you have another Symbian device and want to port SymbioLink, you are welcome to build on this: the wire protocol ([protocol/slproto.md](https://github.com/RetroSym/SymbioLink/blob/main/protocol/slproto.md)) is separate from the phone side, so a new phone app only has to speak SL/1 and the PC tools keep working. I may also extend it to other devices myself later. Open an issue or a pull request.

## Related projects

- [symbian-s60v3-toolchain](https://github.com/RetroSym/symbian-s60v3-toolchain) - the toolchain used to build this.

## Development

Building the phone package, tests and releasing: see
[docs/DEVELOPMENT.md](https://github.com/RetroSym/SymbioLink/blob/main/docs/DEVELOPMENT.md).

## Credit

If you build on this, a link back to this repository is appreciated.

## Licence

MIT, see [LICENSE](LICENSE). The Python for S60 1.4.5 runtime SymbioLink needs
is Nokia's, released as open source under the Apache License 2.0; it is not
included in `SymbioLink.sis` and is installed separately. The S60 SDK and the Symbian toolchain keep their own licences and
are not redistributed here.
