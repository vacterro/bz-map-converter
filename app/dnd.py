"""Native Windows drag-and-drop for a Tkinter root window.

Tk has no built-in file drop support, so this module registers the
top-level HWND with DragAcceptFiles and subclasses its window procedure
to receive WM_DROPFILES. Paths are decoded with the wide API and handed
to the application callback on the Tk thread via root.after(0, ...).

If anything in the Win32 plumbing fails (non-Windows platform, missing
HWND, subclass refusal), enable() returns False and the application
falls back to the Browse buttons only.
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import sys

WM_DROPFILES = 0x0233
GWLP_WNDPROC = -4
WNDPROC_PTR = ctypes.WINFUNCTYPE(
    ctypes.c_longlong, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)


def _libraries():
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    shell32 = ctypes.WinDLL("shell32", use_last_error=True)
    user32.SetWindowLongPtrW.restype = ctypes.c_longlong
    user32.SetWindowLongPtrW.argtypes = [wt.HWND, ctypes.c_int, ctypes.c_longlong]
    user32.GetWindowLongPtrW.restype = ctypes.c_longlong
    user32.GetWindowLongPtrW.argtypes = [wt.HWND, ctypes.c_int]
    user32.CallWindowProcW.restype = ctypes.c_longlong
    user32.CallWindowProcW.argtypes = [
        ctypes.c_longlong, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
    shell32.DragAcceptFiles.restype = None
    shell32.DragAcceptFiles.argtypes = [wt.HWND, wt.BOOL]
    shell32.DragQueryFileW.restype = wt.UINT
    shell32.DragQueryFileW.argtypes = [wt.HDROP, wt.UINT, wt.LPWSTR, wt.UINT]
    shell32.DragFinish.restype = None
    shell32.DragFinish.argtypes = [wt.HDROP]
    return user32, shell32


class DropTarget:
    """Attaches file drag-and-drop to a Tk root window."""

    def __init__(self, root, on_paths):
        self.root = root
        self.on_paths = on_paths
        self._proc = None
        self._old = 0
        self._user32 = None

    def enable(self) -> bool:
        if sys.platform != "win32":
            return False
        try:
            user32, shell32 = _libraries()
            self._user32 = user32
            hwnd = user32.GetParent(self.root.winfo_id())
            if not hwnd:
                return False
            shell32.DragAcceptFiles(hwnd, True)
            # Keep the callback referenced for the window's lifetime;
            # the subclass procedure delegates everything else to Tk.
            outer = self

            def procedure(hwnd, message, wparam, lparam):
                if message == WM_DROPFILES:
                    try:
                        count = shell32.DragQueryFileW(
                            wt.HDROP(wparam), 0xFFFFFFFF, None, 0)
                        paths = []
                        for index in range(count):
                            size = shell32.DragQueryFileW(
                                wt.HDROP(wparam), index, None, 0)
                            buffer = ctypes.create_unicode_buffer(size + 1)
                            shell32.DragQueryFileW(
                                wt.HDROP(wparam), index, buffer, size + 1)
                            paths.append(buffer.value)
                    finally:
                        shell32.DragFinish(wt.HDROP(wparam))
                    self.root.after(0, outer.on_paths, paths)
                    return 0
                return user32.CallWindowProcW(
                    outer._old, hwnd, message, wparam, lparam)

            self._proc = WNDPROC_PTR(procedure)
            proc_addr = ctypes.cast(self._proc, ctypes.c_void_p).value or 0
            self._old = user32.SetWindowLongPtrW(hwnd, GWLP_WNDPROC, proc_addr)
            if not self._old:
                # SetWindowLongPtr refused; undo DragAcceptFiles.
                shell32.DragAcceptFiles(hwnd, False)
                return False
            self.root.protocol("WM_DELETE_WINDOW", self._chain_close())
            return True
        except Exception:  # noqa: BLE001 - feature is optional
            return False

    def _chain_close(self):
        outer = self
        original = self.root.protocol("WM_DELETE_WINDOW")

        def on_close():
            outer.disable()
            if original:
                original()
            else:
                outer.root.destroy()
        return on_close

    def disable(self):
        if self._user32 and self._old:
            try:
                hwnd = self._user32.GetParent(self.root.winfo_id())
                self._user32.SetWindowLongPtrW(
                    hwnd, GWLP_WNDPROC, self._old)
            except Exception:  # noqa: BLE001 - best effort teardown
                pass
        self._old = 0
