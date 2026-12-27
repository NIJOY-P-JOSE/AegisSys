"""Bundled reference notes, retrieved by the component of a finding."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Reference:
    title: str
    url: str
    note: str


REFERENCES = {
    "firewall": Reference(
        "Windows Firewall",
        "https://learn.microsoft.com/en-us/windows/security/operating-system-security/network-security/windows-firewall/",
        "Windows Firewall filters traffic according to the network profile. "
        "A disabled profile may reduce protection when that profile is active.",
    ),
    "defender": Reference(
        "Configure behavioral, heuristic, and real-time protection",
        "https://learn.microsoft.com/en-us/defender-endpoint/configure-protection-features-microsoft-defender-antivirus",
        "Defender uses real-time monitoring to check files and processes. "
        "Other security software may provide protection independently.",
    ),
}
