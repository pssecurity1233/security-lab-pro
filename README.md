# Security Lab Pro

> A defensive security monitoring lab for learning SOC workflows, network visibility and incident response.

![Status](https://img.shields.io/badge/Status-Lab%20Prototype-0E7490) ![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white) ![License](https://img.shields.io/badge/License-MIT-22C55E)

## Overview

Security Lab Pro explores how security monitoring components can work together in an isolated lab. The repository includes modular Python code, shell scripts, configuration files, documentation, tests and deployment resources.

## Learning objectives

| Area | Focus |
|---|---|
| Network monitoring | Suricata and Zeek |
| SIEM | Elastic Stack and log analysis |
| Integrity monitoring | AIDE concepts and change detection |
| Threat intelligence | Indicators, enrichment and correlation |
| Detection engineering | Anomaly analysis and detection workflows |
| Incident response | Investigation and containment playbooks |

## Project structure

| Directory | Contents |
|---|---|
| [modules/](modules/) | Core, API, ML and threat-intelligence modules |
| [scripts/](scripts/) | Installation, analysis, automation and operations scripts |
| [configs/](configs/) | Component configuration |
| [docker/](docker/) | Container deployment resources |
| [ansible/](ansible/) | Configuration automation |
| [tests/](tests/) | Test sources |
| [docs/](docs/) | Installation, API, playbook and tutorial documentation |

## Run the status API locally

From the repository root, in a Python virtual environment, run

```sh
python -m pip install Flask
python -m flask --app modules/api/rest_api.py run --host 127.0.0.1 --port 8888
```

Open http://127.0.0.1:8888/api/v1/status to check for `{"status":"ok"}`. This starts the status endpoint only. Monitoring services need separate configuration.

## Development

```bash
git clone https://github.com/pssecurity1233/security-lab-pro.git
cd security-lab-pro
```

Review the configuration and installation scripts before executing them. Work in a dedicated disposable lab or virtual machine, particularly when testing network monitoring or automated response. Never run blocking or remediation scripts on a production system without explicit authorization and change control.

## Documentation and contributions

- [Changelog](CHANGELOG.md)
- [Contribution guidelines](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [License](LICENSE)

## Project status

Research and learning prototype, not a verified production security platform. Individual integrations, detection quality, performance, and deployment procedures require independent testing. No enterprise readiness or compliance certification is implied.

## Maintainer

[Prathamesh Shelar](https://github.com/pssecurity1233) | Blue Team, SOC and security engineering
