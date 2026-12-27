"""Fixed simulation handlers. Inputs are disposable in-memory state."""

from .action_policy import REGISTRY


def enable_firewall_profile(state, parameters):
    for row in state["rows"]:
        if row.get("Name") == parameters["profile"]:
            row["Enabled"] = True


def request_defender_quick_scan(state, parameters):
    state["requests"].append({"target": "localhost", "scan_type": "quick"})


_HANDLERS = {
    "enable_firewall_profile": enable_firewall_profile,
    "request_defender_quick_scan": request_defender_quick_scan,
}


def simulate(action, parameters, rows):
    state = {"rows": [row.copy() for row in rows], "requests": []}
    _HANDLERS[REGISTRY[action].handler](state, parameters)
    if action == "firewall.enable_profile":
        selected = [row for row in state["rows"] if row.get("Name") == parameters["profile"]]
        return bool(selected) and all(row.get("Enabled") is True for row in selected)
    return action == "defender.quick_scan" and state["requests"] == [
        {"target": "localhost", "scan_type": "quick"}
    ]
