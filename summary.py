"""Daily summary: parse the last 24h of catch-vm run logs and email a structured report."""
import json, os, re, subprocess, collections
from datetime import datetime, timedelta, timezone
from mail import send

R = os.environ["GITHUB_REPOSITORY"]
IST = timezone(timedelta(hours=5, minutes=30))
def gh(*a): return subprocess.run(["gh", *a, "-R", R], capture_output=True, text=True).stdout
fmt = lambda d: d.astimezone(IST).strftime("%d %b %H:%M IST")
URL = f"https://github.com/{R}/actions/workflows/catch-vm.yml"

wf = {w["name"]: w["state"] for w in json.loads(gh("workflow", "list", "--all", "--json", "name,state") or "[]")}
since = datetime.now(timezone.utc) - timedelta(hours=24)
runs = [r for r in json.loads(gh("run", "list", "-w", "catch-vm.yml", "-L", "300", "--json", "databaseId,createdAt") or "[]")
        if datetime.fromisoformat(r["createdAt"].replace("Z", "+00:00")) > since]

shape, errs, tries, rl, last = collections.Counter(), collections.Counter(), 0, 0, None
pat = re.compile(r'(\d\d:\d\d:\d\d) \{"ocpus":(\d+),"memoryInGBs":(\d+)\}:(.*)')
for r in runs:
    log = gh("run", "view", str(r["databaseId"]), "--log")
    rl += log.count("rate limited")
    for t, o, g, msg in pat.findall(log):
        tries += 1; shape[f"{o} OCPU / {g} GB"] += 1
        m = re.search(r'"message": "([^"]+)', msg); errs[m.group(1) if m else "other"] += 1
    if log: last = max(last or r["createdAt"], r["createdAt"])
caught = wf.get("catch-vm") != "active"
expected = 144
health = "OK" if len(runs) >= 0.5 * expected else "BEHIND (GitHub is skipping scheduled runs)"
verdict = "VM CAUGHT / cron paused - check the Oracle console" if caught else "No VM yet - still hunting"
last_s = fmt(datetime.fromisoformat(last.replace("Z", "+00:00"))) if last else "n/a"

rows = [("Runs (cron sessions)", f"{len(runs)} of ~{expected} expected"), ("Launch tries", tries),
        *[(f"  {k}", v) for k, v in shape.items()], *[(f"  Error: {k}", v) for k, v in errs.items()],
        ("Rate-limit stops", rl), ("Last run", last_s), ("Cron health", health)]
text = f"{verdict}\nLast 24h\n" + "\n".join(f"- {k}: {v}" for k, v in rows) + f"\n\nRuns: {URL}"
tr = "".join(f'<tr><td style="padding:6px 12px;color:#555">{k}</td><td style="padding:6px 12px;text-align:right"><b>{v}</b></td></tr>' for k, v in rows)
color = "#2e7d32" if caught else "#b26a00"
html = f'''<div style="font-family:Arial,sans-serif;max-width:520px;margin:auto">
<div style="background:{color};color:#fff;padding:14px 16px;border-radius:8px 8px 0 0"><div style="font-size:12px;opacity:.85">OCI VM catcher - daily report</div><div style="font-size:18px"><b>{verdict}</b></div></div>
<table style="width:100%;border-collapse:collapse;border:1px solid #ddd;border-top:0">{tr}</table>
<p style="font-size:13px;margin:14px 0"><a href="{URL}">View runs and logs on GitHub</a></p></div>'''
send(f"[OCI catcher] {'CAUGHT' if caught else 'no VM yet'} - {tries} tries in 24h", text, html)
