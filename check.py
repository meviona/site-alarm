"""Opens each page of PAGES. A page that fails twice, WAIT seconds apart, is down: one mail, again every hour, one more
when it is back. Exit 1 only when a mail could not be sent, so GitHub's own failure mail is the backup.
The log of a public repository is public: it names pages by number, the mail names the address."""
import json, os, sys, time, urllib.error, urllib.request
from pathlib import Path

PAGES = [p.strip() for p in os.environ["PAGES"].splitlines() if p.strip()]  # "https://host/path" or "https://host/path=text it must hold"
MAIL_TO = os.environ["MAIL_TO"].split()
MAIL_URL = os.environ.get("MAIL_URL", "https://api.sendgrid.com/v3/mail/send")
WAIT = float(os.environ.get("WAIT", 60))
FAKE = os.environ.get("FAKE") == "true"
STATE = Path("state.json")


def problem(page):
    url, _, text = page.partition("=")
    req = urllib.request.Request(url, headers={"User-Agent": "GoffMetaAgent/uptime", "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            body = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return f"answered {e.code}"
    except Exception as e:
        return f"no answer ({type(getattr(e, 'reason', e)).__name__})"
    return "" if text in body else "answered 200 without the expected text"


def mail(subject, body):
    data = {"personalizations": [{"to": [{"email": m} for m in MAIL_TO]}],
            "from": {"email": os.environ["MAIL_FROM"], "name": "Site alarm"},
            "subject": subject, "content": [{"type": "text/plain", "value": body}]}
    req = urllib.request.Request(MAIL_URL, json.dumps(data).encode(), {
        "Authorization": "Bearer " + os.environ["SENDGRID_KEY"], "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print("mail accepted:", r.status)
            return True
    except Exception as e:
        print("mail NOT sent:", getattr(e, "code", type(e).__name__))
        return False


def main():
    pages = ["https://site-alarm-test.invalid/"] if FAKE else PAGES
    bad = {p: w for p in pages if (w := problem(p))}
    if bad:
        time.sleep(WAIT)
        bad = {p: w for p in bad if (w := problem(p))}
    for i, p in enumerate(pages, 1):
        print(f"page {i}: {bad.get(p, 'ok')}")
    now, clock = time.time(), time.strftime("%d %b %H:%M UTC", time.gmtime())
    lines = "\n".join(f"{p.partition('=')[0]}: {w}" for p, w in bad.items())
    if FAKE:
        return bool(bad) and mail("[TEST] Site alarm works", f"This is a test, the site is not down.\n{lines}\n{clock}")
    try:
        old = json.loads(STATE.read_text())
    except (OSError, ValueError):
        old = {}
    if bad and now - old.get("mailed", 0) >= 3540:
        since = old.get("since", clock)
        if not mail("Site is DOWN", f"Two checks in a row failed.\n{lines}\nDown since {since}, now {clock}. Next mail in an hour."):
            return False
        STATE.write_text(json.dumps({"since": since, "mailed": now}))
    elif not bad and old.get("since"):
        if not mail("Site is back", f"Every page answers again. It was down since {old['since']}, now {clock}."):
            return False
        STATE.write_text("{}")
    return True


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
