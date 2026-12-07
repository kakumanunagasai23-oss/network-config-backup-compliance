# Configuration compliance report

| Device | Platform | Passed | Failed | Score |
|---|---|---|---|---|
| lab-nx-01 | nxos | 4 | 1 | 80.0% |
| lab-rtr-01 | ios | 15 | 0 | 100.0% |
| lab-rtr-02 | ios | 1 | 14 | 6.7% |
| lab-sw-01 | ios | 13 | 2 | 86.7% |

## lab-nx-01

| Rule | Severity | Finding | Evidence |
|---|---|---|---|
| NXOS-001 | high | Telnet feature is not enabled on NX-OS | `feature telnet` |

## lab-rtr-01

All checks passed.

## lab-rtr-02

| Rule | Severity | Finding | Evidence |
|---|---|---|---|
| SEC-001 | high | Passwords are encrypted in the config | `no matching line found` |
| SEC-002 | high | Enable secret is used, not enable password | `no matching line found` |
| SEC-003 | high | No plain-text enable password | `enable password cisco123` |
| SEC-005 | high | SSH version 2 only | `no matching line found` |
| SEC-006 | high | VTY lines allow SSH only (no Telnet) | `missing under: line vty 0 4` |
| SEC-010 | high | No default SNMP communities (public / private) | `snmp-server community public RO` |
| SEC-004 | medium | AAA is enabled | `no matching line found` |
| SEC-007 | medium | VTY lines are protected by an access-class ACL | `missing under: line vty 0 4` |
| SEC-008 | medium | VTY sessions time out (no exec-timeout 0 0) | `line con 0 -> exec-timeout 0 0` |
| SEC-009 | medium | HTTP server is disabled | `ip http server` |
| OPS-002 | medium | Remote syslog server is set | `no matching line found` |
| SEC-011 | low | IP source routing is disabled | `no matching line found` |
| SEC-012 | low | A login banner is set | `no matching line found` |
| OPS-003 | low | Log messages carry timestamps | `no matching line found` |

## lab-sw-01

| Rule | Severity | Finding | Evidence |
|---|---|---|---|
| SEC-007 | medium | VTY lines are protected by an access-class ACL | `missing under: line vty 0 15` |
| OPS-001 | medium | NTP server is set | `no matching line found` |
