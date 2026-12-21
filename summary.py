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

cap = errs.get("Out of host capacity.", 0)
h = "cron OK" if health == "OK" else "cron BEHIND"
headline = f"VM CAUGHT - check Oracle console" if caught else f"No VM yet - {tries} tries, 0 caught"
sub = f"{len(runs)} runs | {cap} capacity errors | {rl} rate-limit stops | {h} | last run {last_s}"
rows = [("Runs", f"{len(runs)} / ~{expected}"), ("Tries", tries), *[(k, v) for k, v in shape.items()],
        ("Capacity errors", cap), ("Other errors", tries - cap), ("Rate-limit stops", rl),
        ("Last run", last_s), ("Cron", health)]
text = f"{headline}\n{sub}\n\n" + "\n".join(f"{k}: {v}" for k, v in rows) + f"\n\n{URL}"
tr = "".join(f'<tr><td style="padding:3px 16px 3px 0;color:#666">{k}</td><td><b>{v}</b></td></tr>' for k, v in rows)
html = f'''<div style="display:none;max-height:0;overflow:hidden">{sub}</div>
<div style="font-family:Arial,sans-serif;font-size:15px;border-left:4px solid {'#2e7d32' if caught else '#b26a00'};padding-left:12px">
<div style="font-size:18px"><b>{headline}</b></div><div style="color:#666;margin:4px 0 12px">last 24 hours</div>
<table style="border-collapse:collapse">{tr}</table>
<p style="margin-top:12px"><a href="{URL}">Open runs on GitHub</a></p></div>'''
send(f"{'CAUGHT' if caught else 'No VM yet'} | {tries} tries/24h | {h}", text, html)
