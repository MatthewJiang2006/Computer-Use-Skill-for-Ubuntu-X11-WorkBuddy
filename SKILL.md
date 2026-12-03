---
name: linux-computer-use
description: Control a Linux X11 desktop through screenshots, mouse, keyboard, scrolling and window management. This skill should be used when the user asks WorkBuddy to operate GUI applications on Linux/Ubuntu, click buttons, type into apps, take a screenshot of the screen or a window, or automate repetitive desktop tasks. Only applies to X11 sessions; Wayland is not supported.
agent_created: true
---

# Linux Computer Use

## Overview

Provides full desktop control on Linux X11 systems (Ubuntu / Debian) via a single CLI script. It captures the screen, injects mouse/keyboard events with XTest, and manages windows — enabling WorkBuddy to perform GUI operations that have no API or CLI equivalent.

**Hard requirement:** An X11 session (`XDG_SESSION_TYPE=x11` / `DISPLAY` set). Wayland sessions are not supported by this skill.

## Safety Rules

- Only operate the desktop after the user explicitly requests a GUI action or grants permission for a task that requires it.
- Before clicking in a window, take a screenshot and confirm the target. Never blind-click.
- Never type credentials, payment info, or personal data into unattended windows.
- Prefer `activate` + `screenshot` + precise coordinates over rapid sequences of blind actions.
- After finishing a GUI task, take a final screenshot to verify the result.
- Close any helper/test windows created during automation.

## Quick Start

All commands are invoked through the bundled script. It outputs JSON to stdout.

```bash
# Replace <skill-dir> with the installed skill directory (e.g. ~/.workbuddy/skills/linux-computer-use)
SCRIPT=<skill-dir>/scripts/computer_use.py

# Check environment
python3 "$SCRIPT" info

# Take a screenshot (saved to /tmp by default, or use -o PATH)
python3 "$SCRIPT" screenshot -o /tmp/screen.png

# Then inspect the screenshot with the image-viewing tool before acting.
```

## Standard Workflow

1. **Orient**: `screenshot` → inspect the image → identify target coordinates or window id.
2. **Focus**: `windows --name-filter <name>` to find the window → `activate <window_id>`.
3. **Act**: `click` / `type` / `key` / `scroll` / `drag` with precise coordinates.
4. **Verify**: `screenshot` again → confirm the result before reporting to the user.

For GUI tasks with multiple steps, repeat the orient → act → verify loop after each meaningful change.

## Command Reference

### Screen & environment

| Command | Purpose | Example |
|---|---|---|
| `info` | Display size, XTest availability | `python3 "$SCRIPT" info` |
| `screenshot [-o PATH] [--x X --y Y --width W --height H] [--window ID]` | Capture full screen, a region, or one window | `python3 "$SCRIPT" screenshot -o /tmp/s.png` |
| `mouse-pos` | Current pointer coordinates | `python3 "$SCRIPT" mouse-pos` |

`--window` takes a window id in hex (`0x...`) from `windows`. The screenshot is saved as PNG; read it with the image-viewing tool to see what is on screen.

### Mouse

| Command | Purpose | Example |
|---|---|---|
| `click X Y [-b left\|right\|middle] [-c COUNT]` | Click at absolute screen coordinates. `-c 2` = double click. Omit X/Y to click at current pointer. | `python3 "$SCRIPT" click 640 360` |
| `move X Y` | Move pointer to absolute position | `python3 "$SCRIPT" move 100 200` |
| `drag X1 Y1 X2 Y2 [--steps N]` | Drag with left button along a path | `python3 "$SCRIPT" drag 100 100 500 300` |
| `scroll up\|down\|left\|right [-a AMOUNT] [--x X --y Y]` | Scroll wheel; optional pointer reposition first | `python3 "$SCRIPT" scroll down -a 5` |

### Keyboard

| Command | Purpose | Example |
|---|---|---|
| `type TEXT [--delay SEC]` | Type text at the focused element. Latin-1 only. Use `--` before text starting with `-`. | `python3 "$SCRIPT" type -- "hello world"` |
| `key COMBO [-c COUNT]` | Press a key or key combination | `python3 "$SCRIPT" key ctrl+a` |

Supported key names:
- Modifiers: `ctrl`, `alt`, `shift`, `super` (also `control`, `meta`, `cmd`, `win`)
- Special: `enter`/`return`, `esc`, `tab`, `space`, `backspace`, `delete`, `up`, `down`, `left`, `right`, `home`, `end`, `pageup`, `pagedown`, `insert`, `menu`, `f1`–`f12`
- Any single printable character, e.g. `a`, `A`, `1`, `!`
- Combinations: `ctrl+c`, `ctrl+shift+s`, `alt+Tab`, `shift+End`, `super`

**Note:** `type` cannot input Chinese or other non-Latin characters directly — XTest has no Unicode keysym for them. For Chinese text: use an input method already active in the target app, or use `key ctrl+v` after placing text on the clipboard (e.g. via a GTK/Qt app or `xsel`/`xclip` if available). The JSON response lists any skipped characters in `skipped_non_latin`.

### Windows

| Command | Purpose | Example |
|---|---|---|
| `windows [--name-filter TEXT]` | List windows with id, name, class, geometry. Filter by name or class (case-insensitive). | `python3 "$SCRIPT" windows -f firefox` |
| `activate WINDOW_ID` | Focus and raise a window. Accepts hex (`0x...`) or decimal id. | `python3 "$SCRIPT" activate 0xABC123` |
| `close-window WINDOW_ID` | Destroy a window (use only for helper/test windows) | `python3 "$SCRIPT" close-window 0xABC123` |

## Output Format

Every command prints one JSON object. Check `"status": "ok"` before continuing; on failure it returns `{"status": "error", "error": "..."}`.

## Troubleshooting

- **XTEST extension not available**: The session is likely Wayland. Check `echo $XDG_SESSION_TYPE`. No fix within this skill — switch to an X11 session.
- **Nothing happens on click/type**: The target window may not have focus. Run `activate <window_id>` first, then `screenshot` to confirm.
- **Screenshot is black or blank**: Some fullscreen apps or secure windows block X11 capture. Capture a different window with `--window`.
- **Key combination does nothing**: The target app may not bind that shortcut. Verify with `screenshot` after the action.
- **Pillow / python-xlib missing**: Reinstall user-level deps: `python3 -m pip install --user python-xlib Pillow`.

## Resources

### scripts/
- `computer_use.py` — the complete CLI controller. All functionality is in this single file; no other resources are required.
