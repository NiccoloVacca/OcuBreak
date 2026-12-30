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

A desktop app that reminds you to take regular breaks and, when needed, enforces them with a full-screen lock.

- **Mandatory break**: a full-screen lock on every monitor, with a countdown.
- **Advisory break**: a short, periodic break (default: 20 seconds every 20 minutes) with a notification.
- **Widget**: always-visible countdown to the next break.
- **Postpone**: delay a mandatory break, within a limit that protects your health.

> [!NOTE]
> **Status: early release.** The supported platforms are **Windows 10/11** and **Linux with X11**. macOS support will come in a later release. The features described below are implemented, but still need testing: please report anything that does not work.

## Requirements

- Windows 10 or 11, or Linux with an X11 session (Wayland is not supported)
- Python 3.11 or newer (not needed for the Windows executable)
- Tkinter, usually packaged as `python3-tk`
- `mpv` (optional), for image or video backgrounds

On Debian or Ubuntu:

```bash
sudo apt install python3 python3-venv python3-tk libxss1 mpv
```

On Fedora, install `python3-tkinter` and `libXScrnSaver`. On Arch, install `tk` and `libxss`.

## Installation

### Windows

Download `OcuBreak.exe` from the [Releases page](https://github.com/niccolovacca/ocubreak/releases) and run it. Windows may show a SmartScreen warning because the file is not signed: click **More info**, then **Run anyway**.

### From source (Windows and Linux)

```bash
git clone https://github.com/niccolovacca/ocubreak.git
cd ocubreak
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Running

On Windows, open **OcuBreak** from the Start menu. On Linux, run `ocubreak` in a terminal after installing. If it is already running, opening it again shows the widget.

The widget has a ☰ button and a right-click menu with plain-language entries, such as "Start mandatory break now" and "Skip the next break".

## Configuration

Open **Settings** from the widget menu. Settings are saved in:

```
~/.config/ocubreak/config.toml
```

Example:

```toml
[mandatory]
preset = "polonia_germania"  # polonia_germania | italia | 5_su_45 | 10_su_90 | custom
cycle_minutes = 60           # used only with preset = "custom"
break_minutes = 5            # used only with preset = "custom"
notice_minutes = 2           # how early the heads-up notification appears

[advisory]
enabled = true
interval_minutes = 20
break_seconds = 20

[lock]
text_color = "#FFFFFF"
background_color = "#000000"
background = ""              # path to an image or video

[advanced]
idle_detection = true          # false: the timers never pause for inactivity
idle_threshold_minutes = 5     # used only when idle_detection = true
show_widget_at_start = true    # false: start minimized to the taskbar
```

## How the timers work

- With idle detection on (the default), timers count only while you are using the computer: after 5 minutes without keyboard or mouse input, they pause. Turn it off in Settings to count all the time, for example while watching a course.
- A completed mandatory break resets both timers.
- A completed advisory break resets only the advisory timer.
- Timers are frozen during any break.
- You can postpone a mandatory break, or skip it, until the continuous work time reaches **1.5 × the cycle length**. With the default Polish preset (5 minutes every 60), the longest possible stretch without a break is 90 minutes.

```mermaid
stateDiagram-v2
    [*] --> Working
    Working --> Advisory: advisory timer = 0 (mandatory break far away)
    Advisory --> Working: break ends (advisory timer reset)
    Working --> Notice: advisory timer = 0 and mandatory break within the notice time
    Notice --> Working: "Wait" or "Remind me in…"
    Notice --> Mandatory: mandatory timer = 0 or "Break now"
    Working --> Mandatory: mandatory timer = 0
    Mandatory --> Working: break ends (both timers reset)
```

> [!NOTE]
> The complete rules, including all edge cases, are in [docs/SPECIFICATION.md](docs/SPECIFICATION.md). The specification is currently written in Italian.

## Health notes

The default preset is 5 minutes every 60 minutes, as reported for Poland and Germany. The "italia" preset (15 minutes every 2 hours) reflects the general rule for computer work in Italy, unless a collective agreement says otherwise. Please verify the rules that apply to you before relying on them.

The advisory break of 20 seconds every 20 minutes is a widely used eye-care recommendation. It is a suggestion, not an obligation.

OcuBreak does not replace advice from a doctor or your occupational health physician.

## Exiting a break

During a break, you can end it early with the emergency key set in the settings. The default is **Ctrl+Alt+Shift+Q**. An early exit counts as a completed break.

The app must never block your computer permanently. If something goes wrong, you can always stop the process from another terminal, for example over SSH or on a virtual console (Ctrl+Alt+F3).

## Development

```bash
pip install -e ".[dev]"
pytest
```

## Roadmap

- [ ] Timer logic, with tests
- [ ] Widget and menu
- [ ] Full-screen lock on multiple monitors
- [ ] Image and video backgrounds
- [ ] Postpone and skip
- [ ] Autostart
- [ ] macOS support

## Support

If OcuBreak is useful to you, you can support its development on [Ko-fi](https://ko-fi.com/niccolovacca).

## License

Released under the [GNU General Public License v3.0](LICENSE). You are free to use, study, modify, and redistribute the software. If you distribute modified versions, they must remain open source under the same license.
