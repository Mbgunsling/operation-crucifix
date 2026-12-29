"""Start the engine on a separate, invisible Windows desktop. Nothing appears
on the user's screen and keyboard focus is never taken, whatever windows the
engine opens (its start-up window, the game, an error box)."""
import ctypes
import msvcrt
import os
import subprocess
import time
from ctypes import wintypes

DESKTOP = "CrucifixHidden"


class STARTUPINFO(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD), ("lpReserved", wintypes.LPWSTR), ("lpDesktop", wintypes.LPWSTR),
        ("lpTitle", wintypes.LPWSTR), ("dwX", wintypes.DWORD), ("dwY", wintypes.DWORD),
        ("dwXSize", wintypes.DWORD), ("dwYSize", wintypes.DWORD),
        ("dwXCountChars", wintypes.DWORD), ("dwYCountChars", wintypes.DWORD),
        ("dwFillAttribute", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
        ("wShowWindow", wintypes.WORD), ("cbReserved2", wintypes.WORD),
        ("lpReserved2", ctypes.c_void_p), ("hStdInput", wintypes.HANDLE),
        ("hStdOutput", wintypes.HANDLE), ("hStdError", wintypes.HANDLE),
    ]


class PROCESS_INFORMATION(ctypes.Structure):
    _fields_ = [("hProcess", wintypes.HANDLE), ("hThread", wintypes.HANDLE),
                ("dwProcessId", wintypes.DWORD), ("dwThreadId", wintypes.DWORD)]


def run(command, log, cwd, timeout, until=None):
    """Run command (a list) hidden, its console output going to the file log.

    Stops when the program exits, when until(text so far) is true, or after
    timeout seconds. Returns (output text, True if it did not time out).
    """
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    user32.CreateDesktopW.restype = wintypes.HANDLE
    kernel32.CreateProcessW.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR, ctypes.c_void_p,
                                        ctypes.c_void_p, wintypes.BOOL, wintypes.DWORD,
                                        ctypes.c_void_p, wintypes.LPCWSTR, ctypes.c_void_p,
                                        ctypes.c_void_p]
    kernel32.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
    kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    desktop = user32.CreateDesktopW(DESKTOP, None, None, 0, 0x10000000, None)
    if not desktop:
        raise OSError(f"could not create the hidden desktop: {ctypes.get_last_error()}")
    out = open(log, "wb")
    handle = msvcrt.get_osfhandle(out.fileno())
    os.set_handle_inheritable(handle, True)
    info = STARTUPINFO()
    info.cb = ctypes.sizeof(info)
    info.lpDesktop = DESKTOP
    info.dwFlags = 0x100          # use the output handles below
    info.hStdOutput = handle
    info.hStdError = handle
    made = PROCESS_INFORMATION()
    ok = kernel32.CreateProcessW(None, ctypes.create_unicode_buffer(subprocess.list2cmdline(command)),
                                 None, None, True, 0, None, str(cwd), ctypes.byref(info),
                                 ctypes.byref(made))
    if not ok:
        user32.CloseDesktop(desktop)
        raise OSError(f"could not start the engine: {ctypes.get_last_error()}")

    def text():
        with open(log, "r", errors="replace") as f:
            return f.read()

    finished = False
    end = time.time() + timeout
    while time.time() < end:
        if kernel32.WaitForSingleObject(made.hProcess, 500) == 0:
            finished = True
            break
        if until is not None and until(text()):
            finished = True
            break
    kernel32.TerminateProcess(made.hProcess, 0)
    kernel32.WaitForSingleObject(made.hProcess, 3000)
    out.close()
    user32.CloseDesktop(desktop)
    return text(), finished
