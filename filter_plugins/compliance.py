"""Ansible filter plugins for checking network configs against rules.

The logic is plain Python, so it can be tested with pytest and reused
outside Ansible. Filters provided:

    check_compliance     config text + rules -> result dict for one device
    compliance_markdown  list of results -> Markdown report
    pick_device_configs  list of file paths -> {hostname: path}
"""

import os
import re

SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def detect_platform(config_text):
    """Guess the platform from the config. NX-OS configs use 'feature' lines."""
    for line in config_text.splitlines():
        if line.startswith("feature ") or line.startswith("!Command: show running-config"):
            return "nxos"
    return "ios"


def parse_sections(config_text):
    """Split a config into top-level lines and their indented child lines.

    Returns a list of (parent_line, [child_lines]). Child lines are stripped
    of their indentation so rules can match them with '^'.
    """
    sections = []
    for raw in config_text.splitlines():
        line = raw.rstrip()
        if not line or line.strip() == "!":
            continue
        if line[0] in (" ", "\t"):
            if sections:
                sections[-1][1].append(line.strip())
        else:
            sections.append((line, []))
    return sections


def _check_rule(rule, top_lines, sections):
    """Return (passed, evidence) for one rule."""
    rtype = rule["type"]
    pattern = re.compile(rule["pattern"])

    if rtype == "must_contain":
        hits = [l for l in top_lines if pattern.search(l)]
        return bool(hits), hits[:1] or ["no matching line found"]

    if rtype == "must_not_contain":
        hits = [l for l in top_lines if pattern.search(l)]
        return not hits, hits or ["not present"]

    if rtype not in ("section_must_contain", "section_must_not_contain"):
        raise ValueError("Unknown rule type: %s" % rtype)

    section_re = re.compile(rule["section"])
    matched = [(p, c) for p, c in sections if section_re.search(p)]
    if not matched:
        return True, ["no '%s' sections in config" % rule["section"]]

    if rtype == "section_must_contain":
        missing = [p for p, children in matched
                   if not any(pattern.search(c) for c in children)]
        return not missing, ["missing under: " + p for p in missing] or ["ok"]

    bad = []  # section_must_not_contain
    for p, children in matched:
        bad.extend("%s -> %s" % (p, c) for c in children if pattern.search(c))
    return not bad, bad or ["ok"]


def check_compliance(config_text, rules, hostname=None):
    """Check one config against a list of rules and return a result dict."""
    platform = detect_platform(config_text)
    sections = parse_sections(config_text)
    top_lines = [p for p, _ in sections]

    if hostname is None:
        found = [l.split(None, 1)[1] for l in top_lines
                 if l.startswith("hostname ") and len(l.split()) > 1]
        hostname = found[0] if found else "unknown"

    checks = []
    for rule in rules:
        platforms = rule.get("platforms")
        if platforms and platform not in platforms:
            continue
        passed, evidence = _check_rule(rule, top_lines, sections)
        checks.append({
            "id": rule["id"],
            "description": rule["description"],
            "severity": rule.get("severity", "medium"),
            "passed": passed,
            "evidence": evidence,
        })

    total = len(checks)
    passed = sum(1 for c in checks if c["passed"])
    return {
        "hostname": hostname,
        "platform": platform,
        "total": total,
        "passed": passed,
        "failed": total - passed,
        "score": round(100.0 * passed / total, 1) if total else 100.0,
        "checks": checks,
    }


def compliance_markdown(results):
    """Turn a list of results into a readable Markdown report."""
    out = ["# Configuration compliance report", "",
           "| Device | Platform | Passed | Failed | Score |",
           "|---|---|---|---|---|"]
    for r in results:
        out.append("| %s | %s | %d | %d | %s%% |" % (
            r["hostname"], r["platform"], r["passed"], r["failed"], r["score"]))

    for r in results:
        fails = sorted((c for c in r["checks"] if not c["passed"]),
                       key=lambda c: SEVERITY_ORDER.get(c["severity"], 9))
        out += ["", "## %s" % r["hostname"], ""]
        if not fails:
            out.append("All checks passed.")
            continue
        out += ["| Rule | Severity | Finding | Evidence |", "|---|---|---|---|"]
        for c in fails:
            evidence = "; ".join(c["evidence"]).replace("|", "\\|")
            out.append("| %s | %s | %s | `%s` |" % (
                c["id"], c["severity"], c["description"], evidence))
    return "\n".join(out) + "\n"


def pick_device_configs(paths):
    """Map each device to one config file.

    Backups are stored as backups/<host>/latest.cfg (plus dated copies).
    Sample files are stored flat as sample_configs/<host>.cfg.
    'latest.cfg' wins; otherwise the newest dated file (by name) is used.
    """
    chosen = {}
    for path in sorted(paths):
        name = os.path.basename(path)
        if name == "latest.cfg":
            host = os.path.basename(os.path.dirname(path))
            chosen[host] = path
            continue
        parent = os.path.basename(os.path.dirname(path))
        stem = os.path.splitext(name)[0]
        host = parent if stem.startswith(parent + "_") else stem
        current = chosen.get(host)
        if current is None or os.path.basename(current) != "latest.cfg":
            chosen[host] = path  # sorted order, so later = newer
    return chosen


class FilterModule(object):
    def filters(self):
        return {
            "check_compliance": check_compliance,
            "compliance_markdown": compliance_markdown,
            "pick_device_configs": pick_device_configs,
        }
