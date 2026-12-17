"""Local-only authentication review console."""
import casebook
import device
import threading
import base64
import csv
import io
import ipaddress
import json
import os
import secrets
import subprocess
import sys
import webbrowser
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler
from urllib.error import URLError

from flask import Flask, abort, jsonify, request
from werkzeug.serving import make_server
from soc_report import demo, SSHAnomalyDetector, parse_counts

ROOT = Path(__file__).resolve().parent
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1500000
TOKEN = secrets.token_urlsafe(32)
HOST = "127.0.0.1:8765"
prepare = casebook.install(app, TOKEN)
device.install(app)


@app.before_request
def local():
    if request.host != HOST:
        abort(403)
    if request.method == "POST" and request.headers.get("X-Lab") != TOKEN:
        abort(403)


@app.after_request
def protect(response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; style-src 'unsafe-inline'; script-src 'nonce-" +
        TOKEN + "'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
    return response


@app.get("/")
def home():
    return (ROOT / "console.html").read_text(encoding="utf8").replace("LABTOKEN", TOKEN)


class LogError(Exception):
    """Safe user-facing errors. Never expose event data or PowerShell stderr."""


def windows(watch):
    if sys.platform != "win32":
        raise LogError("Windows Security logs require Windows.")
    exe = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    script = (ROOT / "events.ps1").read_text(encoding="utf8")
    # Preserve embedded quotes when crossing the Windows command line.
    encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    try:
        result = subprocess.run([str(exe), "-NoProfile", "-NonInteractive",
                                 "-EncodedCommand", encoded],
                                capture_output=True, timeout=45)
    except subprocess.TimeoutExpired:
        raise LogError("Security log read exceeded 45 seconds. Try CSV mode.")
    except OSError:
        raise LogError("Windows PowerShell could not start. Check installation and local policy.")
    errors = {
        2: "Over 50,000 events in six hours. Use aggregated CSV files.",
        10: "Access denied to Security log. Use an account authorized to read it or CSV mode.",
        11: "No 4624 or 4625 logons in six hours. Check audit settings and log retention.",
        12: "Security log unavailable or hidden. Check access in Event Viewer.",
        13: "The Windows Security log is disabled.",
        14: "PowerShell could not read or parse Security events. Check Event Viewer and log permissions.",
    }
    if result.returncode:
        raise LogError(errors.get(result.returncode, f"PowerShell failed (exit {result.returncode}). Check local policy."))
    try:
        data = json.loads(result.stdout.decode("utf-8-sig"))
        events = [(int(r["slot"]), int(r["id"]), r["ip"]) for r in data]
    except (ValueError, TypeError, KeyError):
        raise LogError("Windows returned malformed event data. Verify the installed events.ps1 version.")
    if not events:
        raise LogError(errors[11])
    return aggregate(events, watch)


def aggregate(events, watch):
    buckets = [[0, 0, set(), set()] for _ in range(72)]
    for slot, event, address in events:
        if not 0 <= slot < len(buckets):
            continue
        row = buckets[slot]
        row[int(event == 4624)] += 1
        if address:
            try:
                ip = ipaddress.ip_address(address)
            except ValueError:
                continue
            ip = getattr(ip, "ipv4_mapped", None) or ip
            row[2].add(ip)
            if ip in watch:
                row[3].add(ip)
    if not any(a+b for a,b,_,_ in buckets):
        raise ValueError("No logon events in the last six hours. Check Windows auditing.")
    rows = [[a,b,len(s)] for a,b,s,_ in buckets]
    return rows[:60], rows[60:], [len(r[3]) for r in buckets[60:]]


def analyze(history, current, matches):
    model = SSHAnomalyDetector()
    varied = len(history) >= 30 and len(set(map(tuple, history))) >= 2
    if varied:
        model.train(history)
        flags = model.predict(current)
    else:
        flags = [0] * len(current)
    rows = []
    for i, ((failed, success, sources), flag, hits) in enumerate(zip(current, flags, matches), 1):
        level = "High" if hits or (flag == -1 and failed >= 20) else (
            "Review" if flag == -1 or failed >= 20 else "Typical" if varied else "Unscored")
        rows.append(dict(window=i, failed=failed, success=success, sources=sources,
                         hits=hits, anomaly=bool(flag == -1), level=level))
    return dict(rows=rows, baseline=len(history), scored=varied)


@app.post("/review/<mode>")
def review(mode):
    try:
        if mode == "windows":
            watch = {ipaddress.ip_address(x.strip()) for x in request.form.get("watch","").splitlines() if x.strip()}
            history, current, hits = windows(watch)
        elif mode == "csv":
            history, current = [parse_counts(io.StringIO(request.files[k].read().decode("utf-8-sig")))
                                for k in ("baseline", "current")]
            if len(history) < 30:
                raise ValueError("At least 30 baseline rows required.")
            hits = [0] * len(current)
        elif mode == "demo":
            history, current = demo()
            hits = [0] * len(current)
        else:
            abort(404)
        return jsonify(prepare(analyze(history,current,hits), mode))
    except LogError as exc:
        return jsonify(error=str(exc)), 400
    except (ValueError, csv.Error, KeyError, OSError, subprocess.TimeoutExpired):
        if mode == "windows":
            return jsonify(error="Check the watchlist for invalid IPs and verify events.ps1 exists."), 400
        return jsonify(error="Check both CSV headers, numeric counts and the 30-row baseline minimum."), 400


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


@app.post("/explain")
def explain():
    data = request.get_json()
    keys = ["failed","success","sources","hits"]
    if not isinstance(data,dict) or any(type(data.get(k)) is not int or not 0 <= data[k] <= 999999999 for k in keys):
        abort(400)
    question = data.get("question", "")
    if not isinstance(question, str) or len(question) > 400:
        abort(400)
    prompt = ("You are a defensive analyst. Answer the question using the counts. "
              "Quote the failed and successful counts. Give two specific checks and one limitation. "
              "Do not invent usernames, networks or lockouts. "
              "Question: " + question + ". "
              "Do not infer compromise. Hits are watchlist matches. Counts: " +
              json.dumps({k:data[k] for k in keys}))
    payload = json.dumps(dict(model="llama3.2:1b",prompt=prompt,stream=False,
                              options=dict(num_predict=300,temperature=0.2))).encode()
    try:
        client = build_opener(ProxyHandler({}), NoRedirect())
        req = Request("http://127.0.0.1:11434/api/generate",payload,{"Content-Type":"application/json"})
        with client.open(req,timeout=60) as response:
            return jsonify(answer=json.loads(response.read(65536))["response"])
    except (URLError, OSError, ValueError, KeyError, TypeError):
        return jsonify(error="Local Ollama unavailable. Start Ollama and install llama3.2:1b."),503


if __name__ == "__main__":
    server = make_server("127.0.0.1",8765,app,threaded=True)
    threading.Thread(target=device.monitor, daemon=True).start()
    url = "http://" + HOST
    print("Security Lab Pro",url,"| Ctrl+C to stop",flush=True)
    if "--desktop" in sys.argv:
        edge = Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)")) / "Microsoft/Edge/Application/msedge.exe"
        if edge.is_file():
            subprocess.Popen([str(edge),"--app="+url])
        else:
            webbrowser.open(url)
    server.serve_forever()
