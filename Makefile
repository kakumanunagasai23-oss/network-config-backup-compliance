.PHONY: setup test backup check demo

setup:
	pip install ansible-core pytest pyyaml
	ansible-galaxy collection install -r requirements.yml

test:
	pytest -q

backup:
	ansible-playbook playbooks/backup.yml

check:
	ansible-playbook playbooks/compliance.yml

demo:
	ansible-playbook playbooks/compliance.yml -e config_dir=$(CURDIR)/sample_configs
	@cat reports/compliance_report.md
