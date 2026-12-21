"""Fixed, bounded queries. No caller-supplied text enters PowerShell."""

import json
import os
import subprocess
from pathlib import Path

from .models import CollectionError, Row

LIMIT = 50
QUERIES = {
    "os": ("Get-CimInstance Win32_OperatingSystem", "Caption,Version,BuildNumber"),
    "hardware": ("Get-CimInstance Win32_ComputerSystem", "Manufacturer,Model,TotalPhysicalMemory"),
    "disk": ("Get-CimInstance Win32_LogicalDisk", "DeviceID,DriveType,Size,FreeSpace"),
    "process": ("Get-Process", "Id,ProcessName"),
    "service": ("Get-Service", "Name,@{n='Status';e={$_.Status.ToString()}}"),
    "network": ("Get-NetAdapter", "Name,Status,LinkSpeed"),
    "firewall": (
        "Get-NetFirewallProfile -PolicyStore ActiveStore",
        "Name,@{n='Enabled';e={$_.Enabled.ToString()}}",
    ),
    "defender": ("Get-MpComputerStatus", "AntivirusEnabled,RealTimeProtectionEnabled"),
    "event_log": ("Get-WinEvent -LogName System -MaxEvents 50", "RecordId,Id,Level"),
    "file_metadata": (
        "Get-Item -LiteralPath (Join-Path ([Environment]::SystemDirectory) notepad.exe)",
        "Name,Length",
    ),
}


class CollectionFailure(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.error = CollectionError(code, message)


def collect_windows(source: str) -> list[Row]:
    command, fields = QUERIES[source]
    if os.name != "nt":
        raise CollectionFailure("unsupported", "Windows is required.")
    executable = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    script = (
        "$ErrorActionPreference='Stop';"
        "[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false);"
        "try {"
        f"$rows=@({command} | Select-Object -First {LIMIT} -Property {fields});"
        "ConvertTo-Json -Compress -InputObject $rows"
        "} catch {"
        "if ($_.CategoryInfo.Category -in 'PermissionDenied','SecurityError' -or "
        "$_.Exception.HResult -eq -2147024891) {exit 3};"
        "if ($_.Exception -is [System.Management.Automation.CommandNotFoundException]) {exit 4};"
        "exit 1}"
    )
    result = subprocess.run(
        [str(executable), "-NoProfile", "-NonInteractive", "-Command", script],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        timeout=15,
        check=False,
    )
    if result.returncode == 3:
        raise CollectionFailure("permission_denied", "Permission denied.")
    if result.returncode == 4:
        raise CollectionFailure("unavailable", "Windows command unavailable.")
    if result.returncode:
        raise CollectionFailure("query_failed", "Windows query failed.")
    rows = json.loads(result.stdout.decode("utf-8-sig"))
    if (
        not isinstance(rows, list)
        or len(rows) > LIMIT
        or not all(
            isinstance(row, dict)
            and all(isinstance(v, (str, int, float, bool, type(None))) for v in row.values())
            for row in rows
        )
    ):
        raise ValueError("Unexpected Windows response.")
    return rows
