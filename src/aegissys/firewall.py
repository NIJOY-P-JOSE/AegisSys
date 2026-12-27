"""One fixed host operation, invoked only after approval and live revalidation."""

import ctypes
import os
import subprocess
from pathlib import Path

from .action_policy import PROFILES


def enable_firewall(profile: str):
    if os.name != "nt" or profile not in PROFILES:
        raise ValueError("A supported Windows firewall profile is required.")
    if not ctypes.windll.shell32.IsUserAnAdmin():
        raise PermissionError("Windows requires administrator permission to change this setting.")
    directory = ctypes.create_unicode_buffer(32768)
    size = ctypes.windll.kernel32.GetSystemDirectoryW(directory, len(directory))
    if not 0 < size < len(directory):
        raise OSError("Windows system directory unavailable.")
    subprocess.run(
        [
            str(Path(directory.value) / "netsh.exe"),
            "advfirewall",
            "set",
            profile.lower() + "profile",
            "state",
            "on",
        ],
        cwd=directory.value,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True,
        timeout=15,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
