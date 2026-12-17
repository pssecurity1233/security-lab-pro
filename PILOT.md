# Security Lab Pro 4.0 RC1 | Pilot guide

Use on one authorized workstation with one trusted operator. The dashboard reviews authentication activity while open. It has no fleet collection, background service, shared sign-in, automatic containment or guaranteed alert delivery. Windows log collection and packaging require validation on the intended machine.

## Launch on Windows

Use Python 3.11 or 3.12 and Git. Stop any previous instance with Ctrl+C. From an existing checkout in PowerShell:

```powershell
Set-Location "$env:USERPROFILE\security-lab-pro"
git pull --ff-only origin main
.\Start-Lab.cmd
```

For a new machine, first clone the repository from the user's home folder. The launcher installs dependencies in .lab-env and opens http://127.0.0.1:8765. Leave the terminal open. The optional local Ollama model is llama3.2:1b. The question and four aggregate counts go to the local Ollama endpoint on request. Do not include confidential information. Verify all generated advice independently.

## Acceptance checks

1. Demo should show window 3 with 80 failed logons and 60 points. Click its bar and select Save as case. Mark Investigating, add a short English note, and save. Close the case as Resolved with a reason. Restart and verify both notes and the PDF. Demo records are labelled and remain saved.
2. Confirm Windows logs can be read with existing authorized permissions. Compare counts against Security events 4624 and 4625 for the same period in Event Viewer. Missing records can reflect audit gaps. Never treat an empty result as proof of safety.
3. Select Start live. Check that the time advances twice. The last 12 rolling five-minute windows represent the most recent hour, oldest first. Collection time is approximate, not the timestamp of an individual login. Overlapping snapshots must not be added together. Stop live before investigating a window so refresh cannot change the selection.
4. Try CSV input with synthetic counts. Check the error for malformed input. Test offline without Ollama, then check a response with Ollama enabled. Confirm no sensitive information appears in exports.
5. In a second PowerShell window in the project folder, run the tests.

```powershell
.\.lab-env\Scripts\python.exe -m unittest test_soc_report test_dashboard test_cases
```

## Handling a finding

Triage points add 30 for an outlier, 30 for at least 20 failures and 60 for a watchlist match, capped at 100. These rules are uncalibrated. A model may be unscored when history is constant. Investigate a high priority row by checking maintenance, service accounts and subsequent successful logons. Escalate credible incidents to the business owner or IT lead. Record evidence references, decisions and follow-up. Avoid putting passwords or personal records into notes. ATT&CK links provide investigation context only.

## Storage and recovery

Cases are saved only when requested. The SQLite file at %LOCALAPPDATA%\SecurityLabPro\cases.sqlite3 contains plaintext counts, source mode, capture times, status and notes. There is no application password or tamper-proof audit log. Other local users or processes with dashboard access may see or modify cases. Use a dedicated trusted machine, protected storage and approved backups. Never expose port 8765 through a network proxy. Stop the server before backing up or restoring the database. Keep a separate copy before replacing it. Set a business retention policy for the database and exported files. Uninstalling leaves case data in place.

## Windows packaging and release gate

On a clean Windows test machine with Python 3.11 or 3.12 and Inno Setup 6, run .\Build-Windows.cmd. This installs build dependencies, runs tests, creates a portable folder and packages dist\SecurityLabPro-4-Setup.exe. The build script replaces previous generated output. Test installation, launch, upgrade and uninstall in a clean VM. Confirm the app reads Windows events and the PDF works on a machine without Python. Ollama is separate.

Before distribution, review dependencies and licenses, sign and verify the installer, publish a SHA-256 checksum, verify backups and complete privacy and security review. Pilot on a single approved machine with a named reviewer. Record missed events, false alerts and performance. Stop the pilot for unexplained data loss, unintended access or unreliable collection. Keep the prior checkout and a closed-database backup available for rollback. Do not deploy to shared workstations or customers until access control and data protection have been reviewed.
