# SPDX-License-Identifier: AGPL-3.0-or-later
"""The Windows calls tests/checkObs.py needs: processes and their CPU time, windows, a job object, file versions and
firewall rules. Reads and closes only: nothing here changes a setting."""

import ctypes
import re
import struct
import sys
import winreg
from ctypes import wintypes as w

if sys.platform != "win32":
    raise SystemExit("These checks need Windows.")

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
user32 = ctypes.WinDLL("user32", use_last_error=True)
ntdll = ctypes.WinDLL("ntdll")
versionDll = ctypes.WinDLL("version")
kernel32.OpenProcess.restype = w.HANDLE
kernel32.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
kernel32.CloseHandle.argtypes = [w.HANDLE]
kernel32.CreateToolhelp32Snapshot.restype = w.HANDLE
kernel32.GetProcessTimes.argtypes = [w.HANDLE] + [ctypes.POINTER(w.FILETIME)] * 4
kernel32.CreateJobObjectW.restype = w.HANDLE
kernel32.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
kernel32.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
ntdll.NtQueryInformationProcess.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.ULONG, ctypes.POINTER(w.ULONG)]
queryLimited, wmClose, ownerWindow = 0x1000, 0x0010, 4


class ProcessEntry(ctypes.Structure):
    _fields_ = [("size", w.DWORD), ("usage", w.DWORD), ("pid", w.DWORD), ("heap", ctypes.c_size_t), ("module", w.DWORD),
                ("threads", w.DWORD), ("parent", w.DWORD), ("priority", w.LONG), ("flags", w.DWORD), ("exe", w.WCHAR * 260)]


def processes():
    """(process id, parent id, exe name) of everything that runs."""
    snapshot = kernel32.CreateToolhelp32Snapshot(2, 0)
    entry, found = ProcessEntry(size=ctypes.sizeof(ProcessEntry)), []
    more = kernel32.Process32FirstW(w.HANDLE(snapshot), ctypes.byref(entry))
    while more:
        found.append((entry.pid, entry.parent, entry.exe))
        more = kernel32.Process32NextW(w.HANDLE(snapshot), ctypes.byref(entry))
    kernel32.CloseHandle(snapshot)
    return found


def cpuSeconds(pid):
    """Kernel plus user time so far, or None when the process is gone."""
    handle = kernel32.OpenProcess(queryLimited, False, pid)
    if not handle:
        return None
    times = [w.FILETIME() for _ in range(4)]
    isRead = kernel32.GetProcessTimes(handle, *[ctypes.byref(t) for t in times])
    kernel32.CloseHandle(handle)
    return sum((t.dwHighDateTime << 32) | t.dwLowDateTime for t in times[2:]) / 1e7 if isRead else None


def commandLine(pid):
    handle = kernel32.OpenProcess(queryLimited, False, pid)
    if not handle:
        return ""
    buffer, size = ctypes.create_string_buffer(65536), w.ULONG()
    status = ntdll.NtQueryInformationProcess(handle, 60, buffer, 65536, ctypes.byref(size))
    kernel32.CloseHandle(handle)
    if status:
        return ""
    length = struct.unpack_from("<H", buffer.raw, 0)[0]
    return buffer.raw[16:16 + length].decode("utf-16-le", "replace")


def browserRole(pid):
    """What one of OBS's browser processes does: renderer, gpu-process or utility."""
    kind = re.search(r"--type=([\w-]+)", commandLine(pid))
    return kind.group(1) if kind else "browser"


def windowsOf(pid):
    """(handle, class, title, visible, has an owner) of the top windows of one process."""
    found = []

    def each(handle, _):
        owner = w.DWORD()
        user32.GetWindowThreadProcessId(handle, ctypes.byref(owner))
        if owner.value == pid:
            title, name = ctypes.create_unicode_buffer(300), ctypes.create_unicode_buffer(200)
            user32.GetWindowTextW(handle, title, 300)
            user32.GetClassNameW(handle, name, 200)
            found.append((handle, name.value, title.value, bool(user32.IsWindowVisible(handle)), bool(user32.GetWindow(handle, ownerWindow))))
        return True

    user32.EnumWindows(ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)(each), 0)
    return found


def askToClose(handle):
    """What pressing the X does."""
    user32.PostMessageW(w.HWND(handle), wmClose, 0, 0)


def killWithMe(process):
    """Put a process this script started into a job that ends with the script, so a crash leaves nothing running."""
    job = kernel32.CreateJobObjectW(None, None)
    limits = (ctypes.c_byte * 144)()
    struct.pack_into("<I", limits, 16, 0x2000)  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    isSet = kernel32.SetInformationJobObject(job, 9, limits, 144)
    if not isSet or not kernel32.AssignProcessToJobObject(job, w.HANDLE(int(process._handle))):
        process.kill()
        raise ctypes.WinError(ctypes.get_last_error())
    return job


def fileVersion(path):
    """(30, 2, 3) for OBS 30.2.3."""
    size = versionDll.GetFileVersionInfoSizeW(str(path), None)
    buffer = ctypes.create_string_buffer(size)
    info, length = ctypes.c_void_p(), w.UINT()
    if not size or not versionDll.GetFileVersionInfoW(str(path), 0, size, buffer) or not versionDll.VerQueryValueW(buffer, "\\", ctypes.byref(info), ctypes.byref(length)):
        raise SystemExit(f"no version in {path}")
    high, low = struct.unpack("<II", ctypes.string_at(info.value + 8, 8))
    return high >> 16, high & 0xFFFF, low >> 16


def firewallRules(exe):
    """How many Windows Firewall rules block this exe. Windows adds two the first time a program from a new path listens on
    the network, and they block it when its question is refused. A rule that allows it does not count: with one of those the
    OBS WebSocket server could be reached from the network."""
    key = r"SYSTEM\CurrentControlSet\Services\SharedAccess\Parameters\FirewallPolicy\FirewallRules"
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as rules:
        values = [str(winreg.EnumValue(rules, i)[1]).lower() for i in range(winreg.QueryInfoKey(rules)[1])]
    return sum(f"|app={str(exe).lower()}|" in value and "|action=block|" in value and "|active=true|" in value for value in values)
