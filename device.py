"""Local Windows posture monitor, independent of Flask and Ollama."""
import argparse
import base64
import datetime as dt
import html
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser

ROOT = Path(__file__).resolve().parent
LEVELS = ("Urgent", "Review", "Unknown", "Info", "OK")
FOLDER = Path(os.getenv("LOCALAPPDATA") or Path.home()) / "SecurityLabPro" / "Reports"
LOCK = threading.Lock()
LATEST = None


def powershell(script, timeout=120):
    if sys.platform != "win32":
        raise RuntimeError("Device assessment requires Windows.")
    exe = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    result = subprocess.run([str(exe), "-NoProfile", "-NonInteractive", "-EncodedCommand",
                             base64.b64encode(script.encode("utf-16-le")).decode("ascii")],
                            capture_output=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"Windows command failed (exit {result.returncode}). Check PowerShell policy, Defender availability and permissions.")
    return result.stdout.decode("utf-8-sig")


def render(report):
    def esc(value):
        return html.escape(str(value))
    cards = []
    for item in report["checks"]:
        cards.append(f"""<article class="{esc(item['state'])}"><b>{esc(item['state'])}</b>
        <h2>{esc(item['name'])}</h2><p>{esc(item['detail'])}</p>
        <div>{esc(item['action'])}</div></article>""")
    return """<!doctype html><html lang="en"><meta charset="utf-8">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline'">
    <title>Windows device report</title><style>
    body{font:16px/1.5 system-ui;max-width:930px;margin:3% auto;padding:16px;background:#f2f6fa;color:#122740}
    article{background:white;padding:18px;margin:12px 0;border-left:5px solid #5282aa;break-inside:avoid;overflow-wrap:anywhere}
    b{float:right}h2{font-size:18px;margin:0}div{color:#395775}
    .Urgent{border-color:#cb294a}.Review{border-color:#d58510}.OK{border-color:#008369}.Unknown{border-color:#8958b3}
    @media print{body{font-size:11pt;margin:0;padding:0}}
    </style><h1>Windows device review</h1>""" + esc(report["time"]) + "<p>" + esc(report["scan"]) + "</p><h2>" + esc(report["summary"]) + "</h2><p>Unknown means this check could not be completed. This snapshot cannot prove the computer is clean. Hardware, log visibility and antivirus coverage vary.</p>" + "".join(cards) + "</html>"


def save(name, data):
    FOLDER.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf8",dir=FOLDER,delete=False) as f:
        f.write(data)
    os.replace(f.name,FOLDER / name)


def collect(scan="Configuration and event snapshot. No new antivirus scan requested."):
    global LATEST
    with LOCK:
        try:
            rows = json.loads(powershell((ROOT / "device.ps1").read_text(encoding="utf8")))
            if not isinstance(rows,list) or len(rows)!=18 or any(
                    not isinstance(r,dict) or r.get("state") not in LEVELS or
                    not all(isinstance(r.get(k),str) for k in ("name","detail","action")) for r in rows):
                raise ValueError
        except (OSError,RuntimeError,ValueError,subprocess.TimeoutExpired) as exc:
            rows = [dict(state="Unknown",name="Device assessment unavailable",
                         detail=str(exc) if isinstance(exc,RuntimeError) else "Check collection failed or timed out. No results verified.",
                         action="Check Windows PowerShell availability and local policy. Use Windows Security directly.")]
        rows.sort(key=lambda r:LEVELS.index(r["state"]))
        stamp = dt.datetime.now().astimezone()
        summary = " | ".join(f"{key}: {sum(r['state']==key for r in rows)}" for key in LEVELS)
        report = dict(time=stamp.isoformat(timespec="seconds"),checks=rows,summary=summary,scan=scan)
        try:
            page = render(report)
            save("latest.html",page)
            save(stamp.strftime("snapshot-%Y%m%d-%H%M%S.html"),page)
            for old in sorted(FOLDER.glob("snapshot-????????-??????.html"))[:-96]:
                if old.stem[9:].replace("-","").isdigit():
                    old.unlink(missing_ok=True)
        except OSError:
            report["warning"]="Report storage unavailable. Check disk space and folder access."
        LATEST = report
        return report


def monitor():
    while True:
        data = collect()
        print(data["time"],data["summary"],data.get("warning",""),flush=True)
        time.sleep(900)


def install(app):
    from flask import jsonify, Response

    @app.post("/device")
    def snapshot():
        return jsonify(LATEST or {"pending":True})

    @app.post("/device/report")
    def download():
        if not LATEST:
            return jsonify(error="No completed snapshot"),409
        return Response(render(LATEST),mimetype="text/html",
                        headers={"Content-Disposition":"attachment; filename=Windows-review.html"})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode",choices=["quick","full","check","watch"],nargs="?",default="check")
    mode = parser.parse_args().mode
    if mode=="watch":
        monitor()
        return
    message="Device assessment only. No new antivirus scan requested."
    failed=False
    if mode in ("quick","full"):
        kind = "FullScan" if mode=="full" else "QuickScan"
        print("Requesting Microsoft Defender",kind,"under existing policy. Keep this window open.",flush=True)
        script = """$ErrorActionPreference='Stop'
$before=Get-MpComputerStatus
if (!$before.AntivirusEnabled) {exit 3}
$previous=$before.KINDEndTime
Start-MpScan -ScanType KIND
$after=Get-MpComputerStatus
if ($after.KINDEndTime -and $after.KINDEndTime -gt $previous) { 'Confirmed' } else { 'Unverified' }
""".replace("KIND",kind)
        try:
            verified=powershell(script,timeout=None).strip()=="Confirmed"
            failed=not verified
            message=kind+(" end time advanced. Check Protection history for actions." if verified else " completion unverified. Check Windows Security.")
        except (RuntimeError,OSError,ValueError):
            failed=True
            message=kind+" request failed. Check Defender, permissions and existing scans in Windows Security."
    data=collect(message)
    print(message,data["summary"],flush=True)
    if data.get("warning"):
        sys.exit(data["warning"])
    print(FOLDER / "latest.html")
    webbrowser.open((FOLDER / "latest.html").as_uri())
    if failed or len(data["checks"])!=18:
        sys.exit(1)


if __name__=="__main__":
    main()
