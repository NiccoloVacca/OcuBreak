<p align="center">
  <img src="docs/banner.svg" alt="OcuBreak" width="720">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11%2B-0E3B43?logo=python&logoColor=white">
  <img src="https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20X11-1B5E66">
  <img src="https://img.shields.io/badge/license-GPL--3.0-5EEAD4">
  <a href="https://ko-fi.com/niccolovacca"><img src="https://img.shields.io/badge/Ko--fi-support-FF5E5B?logo=kofi&logoColor=white"></a>
</p>

<p align="center">
  <b>English</b> · <a href="README.it.md">Italiano</a>
</p>

# OcuBreak

**Regular breaks at the computer, enforced when you need them.**

Long hours in front of a screen tire your eyes, neck and posture, and a plain notification is easy to dismiss. OcuBreak shows a countdown to your next break and, when the time comes, covers every monitor with a full-screen break screen, so the break actually happens. You can always leave it early with an emergency key.

<p align="center">
  <img src="docs/images/widget.png" alt="OcuBreak widget with countdowns" width="300">
</p>

<p align="center">
  <img src="docs/images/break-overlay-demo.gif" alt="Mandatory break screen with an eye-rest tip animation" width="640">
</p>

<p align="center">
  <img src="docs/images/heads-up-notice-demo.gif" alt="Heads-up notice before a mandatory break" width="640"><br>
  <img src="docs/images/advisory-notice-demo.gif" alt="Advisory break notice with a 5-second break" width="640">
</p>

## Download

**[⬇ Download OcuBreak for Windows](https://github.com/niccolovacca/ocubreak/releases/latest/download/OcuBreak-windows.zip)**: the latest version, no Python needed. Unzip it and run `OcuBreak.exe` inside the folder.

Windows may show a SmartScreen warning because the file is not signed yet: click **More info**, then **Run anyway**. On Linux, see [Installation](#installation).

> [!NOTE]
> If your antivirus flags `OcuBreak.exe`, it is most likely a false positive. The files are built automatically from the public source code by GitHub Actions, and heuristic scanners often flag unsigned programs packaged with PyInstaller. Some engines may keep flagging it until the build is signed. To check the download yourself, compare its SHA-256 with the `OcuBreak-windows.zip.sha256` file attached to the release.

## Features

- **Mandatory break**: a full-screen screen on every monitor, with a countdown.
- **Advisory break**: a short break every 20 minutes by default, with a notification and an eye-rest tip, some with a short animation.
- **Heads-up**: a warning before the mandatory break, with the option to postpone or skip it within safe limits.
- **Always-visible widget**: the time left to each break, with a menu.
- **Presets**: from the Polish/German rule (5 minutes every 60) to a custom schedule.
- **Languages**: English (default) and Italiano, switchable at any time.
- **Idle detection**: timers pause when you stop using the keyboard and mouse, and you can turn this off.
- **Sounds**: a soft bubble for notices, a 5-second alarm countdown before a mandatory break, and gentle sounds when breaks start. Can be turned off.
- **Update notice**: at start, OcuBreak checks GitHub for a newer release and tells you, without downloading anything. Can be turned off in Advanced.
- **First-run guide**: a short tour of the widget, the menu, the breaks and the settings, shown once.
- **No runtime dependencies**: it uses only the Python standard library.

> [!NOTE]
> **Status: early release.** Supported platforms are **Windows 10/11** and **Linux with X11**. macOS support will come later. The features are implemented but still need testing: please report anything that does not work.

## Installation

### Windows

Download `OcuBreak-windows.zip` from the [Releases page](https://github.com/niccolovacca/ocubreak/releases), unzip it, and run `OcuBreak.exe` inside the folder. Keep the whole folder together: the program needs the files next to it. Windows may show a SmartScreen warning because the file is not signed: click **More info**, then **Run anyway**.

No Python installation is needed for the executable.

### Linux and from source

You need Python 3.11 or newer, with Tkinter. On Debian or Ubuntu:

```bash
sudo apt install python3 python3-venv python3-tk libxss1
```

On Fedora, install `python3-tkinter` and `libXScrnSaver`. On Arch, install `tk` and `libxss`. Wayland is not supported: use an X11 session.

Then:

```bash
git clone https://github.com/niccolovacca/ocubreak.git
cd ocubreak
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
ocubreak
```

On Windows from source, use `py -3.12 -m venv .venv` and `.\.venv\Scripts\Activate.ps1`, then `pip install -e .` and `ocubreak`.

## Quick start

1. Start OcuBreak. The widget shows the time left to the next mandatory and advisory breaks.
2. Use the ☰ button, or right-click the widget, to start a break now, skip the next one, or open the settings.
3. Choose your language with the **English / Italiano** buttons under the timers.

On Windows, OcuBreak is also in the Start menu. Opening it again while it is running brings the widget back.

## Example

With the default preset, OcuBreak lets you work for 60 minutes. Two minutes before the mandatory break you see a heads-up with the time left, and you can postpone it within the limits described below. When the break starts, every monitor shows the countdown, a short exercise such as "Finger focus" with its animation, and an emergency key hint. After five minutes the screens go back to normal and the timers restart.

To change the schedule and the advisory message, use this in `config.toml`:

```toml
[mandatory]
preset = "custom"
cycle_minutes = 90
break_minutes = 10

[advisory]
message = "Look out of the window and blink slowly."
```

## Configuration

Open **Settings** from the widget menu. The Advanced tab holds the language, idle detection, Windows startup and the widget options:

<p align="center">
  <img src="docs/images/settings-advanced.png" alt="Advanced settings tab" width="420">
</p>

Settings are saved in:

```
~/.config/ocubreak/config.toml          (Linux)
%APPDATA%\ocubreak\config.toml          (Windows)
```

Full example:

```toml
[interface]
language = "en"                # "en" or "it"

[mandatory]
preset = "polonia_germania"    # polonia_germania | italia | 5_su_45 | 10_su_90 | custom
cycle_minutes = 60             # used only with preset = "custom"
break_minutes = 5              # used only with preset = "custom"
notice_minutes = 2             # how early the heads-up appears

[advisory]
enabled = true
interval_minutes = 20
break_seconds = 20
message = ""                   # empty: the standard message, up to 140 characters

[lock]
text_color = "#FFFFFF"
background_color = "#000000"

[advanced]
idle_detection = true          # false: the timers never pause for inactivity
idle_threshold_minutes = 5     # used only when idle_detection = true
show_widget_at_start = true    # false: start minimized to the taskbar

[sounds]
enabled = true                 # false: no sounds at all
```

## How the timers work

- With idle detection on (the default), timers count only while you are using the computer: after 5 minutes without keyboard or mouse input, they pause. Turn it off to count all the time, for example while watching a course.
- A completed mandatory break resets both timers.
- A completed advisory break resets only the advisory timer.
- Timers are frozen during any break.
- You can postpone a mandatory break, or skip it, until the continuous work time reaches **1.5 × the cycle length**. With the default preset (5 minutes every 60), the longest possible stretch without a break is 90 minutes.

```mermaid
stateDiagram-v2
    [*] --> Working
    Working --> Advisory: advisory timer = 0 (mandatory break far away)
    Advisory --> Working: break ends (advisory timer reset)
    Working --> Notice: mandatory timer reaches the notice time
    Notice --> Working: "Wait" or "Remind me in…"
    Notice --> Mandatory: mandatory timer = 0 or "Break now"
    Working --> Mandatory: mandatory timer = 0
    Mandatory --> Working: break ends (both timers reset)
```

> [!NOTE]
> The complete rules, including all edge cases, are in [docs/SPECIFICATION.md](docs/SPECIFICATION.md). The specification is currently written in Italian.

## Health notes

The default preset is 5 minutes every 60 minutes, as reported for Poland and Germany. The "15 min every 120" preset reflects the general rule for computer work in Italy, unless a collective agreement says otherwise. Please verify the rules that apply to you before relying on them.

The advisory break of 20 seconds every 20 minutes is a widely used eye-care recommendation. It is a suggestion, not an obligation.

OcuBreak does not replace advice from a doctor or your occupational health physician.

## Exiting a break

During a break, you can end it early with the emergency key. The default is **Ctrl+Alt+Shift+Q**. An early exit counts as a completed break. You can also press and hold the on-screen button for three seconds.

The app must never block your computer permanently. If something goes wrong, you can always stop the process from another terminal, for example over SSH or on a virtual console (Ctrl+Alt+F3).

## Development

```bash
pip install -e ".[dev]"
pytest
```

The eye-rest animations are generated by `packaging/make_tip_animations.py`, which needs Pillow. The generated GIFs are in `src/ocubreak/assets/tips/`. The sounds are generated by `packaging/make_sounds.py`, which uses only the standard library, and live in `src/ocubreak/assets/sounds/`.

## Roadmap

- [x] Timer logic, with tests
- [x] Widget and menu
- [x] Full-screen break screen on multiple monitors
- [x] Postpone and skip
- [x] Autostart
- [x] Italian and English interface
- [x] Eye-rest tips with animations
- [ ] Video backgrounds
- [ ] More eye-rest animations
- [ ] Configurable emergency key
- [ ] macOS support

## Support

If OcuBreak is useful to you, you can support its development on [Ko-fi](https://ko-fi.com/niccolovacca).

## License

Released under the [GNU General Public License v3.0](LICENSE). You are free to use, study, modify, and redistribute the software. If you distribute modified versions, they must remain open source under the same license.
