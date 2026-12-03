#!/usr/bin/env python3
"""Linux X11 desktop control CLI for WorkBuddy.

Uses python-xlib + XTest for input injection and Pillow for screenshots.
No root privileges or system packages required.
All commands output JSON to stdout.
"""

import argparse
import json
import os
import sys
import time

try:
    from Xlib import X, XK, display
    from Xlib.ext import xtest
    from Xlib.protocol import event as xevent
except ImportError as e:
    print(json.dumps({"status": "error", "error": f"python-xlib not installed: {e}"}))
    sys.exit(1)


def get_display():
    d = display.Display()
    if not d.query_extension("XTEST"):
        raise RuntimeError("XTEST extension not available on this X server")
    return d


def out(obj):
    print(json.dumps(obj, ensure_ascii=False))


def err(msg):
    out({"status": "error", "error": str(msg)})
    sys.exit(1)


# ---------- helpers ----------

MODIFIER_KEYS = {
    "ctrl": "Control_L",
    "control": "Control_L",
    "alt": "Alt_L",
    "shift": "Shift_L",
    "super": "Super_L",
    "meta": "Super_L",
    "cmd": "Super_L",
    "win": "Super_L",
}

SPECIAL_KEYS = {
    "enter": "Return", "return": "Return", "esc": "Escape", "escape": "Escape",
    "tab": "Tab", "space": "space", "backspace": "BackSpace", "delete": "Delete",
    "up": "Up", "down": "Down", "left": "Left", "right": "Right",
    "home": "Home", "end": "End", "pageup": "Prior", "pagedown": "Next",
    "insert": "Insert", "menu": "Menu", "print": "Print",
    "f1": "F1", "f2": "F2", "f3": "F3", "f4": "F4", "f5": "F5", "f6": "F6",
    "f7": "F7", "f8": "F8", "f9": "F9", "f10": "F10", "f11": "F11", "f12": "F12",
    "numlock": "Num_Lock", "capslock": "Caps_Lock", "scrolllock": "Scroll_Lock",
}


def resolve_keysym(name):
    low = name.lower()
    if low in SPECIAL_KEYS:
        name = SPECIAL_KEYS[low]
    ks = XK.string_to_keysym(name)
    if ks == 0:
        ks = XK.string_to_keysym(name.capitalize())
    return ks


def keycode_for(d, keysym):
    return d.keysym_to_keycode(keysym)


def fake_key(d, keycode, press=True):
    xtest.fake_input(d, X.KeyPress if press else X.KeyRelease, keycode)


def parse_combo(combo):
    """Parse 'ctrl+shift+a' into (modifier names, main key name)."""
    parts = [p.strip() for p in combo.split("+") if p.strip()]
    if not parts:
        raise ValueError("empty key combination")
    mods, main = [], parts[-1]
    for p in parts[:-1]:
        low = p.lower()
        if low in MODIFIER_KEYS:
            mods.append(MODIFIER_KEYS[low])
        else:
            raise ValueError(f"unknown modifier: {p}")
    return mods, main


def press_combo(d, combo):
    mods, main = parse_combo(combo)
    if len(main) == 1 and main.isprintable() and main not in MODIFIER_KEYS:
        keysym = ord(main)
    else:
        keysym = resolve_keysym(main)
    main_code = keycode_for(d, keysym)
    if not main_code:
        raise ValueError(f"cannot resolve key: {main}")

    mod_codes = [keycode_for(d, resolve_keysym(m)) for m in mods]
    mod_codes = [c for c in mod_codes if c]

    # 对于需要 shift 才能输入的字符（如大写字母、符号），自动补 shift
    need_shift = False
    if len(main) == 1 and main.isprintable():
        if d.keycode_to_keysym(main_code, 0) != keysym and d.keycode_to_keysym(main_code, 1) == keysym:
            need_shift = True

    for c in mod_codes:
        fake_key(d, c, True)
        d.sync()
        time.sleep(0.02)  # 让 X server 先处理修饰键按下
    if need_shift and "Shift_L" not in mods:
        fake_key(d, keycode_for(d, resolve_keysym("Shift_L")), True)
        d.sync()
        time.sleep(0.02)
    fake_key(d, main_code, True)
    d.sync()
    time.sleep(0.02)
    fake_key(d, main_code, False)
    d.sync()
    if need_shift and "Shift_L" not in mods:
        fake_key(d, keycode_for(d, resolve_keysym("Shift_L")), False)
        d.sync()
    for c in reversed(mod_codes):
        fake_key(d, c, False)
        d.sync()
    time.sleep(0.02)


# ---------- commands ----------

def cmd_info(args):
    d = get_display()
    root = d.screen().root
    g = root.get_geometry()
    out({
        "status": "ok",
        "display": d.get_display_name(),
        "screen_count": d.screen_count(),
        "width": g.width,
        "height": g.height,
        "depth": root.get_depth() if hasattr(root, "get_depth") else 24,
        "xtest": True,
    })


def cmd_screenshot(args):
    from PIL import Image
    d = get_display()
    root = d.screen().root
    sg = root.get_geometry()

    x, y, w, h = args.x, args.y, args.width, args.height
    if args.window:
        win = d.create_resource_object("window", int(args.window, 16) if isinstance(args.window, str) else args.window)
        wg = win.get_geometry()
        # 转换为屏幕绝对坐标
        x, y = wg.x, wg.y
        w, h = wg.width, wg.height

    if w is None or h is None:
        w, h = sg.width - x, sg.height - y
    x = max(0, min(x, sg.width - 1))
    y = max(0, min(y, sg.height - 1))
    w = max(1, min(w, sg.width - x))
    h = max(1, min(h, sg.height - y))

    raw = root.get_image(x, y, w, h, X.ZPixmap, 0xffffffff)
    img = Image.frombytes("RGB", (w, h), raw.data, "raw", "BGRX")

    path = args.output
    if not path:
        path = os.path.join(os.environ.get("TMPDIR", "/tmp"), f"wb-screen-{int(time.time() * 1000)}.png")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    img.save(path)

    out({"status": "ok", "path": os.path.abspath(path), "width": w, "height": h, "offset_x": x, "offset_y": y})


BUTTONS = {"left": 1, "middle": 2, "right": 3, "back": 8, "forward": 9}


def cmd_click(args):
    d = get_display()
    x, y = args.x, args.y
    if x is not None and y is not None:
        xtest.fake_input(d, X.MotionNotify, x=int(x), y=int(y))
        d.sync()
        time.sleep(0.05)
    btn = BUTTONS[args.button]
    count = max(1, args.count)
    for _ in range(count):
        xtest.fake_input(d, X.ButtonPress, btn)
        xtest.fake_input(d, X.ButtonRelease, btn)
        d.sync()
        if count > 1:
            time.sleep(0.08)
    out({"status": "ok", "action": "click", "button": args.button, "count": count, "x": x, "y": y})


def cmd_move(args):
    d = get_display()
    if args.relative:
        xtest.fake_input(d, X.MotionNotify, x=0, y=0, detail=0)
        # 相对移动需要用 XWarpPointer
        root = d.screen().root
        root.warp_pointer(args.x, args.y)
    else:
        root = d.screen().root
        root.warp_pointer(args.x, args.y)
    d.sync()
    out({"status": "ok", "action": "move", "x": args.x, "y": args.y, "relative": args.relative})


def cmd_drag(args):
    d = get_display()
    root = d.screen().root
    btn = BUTTONS[args.button]
    steps = max(1, args.steps)
    root.warp_pointer(args.x1, args.y1)
    d.sync()
    time.sleep(0.1)
    xtest.fake_input(d, X.ButtonPress, btn)
    d.sync()
    for i in range(1, steps + 1):
        nx = int(args.x1 + (args.x2 - args.x1) * i / steps)
        ny = int(args.y1 + (args.y2 - args.y1) * i / steps)
        root.warp_pointer(nx, ny)
        d.sync()
        time.sleep(0.02)
    xtest.fake_input(d, X.ButtonRelease, btn)
    d.sync()
    out({"status": "ok", "action": "drag", "from": [args.x1, args.y1], "to": [args.x2, args.y2]})


def cmd_type(args):
    d = get_display()
    text = args.text
    delay = args.delay
    skipped = []
    for char in text:
        if char == "\n":
            press_combo(d, "Return")
            time.sleep(delay)
            continue
        if char == "\t":
            press_combo(d, "Tab")
            time.sleep(delay)
            continue
        if ord(char) > 0xFF:
            skipped.append(char)
            continue
        keysym = ord(char)
        code = keycode_for(d, keysym)
        if not code:
            skipped.append(char)
            continue
        need_shift = False
        if d.keycode_to_keysym(code, 0) != keysym and d.keycode_to_keysym(code, 1) == keysym:
            need_shift = True
        if need_shift:
            fake_key(d, keycode_for(d, resolve_keysym("Shift_L")), True)
        fake_key(d, code, True)
        fake_key(d, code, False)
        if need_shift:
            fake_key(d, keycode_for(d, resolve_keysym("Shift_L")), False)
        d.sync()
        time.sleep(delay)
    out({
        "status": "ok",
        "action": "type",
        "length": len(text),
        "skipped_non_latin": "".join(skipped) if skipped else None,
        "note": "Non-Latin characters (e.g. Chinese) cannot be typed directly via XTest; use an input method or clipboard." if skipped else None,
    })


def cmd_key(args):
    d = get_display()
    count = max(1, args.count)
    for _ in range(count):
        press_combo(d, args.combo)
        if count > 1:
            time.sleep(0.05)
    out({"status": "ok", "action": "key", "combo": args.combo, "count": count})


def cmd_scroll(args):
    d = get_display()
    if args.x is not None and args.y is not None:
        d.screen().root.warp_pointer(args.x, args.y)
        d.sync()
        time.sleep(0.05)
    # 4=up, 5=down, 6=left, 7=right
    direction_btn = {"up": 4, "down": 5, "left": 6, "right": 7}[args.direction]
    for _ in range(max(1, args.amount)):
        xtest.fake_input(d, X.ButtonPress, direction_btn)
        xtest.fake_input(d, X.ButtonRelease, direction_btn)
        d.sync()
        time.sleep(0.03)
    out({"status": "ok", "action": "scroll", "direction": args.direction, "amount": args.amount})


def cmd_mouse_pos(args):
    d = get_display()
    root = d.screen().root
    p = root.query_pointer()
    out({"status": "ok", "x": p.root_x, "y": p.root_y})


def iter_windows(d):
    root = d.screen().root
    net_client_list = d.intern_atom("_NET_CLIENT_LIST")
    try:
        prop = root.get_full_property(net_client_list, X.AnyPropertyType)
        ids = list(prop.value) if prop else []
    except Exception:
        ids = []
    if ids:
        for wid in ids:
            try:
                yield d.create_resource_object("window", wid)
            except Exception:
                pass
    else:
        for w in root.query_tree().children:
            yield w


def cmd_windows(args):
    d = get_display()
    results = []
    for w in iter_windows(d):
        try:
            g = w.get_geometry()
            name = w.get_wm_name() or ""
            cls = w.get_wm_class() or []
            attrs = w.get_attributes()
            if g.width < 1 or g.height < 1:
                continue
            results.append({
                "id": hex(w.id),
                "name": name,
                "class": cls,
                "x": g.x, "y": g.y,
                "width": g.width, "height": g.height,
                "mapped": attrs.map_state != X.IsUnmapped,
            })
        except Exception:
            continue
    if args.name_filter:
        f = args.name_filter.lower()
        results = [r for r in results if f in (r["name"] or "").lower() or f in " ".join(r["class"]).lower()]
    out({"status": "ok", "count": len(results), "windows": results})


def cmd_activate(args):
    d = get_display()
    wid = args.window_id
    wid = int(wid, 16) if isinstance(wid, str) and wid.lower().startswith("0x") else int(wid)
    win = d.create_resource_object("window", wid)
    root = d.screen().root

    # EWMH 方式
    try:
        atom = d.intern_atom("_NET_ACTIVE_WINDOW")
        msg = xevent.ClientMessage(
            window=win,
            client_type=atom,
            data=(32, [1, X.CurrentTime, 0, 0, 0]),
        )
        root.send_event(msg, event_mask=X.SubstructureRedirectMask | X.SubstructureNotifyMask)
    except Exception:
        pass
    # 后备方式
    try:
        win.configure(stack_mode=X.Above)
        win.set_input_focus(X.RevertToParent, X.CurrentTime)
    except Exception:
        pass
    d.sync()
    out({"status": "ok", "action": "activate", "window": hex(wid)})


def cmd_close_window(args):
    d = get_display()
    wid = args.window_id
    wid = int(wid, 16) if isinstance(wid, str) and wid.lower().startswith("0x") else int(wid)
    win = d.create_resource_object("window", wid)
    try:
        win.destroy()
        d.sync()
        out({"status": "ok", "action": "close", "window": hex(wid)})
    except Exception as e:
        err(f"failed to close window: {e}")


# ---------- main ----------

def main():
    parser = argparse.ArgumentParser(description="Linux X11 desktop control")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("info", help="Get display info").set_defaults(func=cmd_info)

    p = sub.add_parser("screenshot", help="Capture screenshot")
    p.add_argument("--output", "-o", help="Output PNG path (default: /tmp/wb-screen-*.png)")
    p.add_argument("--x", type=int, default=0)
    p.add_argument("--y", type=int, default=0)
    p.add_argument("--width", type=int)
    p.add_argument("--height", type=int)
    p.add_argument("--window", help="Window id (hex) to capture")
    p.set_defaults(func=cmd_screenshot)

    p = sub.add_parser("click", help="Mouse click")
    p.add_argument("x", type=int, nargs="?")
    p.add_argument("y", type=int, nargs="?")
    p.add_argument("--button", "-b", choices=list(BUTTONS), default="left")
    p.add_argument("--count", "-c", type=int, default=1, help="Click count (2=double click)")
    p.set_defaults(func=cmd_click)

    p = sub.add_parser("move", help="Move mouse")
    p.add_argument("x", type=int)
    p.add_argument("y", type=int)
    p.add_argument("--relative", "-r", action="store_true")
    p.set_defaults(func=cmd_move)

    p = sub.add_parser("drag", help="Drag mouse")
    p.add_argument("x1", type=int); p.add_argument("y1", type=int)
    p.add_argument("x2", type=int); p.add_argument("y2", type=int)
    p.add_argument("--button", "-b", choices=list(BUTTONS), default="left")
    p.add_argument("--steps", type=int, default=20)
    p.set_defaults(func=cmd_drag)

    p = sub.add_parser("type", help="Type text (Latin-1 only)")
    p.add_argument("text")
    p.add_argument("--delay", type=float, default=0.02)
    p.set_defaults(func=cmd_type)

    p = sub.add_parser("key", help="Press key or combo, e.g. ctrl+c, alt+Tab, Return")
    p.add_argument("combo")
    p.add_argument("--count", "-c", type=int, default=1)
    p.set_defaults(func=cmd_key)

    p = sub.add_parser("scroll", help="Scroll wheel")
    p.add_argument("direction", choices=["up", "down", "left", "right"])
    p.add_argument("--amount", "-a", type=int, default=3)
    p.add_argument("--x", type=int)
    p.add_argument("--y", type=int)
    p.set_defaults(func=cmd_scroll)

    sub.add_parser("mouse-pos", help="Get current mouse position").set_defaults(func=cmd_mouse_pos)

    p = sub.add_parser("windows", help="List windows")
    p.add_argument("--name-filter", "-f")
    p.set_defaults(func=cmd_windows)

    p = sub.add_parser("activate", help="Activate/focus a window")
    p.add_argument("window_id")
    p.set_defaults(func=cmd_activate)

    p = sub.add_parser("close-window", help="Close a window")
    p.add_argument("window_id")
    p.set_defaults(func=cmd_close_window)

    args = parser.parse_args()
    try:
        args.func(args)
    except Exception as e:
        err(f"{type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
