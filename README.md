# Linux Computer Use for WorkBuddy

A Computer Use skill for **WorkBuddy** on **Linux X11** desktops — screenshot, mouse, keyboard, scrolling, and window management via a single CLI script.

This fills the gap left by the official Windows/macOS-only Computer Use feature, bringing GUI automation to Ubuntu/Debian and other X11-based Linux distributions.

## Features

- **Screenshot** — full screen, a region, or a specific window (PNG)
- **Mouse** — click (left/right/middle, double-click), move, drag, scroll
- **Keyboard** — type text, press keys and combinations (`ctrl+c`, `alt+Tab`, `shift+End`, ...)
- **Windows** — list/filter windows, activate/focus, close

All commands output JSON for easy parsing by agents.

## Requirements

- Linux with an **X11** session (`XDG_SESSION_TYPE=x11`, `DISPLAY` set). **Wayland is not supported.**
- Python 3 with two user-level packages:

```bash
python3 -m pip install --user python-xlib Pillow
```

No root privileges and no system packages required.

## Installation

Copy the skill directory into your WorkBuddy user skills folder:

```bash
git clone https://github.com/MatthewJiang2006/Computer-Use-Skill-for-Ubuntu-X11-WorkBuddy.git
mkdir -p ~/.workbuddy/skills
cp -r Computer-Use-Skill-for-Ubuntu-X11-WorkBuddy ~/.workbuddy/skills/linux-computer-use
```

Then start a new WorkBuddy session — the skill is discovered automatically from `SKILL.md`.

## Quick Start

Set the script path to wherever you installed the skill:

```bash
SCRIPT=~/.workbuddy/skills/linux-computer-use/scripts/computer_use.py

python3 "$SCRIPT" info                          # check environment
python3 "$SCRIPT" screenshot -o /tmp/screen.png # take a screenshot
python3 "$SCRIPT" windows -f firefox            # find a window by name
python3 "$SCRIPT" click 640 360                 # click at (640, 360)
python3 "$SCRIPT" type "hello world"            # type text into the focused app
python3 "$SCRIPT" key ctrl+s                    # press Ctrl+S
```

See [SKILL.md](SKILL.md) for the full command reference and the recommended orient → act → verify workflow.

## Limitations

- **X11 only.** Wayland sessions are not supported (XTest is unavailable there).
- **`type` is Latin-1 only.** Chinese and other non-Latin characters cannot be typed directly via XTest — use an input method or clipboard paste instead.

## License

MIT
