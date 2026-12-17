# Security Lab Pro | Windows device monitoring pilot

## Check this PC

Start the dashboard with `.\\Start-Lab.cmd` from the repository folder. Windows device health runs immediately and repeats 15 minutes after each check while the server runs. No startup task or system service is installed. Stop with Ctrl+C. Authentication demo data is opt-in.

| PowerShell command from the source checkout | Result |
|---|---|
| `python device.py check` | One read-only snapshot, opens an HTML report |
| `python device.py watch` | Continuous snapshots in the terminal until Ctrl+C |
| `.\\Scan-Quick.cmd` | Request a Microsoft Defender quick scan and open the resulting device review |
| `.\\Scan-Full.cmd` | Request a Microsoft Defender full scan and open the resulting device review |

Run only one antivirus scan at a time. Existing Defender settings and exclusions apply. Defender may quarantine files under its existing policy. Check Windows Security → Protection history for actual remediation. An advanced scan end time is supporting evidence only. If blocked by policy, use Windows Security or consult the administrator. Do not elevate the dashboard.

The 18 checks cover Defender status, signatures and events, antivirus registration, firewall profiles, system disk encryption, Secure Boot, Remote Desktop, hotfix history, sign-in failures, cleared logs, TCP activity and startup entries. Event checks use the last 24 hours and cap results at 1,001 per query. Network and startup entries are snapshots, not malware classifications. Active alerts need immediate investigation. Review findings describe potential changes. Unknown checks are unresolved. No automatic configuration changes are applied.

Reports are local plaintext HTML under `%LOCALAPPDATA%\\SecurityLabPro\\Reports`. Open latest.html or use Download device report. Print to PDF if needed. Keep reports private because they can include software names and security settings. Up to 96 timestamped reports are retained, shared across manual and recurring checks. Save an important scan report separately before the next refresh. This console cannot prove a device is clean or detect every threat. Validate on Windows before business use.

Run `python -m unittest test_device test_cases test_dashboard test_soc_report` in the dashboard environment. The Windows collector requires live validation.

[Windows launch and pilot checklist](PILOT.md) · [Local case management](casebook.py) · [Windows build script](Build-Windows.cmd)

Review logon counts, inspect triage scores, ask a local model a question, save a case and export its PDF. Designed for a single trusted operator. The Windows installer build is unverified.

> A defensive security monitoring lab for learning SOC workflows, network visibility and incident response.

![Status](https://img.shields.io/badge/Status-Lab%20Prototype-0E7490) ![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white) ![License](https://img.shields.io/badge/License-MIT-22C55E)

## Authentication dashboard · Windows quick start

Use Python 3.11 or 3.12. From the repository root in PowerShell, run

```powershell
.\Start-Lab.cmd
```

The launcher creates an isolated .lab-env folder and installs Flask and scikit-learn on first use. It opens an Edge app window or your default browser. If needed, visit http://127.0.0.1:8765. Keep the terminal open and press Ctrl+C there to stop. This is a local web application with a Windows launcher.

| Control | What it does |
|---|---|
| Demo | Loads synthetic counts and highlights unusual windows |
| CSV import | Reads two local aggregate CSVs in memory using the format below, up to 1.5 MB combined |
| Windows logs | Reads six hours of Windows Security events 4624 and 4625 with existing user permissions |
| Start live | Refreshes Windows counts every 60 seconds until stopped or the page closes |
| Watchlist | Checks exact IPs from your own list, one per line, against observed Windows addresses |
| Inspect | Shows suggested manual checks for the selected window |
| Ask local Ollama | Sends your question and four aggregate counts to the local model on demand |
| Export CSV | Downloads all current rows regardless of the filter |
| Print / PDF | Prints the filtered table and summary. Choose Save as PDF in the print dialog |

Windows mode groups all logon types into five-minute windows. The first five hours train the model and the last hour supplies 12 review windows. Missing IPs count as logons only. Missing audit data can resemble inactivity. Constant history pauses model scoring. Reads stop above 50,000 events. The watchlist is user-managed and does not fetch external feeds. Priorities are lab heuristics. Review the evidence before taking action.

For optional AI explanations, install Ollama locally, run `ollama pull llama3.2:1b` and keep the local service running. Model output is advisory. No cloud key is required. The dashboard runs without Ollama.

### Other platforms and testing

In an isolated Python environment, run

```sh
python -m pip install "Flask>=3.1,<4" scikit-learn==1.8.0 "reportlab>=4.4,<5"
python -m unittest test_soc_report test_dashboard test_cases
python dashboard.py
```

Open http://127.0.0.1:8765. Demo and CSV modes work without Windows. Keep the console on loopback and operational data outside Git. The broader lab requirements are separate from this dashboard.

## Local AI report for SSH activity

[Sample report](sample-report.md) · [Python code](soc_report.py) · [Tests](test_soc_report.py)

The lab's Isolation Forest model compares login counts with historical activity. The demo uses 240 synthetic baseline windows and four new windows. All processing stays local.

### Run the demo

From the repository root in a Python 3.12 virtual environment, run

```sh
python -m pip install scikit-learn==1.8.0
python soc_report.py
python -m unittest test_soc_report
```

### Review aggregate counts

Prepare two CSV files with this header and one row per equal time interval. Use at least 30 varied historical rows in baseline.csv and one or more separate recent rows in current.csv. Each file accepts up to 10,000 rows.

```csv
failed_logins,successful_logins,distinct_sources
2,10,3
1,12,4
80,0,35
```

```sh
python soc_report.py --baseline baseline.csv --current current.csv --output review.md
```

Choose a new output filename each time. Window numbers follow the current CSV row order. Keep operational data out of Git. The model sets its threshold using 10% contamination on the baseline. Investigate unusual rows manually before drawing conclusions.

**First contribution** · Add a synthetic test for a missing CSV header. Follow [the contribution guide](CONTRIBUTING.md) and include test results.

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
