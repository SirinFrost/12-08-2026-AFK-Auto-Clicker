"""AFK auto clicker.

Clicks a screen spot you pick, at a rate you choose, until you stop it.
The desktop has to stay signed in and unlocked. A dark monitor is fine.
"""

from __future__ import annotations

import json
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox
import ctypes
from ctypes import wintypes
import winsound


def _app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


APP_DIR = _app_dir()
SETTINGS_PATH = APP_DIR / "settings.json"


def _asset_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", APP_DIR))
    return Path(__file__).resolve().parent / "assets"


def set_app_user_model_id() -> None:
    """Give this process its own taskbar identity so Windows does not reuse Python's icon."""
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("AFK.AutoClicker")
    except Exception:
        pass


def apply_window_icon(root: tk.Misc) -> None:
    ico = _asset_dir() / "icon.ico"
    if not ico.is_file():
        return
    try:
        root.iconbitmap(default=str(ico))
    except tk.TclError:
        pass

BG = "#161922"
CARD = "#222633"
TEXT = "#f2f4f8"
MUTED = "#a4adbe"
ACCENT = "#5b7cfa"
ACCENT_ACTIVE = "#4768e6"
DANGER = "#e85d5d"
DANGER_ACTIVE = "#d44c4c"
OK = "#3dce8a"
WARN = "#f0b429"
FIELD = "#12141c"
ERROR = "#ff8d8d"

INPUT_MOUSE = 0
INPUT_KEYBOARD = 1
KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_MIDDLEDOWN = 0x0020
MOUSEEVENTF_MIDDLEUP = 0x0040

WM_HOTKEY = 0x0312
WM_APP_HOTKEY = 0x8001
WM_APP_QUIT = 0x8002
MOD_NOREPEAT = 0x4000
ERROR_ALREADY_EXISTS = 183
HOTKEY_ID = 1

SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79

BUTTON_FLAGS = {
    "Left": (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP),
    "Right": (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP),
    "Middle": (MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP),
}

EMERGENCY_VK = 0x75
EMERGENCY_NAME = "F6"
GA_ROOT = 2
SW_RESTORE = 9

VK_NAMES = {
    0x08: "Backspace",
    0x09: "Tab",
    0x0D: "Enter",
    0x10: "Shift",
    0x11: "Ctrl",
    0x12: "Alt",
    0x14: "Caps Lock",
    0x1B: "Esc",
    0x20: "Space",
    0x21: "Page Up",
    0x22: "Page Down",
    0x23: "End",
    0x24: "Home",
    0x25: "Left",
    0x26: "Up",
    0x27: "Right",
    0x28: "Down",
    0x2D: "Insert",
    0x2E: "Delete",
    0x5B: "Left Win",
    0x5C: "Right Win",
    **{0x70 + index: f"F{index + 1}" for index in range(12)},
}

EXTENDED_VKS = {
    0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28,
    0x2C, 0x2D, 0x2E, 0x5B, 0x5C, 0x5D, 0x6F, 0xA3, 0xA5,
}

ULONG_PTR = ctypes.c_ulonglong if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_ulong

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class INPUT(ctypes.Structure):
    class _U(ctypes.Union):
        _fields_ = [
            ("mi", MOUSEINPUT),
            ("ki", KEYBDINPUT),
            ("hi", HARDWAREINPUT),
        ]

    _anonymous_ = ("u",)
    _fields_ = [
        ("type", wintypes.DWORD),
        ("u", _U),
    ]


class POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


class RECT(ctypes.Structure):
    _fields_ = [
        ("left", wintypes.LONG),
        ("top", wintypes.LONG),
        ("right", wintypes.LONG),
        ("bottom", wintypes.LONG),
    ]


class MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", RECT),
        ("rcWork", RECT),
        ("dwFlags", wintypes.DWORD),
    ]


class MSG(ctypes.Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND),
        ("message", wintypes.UINT),
        ("wParam", wintypes.WPARAM),
        ("lParam", wintypes.LPARAM),
        ("time", wintypes.DWORD),
        ("pt", POINT),
    ]


user32.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
user32.SetCursorPos.restype = wintypes.BOOL
user32.GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
user32.GetCursorPos.restype = wintypes.BOOL
user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
user32.SendInput.restype = wintypes.UINT
user32.GetSystemMetrics.argtypes = [ctypes.c_int]
user32.GetSystemMetrics.restype = ctypes.c_int
user32.MonitorFromPoint.argtypes = [POINT, wintypes.DWORD]
user32.MonitorFromPoint.restype = wintypes.HMONITOR
user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(MONITORINFO)]
user32.GetMonitorInfoW.restype = wintypes.BOOL
user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
user32.RegisterHotKey.restype = wintypes.BOOL
user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
user32.UnregisterHotKey.restype = wintypes.BOOL
user32.PeekMessageW.argtypes = [ctypes.POINTER(MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT, wintypes.UINT]
user32.PeekMessageW.restype = wintypes.BOOL
user32.GetMessageW.argtypes = [ctypes.POINTER(MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
user32.GetMessageW.restype = ctypes.c_int
user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.PostThreadMessageW.restype = wintypes.BOOL
user32.GetParent.argtypes = [wintypes.HWND]
user32.GetParent.restype = wintypes.HWND
user32.WindowFromPoint.argtypes = [POINT]
user32.WindowFromPoint.restype = wintypes.HWND
user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
user32.GetAncestor.restype = wintypes.HWND
user32.GetForegroundWindow.argtypes = []
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.GetWindowThreadProcessId.restype = wintypes.DWORD
user32.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]
user32.AttachThreadInput.restype = wintypes.BOOL
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.SetForegroundWindow.restype = wintypes.BOOL
user32.BringWindowToTop.argtypes = [wintypes.HWND]
user32.BringWindowToTop.restype = wintypes.BOOL
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.ShowWindow.restype = wintypes.BOOL
user32.IsIconic.argtypes = [wintypes.HWND]
user32.IsIconic.restype = wintypes.BOOL
user32.MapVirtualKeyW.argtypes = [wintypes.UINT, wintypes.UINT]
user32.MapVirtualKeyW.restype = wintypes.UINT
user32.LoadImageW.argtypes = [
    wintypes.HINSTANCE,
    wintypes.LPCWSTR,
    wintypes.UINT,
    ctypes.c_int,
    ctypes.c_int,
    wintypes.UINT,
]
user32.LoadImageW.restype = wintypes.HANDLE
user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.SendMessageW.restype = ctypes.c_ssize_t

IMAGE_ICON = 1
LR_LOADFROMFILE = 0x00000010
WM_SETICON = 0x0080
ICON_SMALL = 0
ICON_BIG = 1


def install_native_icon(*hwnds: int) -> list[int]:
    """Put the app icon on the title bar and taskbar. Tk's default on Windows is the Python logo."""
    ico = _asset_dir() / "icon.ico"
    if not ico.is_file():
        return []
    handles: list[int] = []
    targets = [hwnd for hwnd in hwnds if hwnd]
    for size, kind in ((16, ICON_SMALL), (32, ICON_BIG)):
        hicon = user32.LoadImageW(None, str(ico), IMAGE_ICON, size, size, LR_LOADFROMFILE)
        if not hicon:
            continue
        handles.append(int(hicon))
        for hwnd in targets:
            user32.SendMessageW(hwnd, WM_SETICON, kind, hicon)
    return handles
try:
    user32.SwitchToThisWindow.argtypes = [wintypes.HWND, wintypes.BOOL]
    user32.SwitchToThisWindow.restype = None
except AttributeError:
    pass
kernel32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
kernel32.CreateMutexW.restype = wintypes.HANDLE
kernel32.GetLastError.argtypes = []
kernel32.GetLastError.restype = wintypes.DWORD
kernel32.SetLastError.argtypes = [wintypes.DWORD]
kernel32.SetLastError.restype = None
kernel32.GetCurrentThreadId.argtypes = []
kernel32.GetCurrentThreadId.restype = wintypes.DWORD
kernel32.GetCurrentProcessId.argtypes = []
kernel32.GetCurrentProcessId.restype = wintypes.DWORD


def enable_dpi_awareness() -> None:
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            user32.SetProcessDPIAware()
        except Exception:
            pass


def virtual_screen() -> tuple[int, int, int, int]:
    return (
        user32.GetSystemMetrics(SM_XVIRTUALSCREEN),
        user32.GetSystemMetrics(SM_YVIRTUALSCREEN),
        user32.GetSystemMetrics(SM_CXVIRTUALSCREEN),
        user32.GetSystemMetrics(SM_CYVIRTUALSCREEN),
    )


def work_area_under_cursor() -> RECT:
    cursor = POINT()
    if not user32.GetCursorPos(ctypes.byref(cursor)):
        vx, vy, vw, vh = virtual_screen()
        return RECT(vx, vy, vx + vw, vy + vh)
    monitor = user32.MonitorFromPoint(cursor, 2)
    info = MONITORINFO()
    info.cbSize = ctypes.sizeof(MONITORINFO)
    if not monitor or not user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
        vx, vy, vw, vh = virtual_screen()
        return RECT(vx, vy, vx + vw, vy + vh)
    return info.rcWork


def use_dark_title_bar(widget: tk.Misc) -> None:
    hwnd = user32.GetParent(widget.winfo_id()) or widget.winfo_id()
    value = ctypes.c_int(1)
    try:
        dwmapi = ctypes.WinDLL("dwmapi")
        dwmapi.DwmSetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
        dwmapi.DwmSetWindowAttribute.restype = ctypes.c_long
        for attribute in (20, 19):
            if dwmapi.DwmSetWindowAttribute(hwnd, attribute, ctypes.byref(value), ctypes.sizeof(value)) == 0:
                return
    except Exception:
        return


class HotkeyListener:
    """Global emergency key without a keyboard hook.

    A low-level hook crashes Python 3.12 when it fires while Tk has released
    the GIL. RegisterHotKey posts a normal message to this thread instead.
    The key is registered only while clicking or picking a spot.
    """

    def __init__(self) -> None:
        self._triggered = threading.Event()
        self._ready = threading.Event()
        self._applied = threading.Event()
        self._registered = False
        self._ok = False
        self._thread_id = 0
        self._thread = threading.Thread(target=self._loop, name="afk-hotkey", daemon=True)
        self._thread.start()
        self._ready.wait(2)

    def consume_trigger(self) -> bool:
        fired = self._triggered.is_set()
        if fired:
            self._triggered.clear()
        return fired

    def set_hotkey(self, vk: int | None) -> bool:
        if not self._thread_id:
            return False
        self._applied.clear()
        posted = user32.PostThreadMessageW(self._thread_id, WM_APP_HOTKEY, int(vk or 0), 0)
        if not posted or not self._applied.wait(1):
            return False
        return self._ok

    def close(self) -> None:
        if self._thread_id:
            user32.PostThreadMessageW(self._thread_id, WM_APP_QUIT, 0, 0)
            self._thread.join(1)

    def _loop(self) -> None:
        self._thread_id = kernel32.GetCurrentThreadId()
        message = MSG()
        user32.PeekMessageW(ctypes.byref(message), None, 0, 0, 0)
        self._ready.set()
        while True:
            result = user32.GetMessageW(ctypes.byref(message), None, 0, 0)
            if result <= 0:
                break
            if message.message == WM_HOTKEY:
                self._triggered.set()
            elif message.message == WM_APP_HOTKEY:
                self._apply(int(message.wParam))
            elif message.message == WM_APP_QUIT:
                self._apply(0)
                break

    def _apply(self, vk: int) -> None:
        if self._registered:
            user32.UnregisterHotKey(None, HOTKEY_ID)
            self._registered = False
        if vk:
            self._registered = bool(user32.RegisterHotKey(None, HOTKEY_ID, MOD_NOREPEAT, vk))
            self._ok = self._registered
        else:
            self._ok = True
        self._applied.set()


def point_on_screen(x: int, y: int) -> bool:
    vx, vy, vw, vh = virtual_screen()
    return vx <= x < vx + vw and vy <= y < vy + vh


def key_label(vk: int, keysym: str = "") -> str:
    if vk in VK_NAMES:
        return VK_NAMES[vk]
    if len(keysym) == 1:
        return keysym.upper()
    if keysym:
        return keysym.replace("_", " ")
    return f"Key {vk}"


def _window_pid(hwnd: int) -> int:
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return int(pid.value)


def _same_process(first: int, second: int) -> bool:
    if not first or not second:
        return False
    return _window_pid(first) == _window_pid(second)


def target_window(x: int, y: int, our_hwnd: int) -> int:
    found = user32.WindowFromPoint(POINT(int(x), int(y)))
    if not found:
        raise OSError("No window is under that spot.")
    root = user32.GetAncestor(found, GA_ROOT) or found
    root_id = int(root)
    found_id = int(found)
    ours = int(our_hwnd) if our_hwnd else 0
    if ours and (root_id == ours or found_id == ours or _window_pid(root) == kernel32.GetCurrentProcessId()):
        raise OSError("That spot is on this clicker. Pick a spot in the other app.")
    return root_id


def focus_window(hwnd: int) -> bool:
    foreground = user32.GetForegroundWindow()
    if _same_process(foreground, hwnd):
        return True
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, SW_RESTORE)
    current = kernel32.GetCurrentThreadId()
    threads = []
    for thread in (
        user32.GetWindowThreadProcessId(foreground, None) if foreground else 0,
        user32.GetWindowThreadProcessId(hwnd, None),
    ):
        if thread and thread != current and thread not in threads:
            if user32.AttachThreadInput(current, thread, True):
                threads.append(thread)
    user32.BringWindowToTop(hwnd)
    user32.SetForegroundWindow(hwnd)
    try:
        user32.SwitchToThisWindow(hwnd, True)
    except Exception:
        pass
    for thread in threads:
        user32.AttachThreadInput(current, thread, False)
    time.sleep(0.03)
    return _same_process(user32.GetForegroundWindow(), hwnd)


def send_click(x: int, y: int, button: str) -> None:
    """Move to a pixel and click. Raises OSError if Windows rejects the input."""
    if not user32.SetCursorPos(int(x), int(y)):
        raise OSError("Could not move the pointer. The desktop may be locked.")

    down, up = BUTTON_FLAGS[button]
    _send_button(down)
    time.sleep(0.015)
    _send_button(up)


def send_key(vk: int) -> None:
    """Press and release a key with a hardware scan code so the focused app receives it."""
    if vk == EMERGENCY_VK:
        raise OSError(f"{EMERGENCY_NAME} is the emergency stop and cannot be sent.")
    scan = user32.MapVirtualKeyW(vk, 0)
    if not scan:
        raise OSError("That key cannot be sent.")
    flags = KEYEVENTF_SCANCODE
    if vk in EXTENDED_VKS:
        flags |= KEYEVENTF_EXTENDEDKEY
    _send_key(vk, scan, flags)
    time.sleep(0.02)
    _send_key(vk, scan, flags | KEYEVENTF_KEYUP)


def deliver_input(x: int, y: int, button: str, key_vk: int | None, our_hwnd: int) -> None:
    """Focus the app under the spot, then click there and optionally press a key."""
    hwnd = target_window(x, y, our_hwnd)
    focused = focus_window(hwnd)
    if key_vk and not focused:
        raise OSError("Could not focus the other app, so the keystroke was not sent.")
    send_click(x, y, button)
    if key_vk:
        if not _same_process(user32.GetForegroundWindow(), hwnd):
            raise OSError("The other app lost focus before the keystroke was sent.")
        send_key(key_vk)


def _send_button(flag: int) -> None:
    event = INPUT()
    event.type = INPUT_MOUSE
    event.mi.dwFlags = flag
    sent = user32.SendInput(1, ctypes.byref(event), ctypes.sizeof(INPUT))
    if sent == 1:
        return
    _raise_input_error("Click")


def _send_key(vk: int, scan: int, flags: int) -> None:
    event = INPUT()
    event.type = INPUT_KEYBOARD
    event.ki.wVk = vk
    event.ki.wScan = scan
    event.ki.dwFlags = flags
    sent = user32.SendInput(1, ctypes.byref(event), ctypes.sizeof(INPUT))
    if sent == 1:
        return
    _raise_input_error("Keystroke")


def _raise_input_error(kind: str) -> None:
    code = ctypes.get_last_error()
    if code == 5:
        raise OSError(
            f"{kind} blocked. If the other app is running as administrator, start this one as administrator too."
        )
    raise OSError(f"Windows rejected the {kind.lower()} (error {code}).")


def check_input_struct() -> None:
    bits = ctypes.sizeof(ctypes.c_void_p) * 8
    expected = 40 if bits == 64 else 28
    actual = ctypes.sizeof(INPUT)
    if actual != expected:
        raise RuntimeError(f"Mouse input layout is {actual} bytes; Windows expects {expected}.")


def acquire_single_instance() -> bool:
    kernel32.SetLastError(0)
    handle = kernel32.CreateMutexW(None, False, "Local\\AFKAutoClicker_12082026")
    if not handle:
        return True
    return kernel32.GetLastError() != ERROR_ALREADY_EXISTS


class App:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("AFK Auto Clicker")
        apply_window_icon(self.root)
        self.root.configure(bg=BG)
        self.root.resizable(False, False)

        self.state = "idle"
        self.point: tuple[int, int] | None = None
        self._cps = 1.0
        self._clicks = 0
        self._remaining = 0
        self._overlay: tk.Toplevel | None = None
        self._closing = False
        self.hotkey_ok = True
        self.key_vk: int | None = None
        self.key_name = ""
        self._hwnd = 0
        self.listener = HotkeyListener()

        self.cps_var = tk.StringVar(value="1.0")
        self.delay_var = tk.StringVar(value="3")
        self.button_var = tk.StringVar(value="Left")

        self._build()
        self._load_settings()
        self.cps_var.trace_add("write", lambda *_: self._update_interval())
        self._update_interval()
        self._update_hotkey_hint()
        self._refresh_point()
        self._refresh_key()
        self._refresh_controls()
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.after(40, self._poll)
        self._center()
        child = int(self.root.winfo_id())
        parent = int(user32.GetParent(child) or 0)
        self._hwnd = parent or child
        self._icon_handles = install_native_icon(self._hwnd, child)
        self.root.after(50, lambda: install_native_icon(self._hwnd, child))

    def run(self) -> None:
        self.root.mainloop()

    def _logo_image(self) -> tk.PhotoImage | None:
        png = _asset_dir() / "icon-header.png"
        if not png.is_file():
            png = _asset_dir() / "icon.png"
        if not png.is_file():
            return None
        try:
            self._logo_ref = tk.PhotoImage(file=str(png))
        except tk.TclError:
            return None
        return self._logo_ref

    def close(self) -> None:
        self._closing = True
        self.state = "idle"
        self._stop_choosing_key()
        self._save_settings()
        self._close_overlay()
        self._disarm_hotkey()
        self.listener.close()
        self.root.destroy()

    def _build(self) -> None:
        outer = tk.Frame(self.root, bg=BG, padx=22, pady=18)
        outer.pack(fill="both", expand=True)

        header = tk.Frame(outer, bg=BG)
        header.pack(fill="x", pady=(0, 14))
        logo = self._logo_image()
        if logo is not None:
            tk.Label(header, image=logo, bg=BG).pack(side="left", padx=(0, 12))
        titles = tk.Frame(header, bg=BG)
        titles.pack(side="left", fill="x", expand=True)
        tk.Label(
            titles,
            text="AFK Auto Clicker",
            bg=BG,
            fg=TEXT,
            font=("Segoe UI", 20, "bold"),
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            titles,
            text="Clicks a spot you choose so a session stays active.",
            bg=BG,
            fg=MUTED,
            font=("Segoe UI", 10),
            anchor="w",
            wraplength=340,
            justify="left",
        ).pack(fill="x", pady=(4, 0))

        status_card = self._card(outer)
        self._section(status_card, "Status")
        self.status_label = tk.Label(
            status_card,
            text="Ready",
            bg=CARD,
            fg=TEXT,
            font=("Segoe UI", 14, "bold"),
            anchor="w",
            wraplength=380,
            justify="left",
        )
        self.status_label.pack(fill="x", pady=(6, 0))

        point_card = self._card(outer)
        self._section(point_card, "Click spot")
        self.point_label = tk.Label(
            point_card,
            text="No spot selected",
            bg=CARD,
            fg=TEXT,
            font=("Segoe UI", 14, "bold"),
            anchor="w",
        )
        self.point_label.pack(fill="x", pady=(6, 2))
        tk.Label(
            point_card,
            text="The pointer jumps to this spot for each click.",
            bg=CARD,
            fg=MUTED,
            font=("Segoe UI", 9),
            anchor="w",
        ).pack(fill="x", pady=(0, 10))
        self.pick_btn = self._button(
            point_card,
            "Pick location",
            self.pick_location,
            ACCENT,
            ACCENT_ACTIVE,
        )
        self.pick_btn.pack(fill="x")

        speed_card = self._card(outer)
        self._section(speed_card, "Clicks per second")
        speed_row = tk.Frame(speed_card, bg=CARD)
        speed_row.pack(fill="x", pady=(8, 0))
        self.cps_entry = tk.Spinbox(
            speed_row,
            from_=0.1,
            to=20.0,
            increment=0.1,
            format="%.1f",
            textvariable=self.cps_var,
            width=6,
            justify="center",
            bg=FIELD,
            fg=TEXT,
            buttonbackground=CARD,
            insertbackground=TEXT,
            relief="flat",
            highlightthickness=1,
            highlightbackground="#343a4d",
            highlightcolor=ACCENT,
            font=("Segoe UI", 12),
        )
        self.cps_entry.pack(side="left")
        self.interval_label = tk.Label(
            speed_row,
            text="",
            bg=CARD,
            fg=MUTED,
            font=("Segoe UI", 10),
            anchor="w",
        )
        self.interval_label.pack(side="left", padx=(12, 0))

        delay_row = tk.Frame(speed_card, bg=CARD)
        delay_row.pack(fill="x", pady=(12, 0))
        tk.Label(
            delay_row,
            text="Wait after Start",
            bg=CARD,
            fg=TEXT,
            font=("Segoe UI", 10),
        ).pack(side="left")
        self.delay_entry = tk.Spinbox(
            delay_row,
            from_=0,
            to=15,
            increment=1,
            textvariable=self.delay_var,
            width=4,
            justify="center",
            bg=FIELD,
            fg=TEXT,
            buttonbackground=CARD,
            insertbackground=TEXT,
            relief="flat",
            highlightthickness=1,
            highlightbackground="#343a4d",
            highlightcolor=ACCENT,
            font=("Segoe UI", 12),
        )
        self.delay_entry.pack(side="left", padx=(10, 6))
        tk.Label(
            delay_row,
            text="seconds, so you can switch apps",
            bg=CARD,
            fg=MUTED,
            font=("Segoe UI", 10),
        ).pack(side="left")

        options = self._card(outer)
        columns = tk.Frame(options, bg=CARD)
        columns.pack(fill="x")
        columns.columnconfigure(0, weight=1)
        columns.columnconfigure(1, weight=1)

        left = tk.Frame(columns, bg=CARD)
        right = tk.Frame(columns, bg=CARD)
        left.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        right.grid(row=0, column=1, sticky="ew", padx=(8, 0))

        self._section(left, "Mouse button")
        self.button_menu = self._option_menu(left, self.button_var, list(BUTTON_FLAGS))
        self.button_menu.pack(anchor="w", pady=(8, 0))

        self._section(right, "Emergency stop")
        tk.Label(
            right,
            text=EMERGENCY_NAME,
            bg=FIELD,
            fg=TEXT,
            font=("Segoe UI", 11),
            padx=12,
            pady=4,
        ).pack(anchor="w", pady=(8, 0))

        key_row = tk.Frame(options, bg=CARD)
        key_row.pack(fill="x", pady=(14, 0))
        self._section(key_row, "Keystroke")
        self.key_label = tk.Label(
            key_row,
            text="No key",
            bg=CARD,
            fg=TEXT,
            font=("Segoe UI", 14, "bold"),
            anchor="w",
        )
        self.key_label.pack(fill="x", pady=(6, 8))
        key_buttons = tk.Frame(key_row, bg=CARD)
        key_buttons.pack(fill="x")
        key_buttons.columnconfigure(0, weight=1)
        key_buttons.columnconfigure(1, weight=1)
        self.choose_btn = self._button(key_buttons, "Choose key", self.choose_key, ACCENT, ACCENT_ACTIVE)
        self.clear_btn = self._button(key_buttons, "Clear", self.clear_key, "#3a4158", "#4a5168")
        self.choose_btn.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.clear_btn.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        tk.Label(
            key_row,
            text="Optional. Sent to the app at the click spot, with each click.",
            bg=CARD,
            fg=MUTED,
            font=("Segoe UI", 9),
            anchor="w",
        ).pack(fill="x", pady=(8, 0))

        self.hotkey_hint = tk.Label(
            options,
            text="",
            bg=CARD,
            fg=MUTED,
            font=("Segoe UI", 9),
            anchor="w",
            wraplength=380,
            justify="left",
        )
        self.hotkey_hint.pack(fill="x", pady=(10, 0))

        actions = tk.Frame(outer, bg=BG)
        actions.pack(fill="x", pady=(16, 8))
        actions.columnconfigure(0, weight=1)
        actions.columnconfigure(1, weight=1)
        self.start_btn = self._button(actions, "Start", self.start, ACCENT, ACCENT_ACTIVE)
        self.stop_btn = self._button(actions, "Stop", self.stop, DANGER, DANGER_ACTIVE)
        self.start_btn.grid(row=0, column=0, sticky="ew", padx=(0, 6), ipady=6)
        self.stop_btn.grid(row=0, column=1, sticky="ew", padx=(6, 0), ipady=6)

        tk.Label(
            outer,
            text=(
                "Clicks land while you are signed in, the PC is awake, and the desktop is unlocked. "
                "A monitor that has only gone dark is fine."
            ),
            bg=BG,
            fg=MUTED,
            font=("Segoe UI", 9),
            anchor="w",
            wraplength=400,
            justify="left",
        ).pack(fill="x", pady=(6, 0))

    def _card(self, parent: tk.Widget) -> tk.Frame:
        frame = tk.Frame(parent, bg=CARD, padx=16, pady=14)
        frame.pack(fill="x", pady=(0, 10))
        return frame

    def _section(self, parent: tk.Widget, text: str) -> None:
        tk.Label(
            parent,
            text=text.upper(),
            bg=CARD,
            fg=MUTED,
            font=("Segoe UI", 8, "bold"),
            anchor="w",
        ).pack(fill="x")

    def _button(
        self,
        parent: tk.Widget,
        text: str,
        command,
        bg: str,
        active: str,
    ) -> tk.Button:
        return tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg="white",
            activebackground=active,
            activeforeground="white",
            disabledforeground="#d5d8e2",
            relief="flat",
            bd=0,
            padx=12,
            pady=8,
            font=("Segoe UI", 11, "bold"),
            cursor="hand2",
        )

    def _option_menu(self, parent: tk.Widget, variable: tk.StringVar, values: list[str]) -> tk.OptionMenu:
        menu = tk.OptionMenu(parent, variable, *values)
        menu.configure(
            bg=FIELD,
            fg=TEXT,
            activebackground=ACCENT,
            activeforeground="white",
            highlightthickness=1,
            highlightbackground="#343a4d",
            highlightcolor=ACCENT,
            relief="flat",
            bd=0,
            padx=8,
            font=("Segoe UI", 11),
            anchor="w",
        )
        menu["menu"].configure(
            bg=CARD,
            fg=TEXT,
            activebackground=ACCENT,
            activeforeground="white",
            font=("Segoe UI", 11),
            bd=0,
        )
        return menu

    def _center(self) -> None:
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        area = work_area_under_cursor()
        area_width = area.right - area.left
        area_height = area.bottom - area.top
        x = area.left + max(0, (area_width - width) // 2)
        y = area.top + max(0, (area_height - height) // 2)
        self.root.geometry(f"+{x}+{y}")
        use_dark_title_bar(self.root)

    def _set_status(self, text: str, kind: str) -> None:
        colors = {
            "idle": TEXT,
            "wait": WARN,
            "run": OK,
            "stop": ERROR,
            "error": ERROR,
        }
        self.status_label.configure(text=text, fg=colors[kind])

    def _update_interval(self) -> None:
        cps = self._parse_cps()
        if cps is None:
            self.interval_label.configure(text="Use 0.1 to 20")
            return
        gap = 1.0 / cps
        if gap >= 1:
            self.interval_label.configure(text=f"One click every {gap:.1f} s")
        else:
            self.interval_label.configure(text=f"One click every {gap * 1000:.0f} ms")

    def _update_hotkey_hint(self) -> None:
        if not self.hotkey_ok:
            text = f"{EMERGENCY_NAME} is already used by another app. Use the Stop button."
        else:
            text = f"{EMERGENCY_NAME} is fixed. It stops immediately and cannot be chosen as the keystroke."
        self.hotkey_hint.configure(text=text)

    def _arm_hotkey(self) -> bool:
        self.hotkey_ok = self.listener.set_hotkey(EMERGENCY_VK)
        self._update_hotkey_hint()
        return self.hotkey_ok

    def _disarm_hotkey(self) -> None:
        self.listener.set_hotkey(None)
        self.hotkey_ok = True
        if not self._closing:
            self._update_hotkey_hint()

    def _refresh_point(self) -> None:
        if self.point is None:
            self.point_label.configure(text="No spot selected")
            self.pick_btn.configure(text="Pick location")
            return
        x, y = self.point
        self.point_label.configure(text=f"X {x}    Y {y}")
        self.pick_btn.configure(text="Pick a new spot")

    def _refresh_key(self) -> None:
        if self.key_vk is None:
            self.key_label.configure(text="No key")
        else:
            self.key_label.configure(text=self.key_name or key_label(self.key_vk))

    def _refresh_controls(self) -> None:
        busy = self.state != "idle"
        self._set_enabled(self.pick_btn, not busy, ACCENT)
        self._set_enabled(self.cps_entry, not busy, FIELD)
        self._set_enabled(self.delay_entry, not busy, FIELD)
        self._set_enabled(self.button_menu, not busy, FIELD)
        self._set_enabled(self.choose_btn, not busy, ACCENT)
        self._set_enabled(self.clear_btn, not busy and self.key_vk is not None, "#4c556b")
        self._set_enabled(self.start_btn, self.state == "idle" and self.point is not None, ACCENT)
        self._set_enabled(self.stop_btn, busy, DANGER)

    def _set_enabled(self, widget: tk.Widget, enabled: bool, bg: str) -> None:
        widget.configure(
            state="normal" if enabled else "disabled",
            bg=bg if enabled else "#3a4158",
            cursor="hand2" if enabled else "arrow",
        )

    def _parse_cps(self) -> float | None:
        try:
            value = float(self.cps_var.get().strip())
        except ValueError:
            return None
        if value < 0.1 or value > 20:
            return None
        return value

    def _parse_delay(self) -> int:
        try:
            value = int(float(self.delay_var.get().strip()))
        except ValueError:
            return 3
        return max(0, min(15, value))

    def _load_settings(self) -> None:
        try:
            data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return
        if not isinstance(data, dict):
            return

        try:
            cps = float(data.get("cps", 1.0))
        except (TypeError, ValueError):
            cps = 1.0
        cps = min(20.0, max(0.1, cps))
        self.cps_var.set(f"{cps:.1f}")

        try:
            delay = int(data.get("start_delay", 3))
        except (TypeError, ValueError):
            delay = 3
        self.delay_var.set(str(max(0, min(15, delay))))

        button = data.get("button", "Left")
        self.button_var.set(button if button in BUTTON_FLAGS else "Left")
        vk = data.get("key_vk")
        name = data.get("key_name", "")
        if type(vk) is int and vk != EMERGENCY_VK and 1 <= vk <= 0xFE:
            self.key_vk = vk
            self.key_name = str(name) if isinstance(name, str) and name else key_label(vk)

        x, y = data.get("x"), data.get("y")
        if type(x) in (int, float) and type(y) in (int, float):
            self.point = (int(x), int(y))

    def _save_settings(self) -> None:
        cps = self._parse_cps()
        x = None if self.point is None else self.point[0]
        y = None if self.point is None else self.point[1]
        data = {
            "cps": 1.0 if cps is None else cps,
            "button": self.button_var.get() if self.button_var.get() in BUTTON_FLAGS else "Left",
            "key_vk": self.key_vk,
            "key_name": self.key_name,
            "start_delay": self._parse_delay(),
            "x": x,
            "y": y,
        }
        try:
            SETTINGS_PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        except OSError:
            pass

    def choose_key(self) -> None:
        if self.state != "idle":
            return
        self.state = "choosing_key"
        self._refresh_controls()
        self._set_status(f"Press the key to send. Esc cancels. {EMERGENCY_NAME} cannot be used.", "wait")
        self.root.bind_all("<KeyPress>", self._on_choose_key)
        self.root.focus_force()

    def _on_choose_key(self, event: tk.Event) -> str:
        if self.state != "choosing_key":
            return "break"
        vk = int(event.keycode)
        if vk == EMERGENCY_VK or event.keysym == EMERGENCY_NAME:
            self._set_status(f"{EMERGENCY_NAME} is the emergency stop and cannot be sent.", "error")
            return "break"
        if event.keysym == "Escape":
            self._stop_choosing_key()
            self.state = "idle"
            self._set_status("Key choice cancelled.", "idle")
            self._refresh_controls()
            return "break"
        self.key_vk = vk
        self.key_name = key_label(vk, str(event.keysym))
        self._stop_choosing_key()
        self.state = "idle"
        self._save_settings()
        self._refresh_key()
        self._set_status(f"Keystroke set to {self.key_name}.", "idle")
        self._refresh_controls()
        return "break"

    def _stop_choosing_key(self) -> None:
        try:
            self.root.unbind_all("<KeyPress>")
        except tk.TclError:
            pass

    def clear_key(self) -> None:
        if self.state != "idle":
            return
        self.key_vk = None
        self.key_name = ""
        self._save_settings()
        self._refresh_key()
        self._refresh_controls()
        self._set_status("Keystroke cleared.", "idle")

    def pick_location(self) -> None:
        if self.state != "idle":
            return
        self.state = "picking"
        self._arm_hotkey()
        self._refresh_controls()
        self._set_status("Click the spot you want. Esc cancels.", "wait")

        vx, vy, vw, vh = virtual_screen()
        overlay = tk.Toplevel(self.root)
        overlay.overrideredirect(True)
        overlay.geometry(f"{vw}x{vh}+{vx}+{vy}")
        overlay.configure(bg="#0b1020", cursor="crosshair")
        overlay.attributes("-topmost", True)
        overlay.attributes("-alpha", 0.45)

        message = tk.Label(
            overlay,
            text="Click the spot to keep active\nEsc cancels",
            bg="#0b1020",
            fg="white",
            font=("Segoe UI", 22, "bold"),
            justify="center",
            cursor="crosshair",
        )
        message.place(relx=0.5, y=48, anchor="n")
        message.bind("<Button-1>", self._overlay_click)

        overlay.bind("<Button-1>", self._overlay_click)
        overlay.bind("<Escape>", lambda _event: self.cancel_pick())
        overlay.update_idletasks()
        overlay.lift()
        overlay.focus_force()
        try:
            overlay.grab_set()
        except tk.TclError:
            pass
        self._overlay = overlay

    def _overlay_click(self, event: tk.Event) -> str:
        self.point = (int(event.x_root), int(event.y_root))
        self._close_overlay()
        self.state = "idle"
        self._disarm_hotkey()
        self._save_settings()
        self._refresh_point()
        self._set_status("Spot saved. You can start clicking.", "idle")
        self._refresh_controls()
        self.root.lift()
        self.root.focus_force()
        return "break"

    def _close_overlay(self) -> None:
        overlay = self._overlay
        self._overlay = None
        if overlay is None:
            return
        try:
            overlay.grab_release()
        except tk.TclError:
            pass
        try:
            overlay.destroy()
        except tk.TclError:
            pass

    def cancel_pick(self) -> None:
        if self.state != "picking":
            self._close_overlay()
            return
        self._close_overlay()
        self.state = "idle"
        self._disarm_hotkey()
        self.root.title("AFK Auto Clicker")
        self._set_status("Pick cancelled.", "idle")
        self._refresh_controls()

    def start(self) -> None:
        if self.state != "idle" or self.point is None:
            return
        cps = self._parse_cps()
        if cps is None:
            self._set_status("Set clicks per second between 0.1 and 20.", "error")
            return
        if not point_on_screen(*self.point):
            self._set_status("That spot is off the screen. Pick a new one.", "error")
            return

        self._cps = cps
        self._clicks = 0
        self._save_settings()
        self._arm_hotkey()
        delay = self._parse_delay()
        if delay <= 0:
            self.state = "running"
            self.root.title("Clicking — AFK Auto Clicker")
            self._set_status("Clicking · 0 sent", "run")
            self._refresh_controls()
            self.root.after(1, self._click_tick)
            return

        self.state = "countdown"
        self._remaining = delay
        self._refresh_controls()
        self._countdown_tick()

    def stop(self) -> None:
        self.emergency_stop(from_hotkey=False)

    def emergency_stop(self, from_hotkey: bool) -> None:
        if self.state == "idle":
            return
        was = self.state
        self._close_overlay()
        self._stop_choosing_key()
        self.state = "idle"
        self._disarm_hotkey()
        self.root.title("AFK Auto Clicker")
        if was == "picking":
            self._set_status("Pick cancelled.", "idle")
        elif was == "choosing_key":
            self._set_status("Key choice cancelled.", "idle")
        elif from_hotkey:
            self._set_status(f"Stopped with {EMERGENCY_NAME}.", "stop")
            try:
                winsound.MessageBeep(winsound.MB_OK)
            except RuntimeError:
                pass
        else:
            self._set_status("Stopped.", "stop")
        self._refresh_controls()

    def _countdown_tick(self) -> None:
        if self.state != "countdown":
            return
        if self._remaining <= 0:
            self.state = "running"
            self.root.title("Clicking — AFK Auto Clicker")
            self._set_status("Clicking · 0 sent", "run")
            self._refresh_controls()
            self._click_tick()
            return
        self.root.title(f"Starting in {self._remaining} — AFK Auto Clicker")
        self._set_status(f"Switch to the other app. Starting in {self._remaining}…", "wait")
        self._remaining -= 1
        self.root.after(1000, self._countdown_tick)

    def _click_tick(self) -> None:
        if self.state != "running":
            return
        if self.listener.consume_trigger():
            self.emergency_stop(from_hotkey=True)
            return
        if self.point is None:
            self.emergency_stop(from_hotkey=False)
            return

        started = time.perf_counter()
        try:
            deliver_input(
                self.point[0],
                self.point[1],
                self.button_var.get(),
                self.key_vk,
                self._hwnd,
            )
        except OSError as exc:
            self.state = "idle"
            self._disarm_hotkey()
            self.root.title("AFK Auto Clicker")
            self._set_status(str(exc), "error")
            self._refresh_controls()
            return

        if self.state != "running":
            return
        if self.listener.consume_trigger():
            self.emergency_stop(from_hotkey=True)
            return
        self._clicks += 1
        if self.key_vk:
            detail = f"Click and {self.key_name} · {self._clicks} sent"
        else:
            detail = f"Clicking · {self._clicks} sent"
        self._set_status(detail, "run")
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        delay_ms = max(1, int(round(1000 / self._cps)) - elapsed_ms)
        self.root.after(delay_ms, self._click_tick)

    def _poll(self) -> None:
        if self._closing:
            return
        try:
            if self.listener.consume_trigger():
                self.emergency_stop(from_hotkey=True)
            self.root.after(40, self._poll)
        except tk.TclError:
            return


def main() -> None:
    set_app_user_model_id()
    enable_dpi_awareness()
    if not acquire_single_instance():
        root = tk.Tk()
        apply_window_icon(root)
        root.withdraw()
        messagebox.showinfo("AFK Auto Clicker", "The auto clicker is already open.")
        root.destroy()
        return
    try:
        check_input_struct()
    except RuntimeError as exc:
        root = tk.Tk()
        apply_window_icon(root)
        root.withdraw()
        messagebox.showerror("AFK Auto Clicker", str(exc))
        root.destroy()
        return
    App().run()


if __name__ == "__main__":
    main()
