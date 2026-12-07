import os
import sys

import pytest
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "filter_plugins"))

from compliance import (  # noqa: E402
    check_compliance,
    compliance_markdown,
    detect_platform,
    parse_sections,
    pick_device_configs,
)


@pytest.fixture(scope="module")
def rules():
    with open(os.path.join(ROOT, "compliance", "rules.yml")) as f:
        return yaml.safe_load(f)["rules"]


def load(name):
    with open(os.path.join(ROOT, "sample_configs", name)) as f:
        return f.read()


def failed_ids(result):
    return {c["id"] for c in result["checks"] if not c["passed"]}


def test_compliant_router_passes_everything(rules):
    result = check_compliance(load("lab-rtr-01.cfg"), rules)
    assert result["hostname"] == "lab-rtr-01"
    assert result["platform"] == "ios"
    assert result["failed"] == 0
    assert result["score"] == 100.0


def test_bad_router_violations(rules):
    result = check_compliance(load("lab-rtr-02.cfg"), rules)
    assert {"SEC-001", "SEC-002", "SEC-003", "SEC-005", "SEC-006",
            "SEC-007", "SEC-008", "SEC-009", "SEC-010", "OPS-002"} <= failed_ids(result)
    assert "OPS-001" not in failed_ids(result)  # NTP is configured


def test_switch_missing_access_class_and_ntp(rules):
    result = check_compliance(load("lab-sw-01.cfg"), rules)
    assert failed_ids(result) == {"SEC-007", "OPS-001"}


def test_nxos_platform_rules(rules):
    result = check_compliance(load("lab-nx-01.cfg"), rules)
    assert result["platform"] == "nxos"
    ids = {c["id"] for c in result["checks"]}
    assert "SEC-001" not in ids          # IOS-only rule skipped
    assert failed_ids(result) == {"NXOS-001"}


def test_detect_platform():
    assert detect_platform("hostname r1\nline vty 0 4\n") == "ios"
    assert detect_platform("feature bgp\nhostname n1\n") == "nxos"


def test_parse_sections_children():
    sections = dict(parse_sections("line vty 0 4\n transport input ssh\n!\nhostname x\n"))
    assert sections["line vty 0 4"] == ["transport input ssh"]
    assert sections["hostname x"] == []


def test_section_rule_with_no_matching_section_passes():
    rules = [{"id": "T1", "description": "t", "type": "section_must_contain",
              "section": "^line vty", "pattern": "transport input ssh"}]
    assert check_compliance("hostname r1\n", rules)["failed"] == 0


def test_unknown_rule_type_raises():
    rules = [{"id": "T1", "description": "t", "type": "bogus", "pattern": "x"}]
    with pytest.raises(ValueError):
        check_compliance("hostname r1\n", rules)


def test_markdown_report(rules):
    results = [check_compliance(load("lab-rtr-01.cfg"), rules),
               check_compliance(load("lab-rtr-02.cfg"), rules)]
    md = compliance_markdown(results)
    assert "| lab-rtr-01 | ios |" in md
    assert "All checks passed." in md
    assert "SEC-003" in md
    # high severity findings are listed before low ones
    section = md.split("## lab-rtr-02")[1]
    assert section.index("SEC-003") < section.index("SEC-011")


def test_pick_device_configs_prefers_latest():
    paths = [
        "backups/r1/r1_2026-01-01_0100.cfg",
        "backups/r1/latest.cfg",
        "backups/r1/r1_2026-02-01_0100.cfg",
        "backups/r2/r2_2026-01-01_0100.cfg",
        "backups/r2/r2_2026-03-01_0100.cfg",
        "sample_configs/lab-sw-01.cfg",
    ]
    chosen = pick_device_configs(paths)
    assert chosen["r1"].endswith("latest.cfg")
    assert chosen["r2"].endswith("r2_2026-03-01_0100.cfg")
    assert chosen["lab-sw-01"] == "sample_configs/lab-sw-01.cfg"
