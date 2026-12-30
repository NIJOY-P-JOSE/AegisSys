"""Text reports for the current assessment, suitable for local export."""


def render_report(report, events):
    lines = [
        "AegisSys security assessment",
        report["origin"],
        f"Assessment ID: {report['assessment_id']}",
        "Scope: Windows Firewall profiles and Microsoft Defender",
        f"Model status: {report['model_status']}",
        "",
        "Evidence",
    ]
    for record in report["evidence"]:
        status = record["collection_status"]
        if record["error"]:
            status += f" ({record['error']['code']}: {record['error']['message']})"
        lines.append(f"{record['source']} | {status} | {record['collected_at']} | {record['id']}")
        fields = {
            "firewall": ("Name", "Enabled"),
            "defender": ("AntivirusEnabled", "RealTimeProtectionEnabled"),
        }
        for row in record["data"]:
            values = [f"{key}={row[key]}" for key in fields.get(record["source"], ()) if key in row]
            if values:
                lines.append("  " + ", ".join(values))
    lines.extend(["", f"Findings ({len(report['findings'])})"])
    if not report["findings"]:
        lines.append("No matching findings in the available evidence.")
    for finding in report["findings"]:
        lines.extend(
            [
                f"{finding['severity'].upper()} | {finding['title']}",
                finding["explanation"],
                f"Explanation source: {finding['explanation_source']}",
                f"Confidence: {finding['confidence']}",
                f"Recommended response: {finding['recommended_response']}",
                f"Evidence: {', '.join(finding['evidence_ids'])}",
                f"Reference: {finding['reference']['url']}",
                "",
            ]
        )
    lines.extend(["", "Decisions and outcomes"])
    actions = [event for event in events if event["event"] != "assessment"]
    if not actions:
        lines.append("No action events recorded.")
    for event in actions:
        lines.append(
            f"{event['time']} | {event['actor']} | {event['event']} | "
            f"{event['status']} | {event['detail']} | {event['proposal']}"
        )
    if any(event["event"] == "Windows change" for event in actions):
        lines.append(
            "Evidence above is from the original assessment. See Windows verification for the observed state after the change attempt."
        )
    else:
        lines.append(
            "No Windows change was attempted for this assessment. Practice outcomes are simulated."
        )
    return "\n".join(lines) + "\n"
