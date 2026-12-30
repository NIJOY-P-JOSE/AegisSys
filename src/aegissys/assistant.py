"""Session-local English assistant. Model choices select fixed tools, never commands."""

import re
from dataclasses import dataclass

from .action_policy import PROFILES
from .ollama import ModelUnavailable, Ollama

TOOLS = {
    "defender": "Read antivirus and real-time protection status",
    "firewall": "Read network firewall settings",
    "disk": "Check drive space and capacity",
    "hardware": "Read RAM, computer maker and model",
    "os": "Read Windows version and build",
    "network": "List network adapters and connection status",
    "process": "List a sample of running apps",
    "service": "List a sample of background Windows services",
    "checkup": "Run the two live security checks together",
    "sample": "Start a clearly labeled example checkup",
    "report": "Read the current assessment report",
    "history": "Summarize recent checks and user decisions",
    "preview": "Prepare a simulation for a finding, subject to human review",
    "explain": "Explain a protection term or a previous result more simply",
    "clarify": "Ask what the user wants to check",
}

MEANING = {
    "defender": "Antivirus looks for harmful software. Real-time protection checks files while you use them.",
    "firewall": "A firewall controls which network connections reach your PC. Public is the Windows setting for networks like cafe Wi-Fi.",
    "disk": "Free space is room for more files. Total space is the size of the drive.",
    "hardware": "RAM is short-term memory your apps use while running. It is separate from space for saved files.",
    "os": "The version and build identify the copy of Windows installed on this PC.",
    "network": "An adapter connects the PC to a network. Up means the connection is active; it does not prove the internet is working.",
    "process": "A process is a running program or part of one. An unfamiliar name alone does not establish that it is harmful.",
    "service": "A service works in the background. Some services only start when Windows needs them.",
}
KEYWORDS = {
    "preview": r"\b(fix|preview|simulate|repair)\b",
    "report": r"\b(report|summary)\b",
    "history": r"\b(history|activity|approved)\b",
    "sample": r"\b(example|demo|sample)\b",
    "disk": r"\b(space|drive|storage|disk)\b",
    "hardware": r"\b(ram|memory|model|laptop brand)\b",
    "os": r"\b(version|build)\b",
    "process": r"\b(apps?|processes|programs)\b",
    "service": r"\bservices?\b",
    "firewall": r"\b(firewall|fire wall)\b",
    "defender": r"\b(virus|antivirus|defender)\b",
    "network": r"\b(wifi|wi-fi|adapter|network)\b",
    "checkup": r"\b(checkup|safe|security check|check my pc)\b",
}


def fallback(question):
    for tool, pattern in KEYWORDS.items():
        if re.search(pattern, question, re.IGNORECASE):
            return tool
    return "clarify"


def gib(value):
    return f"{value / 2**30:.1f} GiB" if isinstance(value, (float, int)) else "unknown"


def switch(value):
    if value is True or value == "True":
        return "on"
    if value is False or value == "False":
        return "off"
    return "unknown"


def describe(tool, rows, question):
    if not rows:
        return "Windows returned no entries for this check."
    row = rows[0]
    if tool == "defender":
        return (
            f"Microsoft Defender antivirus is {switch(row.get('AntivirusEnabled'))}. "
            f"Real-time protection is {switch(row.get('RealTimeProtectionEnabled'))}."
        )
    if tool == "firewall":
        return "\n".join(
            f"{r.get('Name', 'Unknown')} network: firewall {switch(r.get('Enabled'))}."
            for r in rows
        )
    if tool == "disk":
        return (
            "\n".join(
                f"{r['DeviceID']} has {gib(r.get('FreeSpace'))} free out of {gib(r.get('Size'))}."
                for r in rows
            )
            or "Windows did not return that drive."
        )
    if tool == "hardware":
        return f"This PC is a {row.get('Manufacturer')} {row.get('Model')} with {gib(row.get('TotalPhysicalMemory'))} of RAM."
    if tool == "os":
        return f"You're using {row.get('Caption')}, version {row.get('Version')} (build {row.get('BuildNumber')})."
    if tool == "network":
        return "\n".join(
            f"{r.get('Name')}: {r.get('Status')} ({r.get('LinkSpeed')})." for r in rows
        )
    entries = [
        r.get("ProcessName", "Unknown")
        if tool == "process"
        else f"{r.get('Name')} ({r.get('Status')})"
        for r in rows[:12]
    ]
    return "Here is a sample from Windows:\n" + ", ".join(entries) + "."


@dataclass
class Reply:
    text: str
    source: str
    report: dict | None = None
    review: dict | None = None
    drives: tuple = ()


class Assistant:
    def __init__(self, service):
        self.service = service
        self.topic = ""
        self.observation = ""
        self.origin = ""

    def ask(self, question, *, use_model=True, pending=False):
        question = question.strip()
        if not 0 < len(question) <= 600:
            raise ValueError("Please ask one short question (up to 600 characters).")
        model = Ollama("qwen2.5:3b") if use_model else None
        if re.search(r"\bfire\s?wall\b", question, re.IGNORECASE) and re.search(
            r"\b(enable|turn on|switch on|turn .* on)\b", question, re.IGNORECASE
        ):
            if pending:
                return Reply("Finish your open review first.", "Action review")
            if re.search(r"\b(no|not|don't|never|off|disable)\b", question, re.IGNORECASE):
                return Reply("No change requested.", "Action review")
            profiles = [p for p in PROFILES if re.search(rf"\b{p}\b", question, re.IGNORECASE)]
            if len(profiles) != 1:
                return Reply(
                    "Which one? For example, ask “turn on the Public firewall”.", "Action review"
                )
            profile = profiles[0]
            findings = [
                f
                for f in self.service.current_findings()
                if f["component"] == "firewall"
                and f["title"] == f"Windows Firewall is disabled for the {profile} profile."
            ]
            if len(findings) != 1:
                return Reply(
                    f"I need a live check showing the {profile} firewall is off. Choose Check my PC first.",
                    "Action review",
                )
            try:
                review = self.service.propose(findings[0]["id"], live=True)
            except ValueError:
                return Reply(
                    "A live finding is required. Choose Check my PC, then select the disabled firewall setting.",
                    "Action review",
                )
            return Reply(
                "Please review the real change. Only the approval button can apply it.",
                "Windows change",
                review=review,
            )
        tool = fallback(question)
        if self.topic == "disk" and re.fullmatch(
            r"(?:what about |and )?[a-z]:?[?!. ]*", question, re.IGNORECASE
        ):
            letter = re.search(r"([a-z]):?[?!. ]*$", question, re.IGNORECASE)[1]
            question = f"{letter.upper()}: drive"
            tool = "disk"
        is_definition = re.search(
            r"\b(explain|meaning of|what is a|what does .* mean)\b", question, re.IGNORECASE
        )
        follow_up = re.fullmatch(
            r"(explain( it| that)?( simply)?|why|what (does )?(it|that) mean)[?!. ]*",
            question,
            re.IGNORECASE,
        )
        if follow_up or (is_definition and tool in MEANING):
            tool = "explain"
        elif model and tool == "clarify":
            try:
                tool = model.choose_tool(question, self.topic, TOOLS)
            except ModelUnavailable:
                model = None
        if tool == "explain":
            mentioned = fallback(question)
            topic = mentioned if mentioned in MEANING else self.topic
            if topic in MEANING:
                answer = MEANING[topic]
                source = "Built-in guide"
                # Only normalized protection observations are sent for generation.
                if (
                    model
                    and topic in ("firewall", "defender")
                    and topic == self.topic
                    and self.observation
                ):
                    try:
                        answer = model.explain(self.observation, answer)
                        source = f"{self.origin} · Local Ollama · qwen2.5:3b"
                    except ModelUnavailable:
                        pass
                return Reply(answer, source)
        if tool in MEANING:
            (record,) = self.service.read_evidence(tool)
            self.topic, self.observation = tool, ""
            self.origin = "Live Windows check"
            if record.error:
                return Reply(
                    f"I couldn't check that. {record.error.message}", "Windows collection error"
                )
            rows = record.data
            drives = ()
            if tool == "disk":
                drive = re.search(r"\b([a-z])(?::|\s+drive\b)", question, re.IGNORECASE)
                if drive:
                    rows = [r for r in rows if r.get("DeviceID") == drive[1].upper() + ":"]
                    if not rows:
                        return Reply(
                            "Windows did not return that drive.", "Live Windows check · disk"
                        )
                drives = tuple(
                    (r["DeviceID"], r["Size"], r["FreeSpace"])
                    for r in rows
                    if isinstance(r.get("Size"), int)
                    and isinstance(r.get("FreeSpace"), int)
                    and r["Size"] > 0
                    and 0 <= r["FreeSpace"] <= r["Size"]
                )
            answer = describe(tool, rows, question)
            if tool in ("firewall", "defender"):
                self.observation = answer
            return Reply(answer, f"Live Windows check · {tool}", drives=drives)
        if tool in ("checkup", "sample"):
            if pending:
                return Reply(
                    "Finish or skip your open preview in My results before starting another check.",
                    "Checkup",
                )
            report = self.service.assessment(
                sample=tool == "sample", model=model.model if model else None
            )
            findings = report["findings"]
            errors = [r["source"] for r in report["evidence"] if r["error"]]
            answer = (
                "\n".join(f["title"] for f in findings)
                or "No matching issues in the settings I could read."
            )
            if errors:
                answer += "\nCould not check: " + ", ".join(errors)
            if findings:
                self.origin = report["origin"]
                self.topic = findings[0]["component"]
                self.observation = findings[0]["title"]
                answer += "\n" + findings[0]["explanation"]
            else:
                self.topic, self.observation = "", ""
            return Reply(answer, report["origin"], report=report)
        if tool == "report":
            return Reply(
                self.service.current_report() or "Run a check or try an example first.",
                "Current report",
            )
        if tool == "history":
            events = self.service.events()[:5]
            return Reply(
                "\n".join(f"{e['event']}: {e['status']} — {e['detail']}" for e in events)
                or "No recorded checks yet.",
                "Local activity",
            )
        if tool == "preview":
            if pending:
                return Reply(
                    "An open preview is waiting in My results. Review it there.", "Action review"
                )
            findings = self.service.current_findings()
            mentioned = next((t for t in ("firewall", "defender") if t in question.lower()), None)
            if mentioned:
                findings = [f for f in findings if f["component"] == mentioned]
            if len(findings) != 1:
                return Reply(
                    "Choose a specific finding in My results to preview a change."
                    if findings
                    else "I need a matching finding first. Ask me to check your PC or run an example.",
                    "Action review",
                )
            try:
                review = self.service.propose(findings[0]["id"])
            except ValueError:
                return Reply(
                    "There is no supported practice change for this finding.", "Action review"
                )
            return Reply(
                "I prepared a simulation. Review the proposed change and decide whether to try it.",
                "Action review",
                review=review,
            )
        return Reply(
            "What would you like me to check? Try “virus protection on?”, “space left on C drive?” or “what apps running?”.",
            "Assistant",
        )
