# Network Config Backup & Compliance (Ansible)

Back up Cisco IOS / IOS-XE / NX-OS running configs with Ansible, then check
every config against a set of hardening rules and get a Markdown and JSON
report of what passes and what fails.

> **Personal lab project.** I built this in my own lab to practise network
> automation. It is not code from, or work done for, any employer, and it
> contains no real company configs. All sample configs are made up.

## What it does

1. **Backup** (`playbooks/backup.yml`) connects to each device over SSH
   (`network_cli`), saves a dated copy of the running config and keeps a
   `latest.cfg` per device.
2. **Compliance check** (`playbooks/compliance.yml`) runs on your own
   machine, reads the saved configs and checks them against
   `compliance/rules.yml`, for example:
   - SSH v2 only, no Telnet on VTY lines, VTY access-class and timeouts
   - `enable secret` instead of `enable password`, password encryption, AAA
   - no default SNMP communities, HTTP server off, no IP source routing
   - NTP, remote syslog, log timestamps and a login banner are set
   - NX-OS: Telnet feature disabled
3. **Report** to `reports/compliance_report.md` and `.json`, with
   high-severity findings listed first. Set `-e fail_on_violation=true` to
   make the run fail, which is handy in a pipeline or a cron job.

```
lab devices --SSH--> backup.yml --> backups/<host>/latest.cfg
                                            |
                 compliance/rules.yml --> compliance.yml --> reports/
```

## Try it without any devices

The repo ships with four sample configs (two routers, an access switch and
an NX-OS leaf) so you can see the report straight away:

```bash
make setup     # installs ansible-core, pytest and the Cisco collections
make demo      # checks sample_configs/ and prints the report
make test      # unit tests for the compliance engine
```

Sample output is in [docs/sample_report.md](docs/sample_report.md):

| Device | Platform | Passed | Failed | Score |
|---|---|---|---|---|
| lab-nx-01 | nxos | 4 | 1 | 80.0% |
| lab-rtr-01 | ios | 15 | 0 | 100.0% |
| lab-rtr-02 | ios | 1 | 14 | 6.7% |
| lab-sw-01 | ios | 13 | 2 | 86.7% |

## Run it against a lab

1. Build a small topology in Cisco CML, EVE-NG or GNS3 and enable SSH on the
   devices.
2. Put their management IPs in `inventory/hosts.yml`.
3. Export credentials (never commit them):
   ```bash
   export NET_USER=labadmin
   export NET_PASS='your-lab-password'
   ```
   or store them with `ansible-vault`.
4. Back up and check:
   ```bash
   make backup
   make check
   ```

## Writing your own rules

Each rule in `compliance/rules.yml` has an id, a description, a severity, a
regex `pattern` and one of four types:

| Type | Passes when |
|---|---|
| `must_contain` | a top-level line matches `pattern` |
| `must_not_contain` | no top-level line matches `pattern` |
| `section_must_contain` | every section whose header matches `section` has a child line matching `pattern` |
| `section_must_not_contain` | no child line in those sections matches `pattern` |

Add `platforms: [ios]` or `[nxos]` to limit a rule to one platform.

## How it is built

- `filter_plugins/compliance.py` holds all the logic as plain Python
  (config parsing into parent/child sections, platform detection, rule
  checks, report building). Because it is plain Python it is tested with
  `pytest` in `tests/`.
- The playbooks only move files around and call those filters, so they stay
  short and readable.
- GitHub Actions runs the unit tests, syntax-checks both playbooks and runs
  the demo on every push.

## Repo layout

```
ansible.cfg
inventory/            hosts and group variables
playbooks/            backup.yml, compliance.yml
compliance/rules.yml  the hardening rules
filter_plugins/       compliance engine (Python)
sample_configs/       made-up configs for the demo and tests
tests/                pytest unit tests
docs/sample_report.md example report
```

## License

MIT
