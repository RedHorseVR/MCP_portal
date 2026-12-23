"""Bring the portal's window forward WITHOUT taking focus: restored if minimized, never maximized, size and place kept. Focus stays with the window whose button was pressed.
Windows has its own calls for this (user32); elsewhere Qt restores and raises."""
import sys

from PySide6.QtCore import Qt

SHOW_NO_ACTIVATE = 4                                        # SW_SHOWNOACTIVATE: restores a minimized window and leaves the focus where it is
TOPMOST, NOT_TOPMOST = -1, -2
KEEP = 0x0001 | 0x0002 | 0x0010                             # SWP_NOSIZE, SWP_NOMOVE, SWP_NOACTIVATE


def forward(window):
    if sys.platform != 'win32':
        if window.isMinimized():
            window.setWindowState(window.windowState() & ~Qt.WindowMinimized)
        window.raise_()
        return
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.WinDLL('user32', use_last_error=True)
    user32.IsIconic.argtypes = [wintypes.HWND]
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]
    handle = int(window.winId())
    if user32.IsIconic(handle):
        user32.ShowWindow(handle, SHOW_NO_ACTIVATE)
    for place in (TOPMOST, NOT_TOPMOST):                    # on top of the others once, not kept there
        if not user32.SetWindowPos(handle, place, 0, 0, 0, 0, KEEP):
            raise ctypes.WinError(ctypes.get_last_error())
