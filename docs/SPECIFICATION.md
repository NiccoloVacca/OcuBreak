# Functional specification – OcuBreak (v0.1, draft)

This document describes the expected behavior of the application. It is the source of truth for the implementation and the tests. The Italian version is [SPECIFICA.it.md](SPECIFICA.it.md). All open decisions are listed in section 10.

## 1. Goal

A desktop application that reminds you to take breaks and, when needed, enforces them, at two levels:

- **Mandatory break**: locks the screen with a full-screen overlay on every monitor.
- **Advisory break**: a short break (default 20 seconds every 20 minutes) with a notification, which can optionally block the screen.

Platforms: **Windows 10 and 11**, and **Linux with X11**. macOS comes in a later phase.

## 2. Technology stack

- Python 3.11+, with no external Python dependencies
- **Tkinter** (included with Python) for the widget, the settings menu, notification popups, and the lock overlay
- **ctypes** to read input idle time from the XScreenSaver extension of libX11 (no additional library)
- Configuration in **TOML**, read with `tomllib`. Writing uses a small internal serializer
- Tests with **pytest**. The timer logic is separate from the UI and tested without a screen

Processes:
- **Persistent process**: timers, widget, menu, and settings. The only process that stays in memory.
- **Lock overlay**: a separate process, started only during a break and terminated at its end.
- **Notification popups**: small borderless Tk windows, bottom-right of the screen.

## 2.1 Platforms

Supported platforms: **Windows 10 and 11**, and **Linux with X11**. macOS comes in a later phase.

Timer logic, configuration, and the user interface are platform-neutral. Operating-system specifics live in `src/ocubreak/platforms/`:

| Feature | Windows | Linux (X11) |
|---|---|---|
| Input idle time | `GetLastInputInfo` via ctypes | XScreenSaver extension via ctypes (libXss), when available; otherwise the countdown never pauses |
| Monitors | `EnumDisplayMonitors`, physical pixels (DPI awareness enabled at startup) | Xinerama, one window per screen |
| Configuration file | `%APPDATA%\ocubreak\config.toml` | `~/.config/ocubreak/config.toml` |
| Autostart | VBScript in the per-user Startup folder, running `OcuBreak.exe` or `pythonw.exe -m ocubreak` | `.desktop` file in `~/.config/autostart/` |
| Reopening | "OcuBreak" entry in the Start menu; a second launch contacts the running copy via 127.0.0.1 | a second launch contacts the running copy via 127.0.0.1 |
| Icon | `OcuBreak.ico` in the executable; PNG in the window | PNG in the window and in the `.desktop` file |
| Input capture during a break | Topmost full-screen windows, one per monitor | X11 keyboard and pointer grab |

On Windows, Ctrl+Alt+Del is handled by the system and cannot be blocked by an ordinary application, and the Windows key can still open the Start menu. The lock covers every screen and captures input for OcuBreak windows. The emergency key stays available at all times.

## 3. Settings

The settings menu is a window with tabs. Each tab groups related fields.

### 3.1 "Mandatory break" tab

| Field | Type | Default | Notes |
|---|---|---|---|
| Preset | drop-down | 5 min every 60 | Options: 15 min every 120, 5 min every 60, 5 min every 45, 10 min every 90, Custom |
| Cycle length (minutes) | number | 60 | Active only with "Custom" |
| Break length (minutes) | number | 5 | Active only with "Custom" |
| Notice (minutes) | number, 1 to 10 | 2 | How early the heads-up notification appears |

### 3.2 "Advisory break" tab

| Field | Type | Default | Notes |
|---|---|---|---|
| Enabled | toggle | Yes | If off, no advisory notifications |
| Interval (minutes) | number | 20 | Customizable |
| Break length (seconds) | number | 20 | Customizable |

### 3.3 "Lock appearance" tab

| Field | Type | Default |
|---|---|---|
| Timer text color | color picker | white |
| Background color | color picker | black |
| Fit | menu (fill, fit, tile) | fill |
| Custom message | text | "Look at a distant point for at least 20 seconds" (advisory breaks only) |

### 3.4 "Shortcuts" tab

| Field | Default |
|---|---|
| Emergency exit key from the lock | Ctrl+Alt+Shift+Q (configurable) |

### 3.5 "Advanced" tab

| Field | Type | Default |
|---|---|---|
| Detect inactivity | toggle | Yes |
| Idle threshold (minutes) | number, active only when "Detect inactivity" is on | 5 |
| Language | drop-down: English, Italiano | English |
| Start OcuBreak at session login | toggle | Yes (Windows and Linux) |
| Show the widget when OcuBreak starts | toggle | Yes |

When "Detect inactivity" is off, the countdown never pauses for inactivity. This suits someone following a course who still wants the breaks.

## 4. Always-available interface

### 4.1 Menu

Opened from the widget's ☰ button or by right-clicking the widget. Entries use full text, in this order:

1. Status: "Active" or "Disabled"
2. Next mandatory break in: mm:ss
3. Next advisory break in: mm:ss
4. ---
5. Start mandatory break now
6. Start advisory break now
7. Skip the next break (available only if the postpone margin allows it)
7b. Remind me in… (available only if the postpone margin allows it)
8. ---
9. Turn off / Turn on
10. Settings…
11. Hide widget
12. Quit

### 4.2 Timer widget

- Small, borderless window, always on top, draggable.
- Two lines in the style of a phone timer: "Mandatory  01:23:45" and "Advisory  00:12:08".
- Visibly stops during breaks and shows "On break".
- ☰ button always visible, to open the menu.
- The widget can be hidden from the menu ("Hide widget").

### 4.3 "Off" state

The "Turn off" button stops all timers, and no notifications or locks are shown. The widget shows "Disabled". "Turn on" restarts from a reset cycle.

### 4.4 Opening without commands

- On Windows, the main entry point is the "OcuBreak" entry in the Start menu. On Linux, the program is started with the `ocubreak` command from a terminal. An applications-menu launcher is planned for a later version.
- If the app is already running, opening it again does not start a second copy: the running copy shows the widget again. The mechanism is a local connection on 127.0.0.1, with the port written to a file next to the configuration.
- Terminal commands to start or stop the timers do not exist yet. They are planned for a later version.

## 5. Timer logic

### 5.1 Definitions

- `T_M`: time left until the next mandatory break.
- `T_A`: time left until the next advisory break.
- `P`: notice time (minutes) before the mandatory break.
- `D`: length of the mandatory break.
- `d = T_M` at the moment `T_A` reaches zero.

### 5.2 Active time

- Timers run only while the user is active.
- If idle detection is on and there is no mouse or keyboard input for the idle threshold (default 5 minutes), the timers stop without resetting. They resume on the next input. With idle detection off, the timers never stop for inactivity.
- During any break (mandatory or advisory), both timers are frozen, as described below.

### 5.3 Mandatory break

- Starts when `T_M` reaches zero, or when the user starts it manually or confirms with "Break now".
- Length: `D`. During the break the screen is covered by the overlay, with a countdown.
- At the end of the break: **both timers reset** (`T_M = M`, `T_A = advisory interval`).
- If a notice or advisory notification is open, it is closed when the mandatory break starts.

### 5.4 Advisory break

- Starts when `T_A` reaches zero, unless one of the conflict cases in 5.5 applies.
- Length: configured duration, default 20 seconds. The overlay shows "Look at a distant point for at least 20 seconds".
- At the end of the break: **only `T_A` resets**. `T_M` resumes from where it was.
- Manual start: same length and the same reset rule.

### 5.5 Conflict between advisory and mandatory breaks

When `T_A` reaches zero, `d` is evaluated:

| Case | Behavior |
|---|---|
| `d ≤ 20 s` | No heads-up and no advisory notification. The mandatory break starts right after. |
| `20 s < d ≤ P` | A **notice** appears once, when the mandatory timer reaches `P`: a discreet notification, "Mandatory break in X minutes", with the buttons **Break now**, **Wait**, **Remind me in…**, **Skip the next break**. No advisory notification appears in this range. |
| `d > P` | The **advisory notification** appears, more visible but compact, with the buttons **Break now** (starts the 20-second advisory break), **Skip the next break** (if the margin allows it), and **Ignore**. |

The heads-up depends only on the mandatory timer: it fires when `T_M` reaches `P`, once per cycle, and is re-armed after a postponement. `P` is the value set in Settings; the 20-second threshold is fixed.

- **Break now** in the notice: starts the mandatory break immediately. At its end, both timers reset.
- **Wait**: closes the notification. No effect on the timers. The mandatory break starts when `T_M` reaches zero.

### 5.6 Skip the next break

- Available in the notice, in the advisory notification, and in the menu.
- Effect: **both timers reset** (`T_M = M`, `T_A = interval`). No break is taken.
- Delay produced: `M − T_M`, that is, the difference between the new break time and the expected one.
- The skip is allowed only if the new break, at `continuous_time + M`, respects the cap in 5.10.

### 5.7 Manual start

- "Start mandatory break now": as in 5.3, with the timers reset at the end.
- "Start advisory break now": as in 5.4, only `T_A` resets at the end.
- In both cases, the timers are frozen during the break.

### 5.8 Early exit from a break

- The break is ended with the emergency key set in Shortcuts. Default: Ctrl+Alt+Shift+Q.
- X11 has no standard equivalent of Ctrl+Alt+Del. Ctrl+Alt+Backspace is often disabled, so it is not the default.
- Exiting early counts the break as **completed**: the timers reset as at the end of a normal break. A user who needs to get back to work is not penalized.
- The system must never become unreachable: the lock is always handled by a process that can be terminated from a terminal (for example over SSH or a TTY).

### 5.9 Postponing

- "Remind me in x" moves the mandatory break by `x` active minutes, without resetting the timers. See 5.10.
- "Skip the next break", in contrast, resets the timers, as in 5.6.
- Postponing is allowed, but it must never block the application.

### 5.10 Continuous-work cap and postpone margin

- **Cap**: continuous work cannot exceed `1.5 × M`. It is measured as active time since the last completed mandatory break. Skips do not reset this count.
- **Postpone margin**: `1.5 × M − continuous_time − T_M`. It is how far the user can still move the break. There is no separate pool. It is restored after each completed mandatory break. The widget shows it as "Postpone left: X min".
- **Remind me in x**: `x` ranges from 1 minute to the lesser of `M/2` and the postpone margin. It moves `T_M` by `+x`. The notice reappears when `T_M` returns to `P`, that is, after `x` active minutes.
- **Skip**: allowed only if `continuous_time + M ≤ 1.5 × M`, that is, if `continuous_time ≤ M/2`.
- Postponing is available only in the notice and in the menu. It does not appear in the advisory notification.

## 6. Lock overlay

- A full-screen window on **all monitors** at once, always on top.
- Prevents use of the computer: it grabs the mouse and keyboard, and ignores Alt+F4 and Esc.
- Shows the countdown, the break type, and the configured message.
- Background: the color chosen with the color picker, with a live preview. Image and video backgrounds are not planned.
- Message: custom text for the advisory break, up to 140 characters. If empty, the standard message is used.
- Eye-rest tips: during each break a tip is shown, picked at random from six, never the same twice in a row. Five have a short animation (transparent GIF).
- When the countdown ends, the overlay closes and the timers follow the rules in section 5.

## 7. Startup and persistence

- Automatic start at login: on Windows through a script in the Startup folder, on Linux through a `.desktop` file in `~/.config/autostart/`.
- If "Show the widget when OcuBreak starts" is off, the window stays minimized to the taskbar at startup.
- After a restart, the cycle starts from zero. The timer state is not saved. This keeps the code simpler.
- Configuration in `~/.config/ocubreak/config.toml`.

## 8. Non-functional requirements

- Negligible CPU use at rest: no polling more frequent than once per second.
- The overlay must stay visible even when the computer is under load.
- All timer logic must be covered by automated tests, with simulated time.

## 9. Out of scope for version 0.1

- macOS (later version)
- Wayland (not supported)
- Usage statistics
- Synchronization across multiple computers

## 10. Decisions made

1. No separate pool. The limit is the continuous-work cap of `1.5 × M`. Skips and "Remind me in" consume the same margin.
1b. "Remind me in x": `x` from 1 to min(`M/2`, postpone margin).
2. Default emergency key: Ctrl+Alt+Shift+Q, configurable.
3. An interrupted mandatory break counts as completed.
4. After a restart, the cycle starts from zero.
5. The advisory notification also includes "Skip the next break".

Still to verify in practice: the memory use of the persistent process, and keyboard grab behavior across different window managers.

## Sounds

With `[sounds] enabled = true` (the default), the app plays:

- a soft bubble when a notice appears (heads-up or advisory break);
- a 5-second alarm-clock countdown, once, when the mandatory break is 5 seconds away;
- a wave when the mandatory break starts;
- a soft breath when an advisory break starts.

The sounds are WAV files generated by `packaging/make_sounds.py` (standard library only) and bundled with the app. On Windows they play through `winsound`; on Linux through `paplay`, `pw-play` or `aplay`, if installed. Without a player the sound is skipped silently. The spoken "break started" voice is not included.

## First-run guide

On first launch a window with nine pages appears: welcome, widget, menu, advisory break, mandatory break, postponing and skipping, leaving a break, settings and sounds. It closes with Done or the window's close button. It is shown only once: `[interface] tutorial_done` is saved in the configuration file, and saving the settings does not show it again.

## Update check

With `[advanced] check_updates = true` (the default), at start OcuBreak asks GitHub for the latest published release and compares the version number. If a newer one exists, it says so once, with a dialog and an entry at the bottom of the ☰ menu that opens the release page. It does not download or install anything, and sends nothing beyond the request. The change applies from the next start.
