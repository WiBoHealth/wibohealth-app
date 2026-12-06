"""Submit wibohealth.com URLs to IndexNow (Bing, Yandex, Seznam, Naver, Yep).

Google does not use IndexNow, so this never affects Google crawling.

Usage (from the repo root):
    python -X utf8 scripts/indexnow.py --all [--dry-run]
        Send every URL in the four sitemap files (one-off).
    python -X utf8 scripts/indexnow.py --changed [--dry-run]
        After a deploy: send only pages added, changed or deleted since the
        last submission (git diff between the tag indexnow/last-sent and HEAD).

Rules:
  * Nothing is sent unless the live key file returns 200 with the key.
  * Added/changed pages: sent only if they are in the current sitemap
    AND return 200 online.
  * Deleted pages: sent on their own (no sitemap or online check) if they
    were in the sitemap at the last submitted commit, i.e. were published.
  * --changed refuses to run unless HEAD has been pushed (HEAD == origin/main).
  * After a successful send the local git tag indexnow/last-sent moves to HEAD.
"""
import argparse
import json
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

HOST = "wibohealth.com"
BASE = f"https://{HOST}"
KEY = "d553330b36c0703d7d9460d52f6ce0a1"
KEY_LOCATION = f"{BASE}/{KEY}.txt"
ENDPOINT = "https://api.indexnow.org/indexnow"
SITEMAPS = ["sitemap-pages.xml", "sitemap-articles.xml",
            "sitemap-foods.xml", "sitemap-supplements.xml"]
STATE_TAG = "indexnow/last-sent"
MAX_URLS = 10000  # protocol limit per request
UA = "WiBoHealth-IndexNow/1.0"
ROOT = Path(__file__).resolve().parent.parent
LOC_RE = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>")


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", check=True).stdout


def sitemap_urls(rev=None):
    """URLs listed in the four section sitemaps (working tree or a git revision)."""
    urls = []
    for name in SITEMAPS:
        if rev:
            try:
                text = git("show", f"{rev}:{name}")
            except subprocess.CalledProcessError:
                continue
        else:
            text = (ROOT / name).read_text(encoding="utf-8")
        urls += LOC_RE.findall(text)
    return list(dict.fromkeys(urls))  # unique, keep order


def url_to_path(url):
    path = url[len(BASE):].lstrip("/")
    return path + "index.html" if path == "" or path.endswith("/") else path


def http_status(url, method="GET"):
    req = urllib.request.Request(url, method=method, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""


def check_key_online():
    status, body = http_status(KEY_LOCATION)
    ok = status == 200 and body.strip() == KEY
    print(f"Key file {KEY_LOCATION}: HTTP {status}, content {'OK' if ok else 'WRONG'}")
    return ok


def validate(urls):
    bad = [u for u in urls if not u.startswith(BASE + "/") or " " in u]
    if bad:
        sys.exit(f"ERROR: {len(bad)} URLs not on {BASE}: {bad[:5]}")
    if len(urls) > MAX_URLS:
        sys.exit(f"ERROR: {len(urls)} URLs exceed the {MAX_URLS} limit per request")


def submit(urls):
    payload = {"host": HOST, "key": KEY, "keyLocation": KEY_LOCATION, "urlList": urls}
    req = urllib.request.Request(
        ENDPOINT, data=json.dumps(payload).encode("utf-8"), method="POST",
        headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            status, body = r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        status, body = e.code, e.read().decode("utf-8", "replace")
    print(f"IndexNow response: HTTP {status} {body.strip()[:500]}")
    return status in (200, 202)


def changed_urls():
    try:
        base = git("rev-parse", "--verify", STATE_TAG).strip()
    except subprocess.CalledProcessError:
        sys.exit(f"ERROR: tag {STATE_TAG} missing; run --all once first")
    head = git("rev-parse", "HEAD").strip()
    print(f"Comparing {base[:9]} (last sent) .. {head[:9]} (HEAD)")
    diff = git("diff", "--name-status", "--no-renames", base, head, "--", "*.html")

    now = {url_to_path(u): u for u in sitemap_urls()}
    before = {url_to_path(u): u for u in sitemap_urls(base)}
    live, deleted, skipped = [], [], []
    for line in diff.splitlines():
        status, path = line.split("\t", 1)
        if status == "D":
            if path in before:
                deleted.append(before[path])
        elif path in now:
            live.append(now[path])
        else:
            skipped.append(path)

    ok_live = []
    for u in live:
        code, _ = http_status(u, "HEAD")
        (ok_live if code == 200 else skipped).append(u if code == 200 else f"{u} (HTTP {code})")
    print(f"Added/changed in sitemap and live: {len(ok_live)}")
    print(f"Deleted (were published): {len(deleted)}")
    print(f"Skipped (not in sitemap or not live): {len(skipped)}")
    for s in skipped[:20]:
        print("   skip", s)
    return ok_live + deleted


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--all", action="store_true", help="send every sitemap URL")
    mode.add_argument("--changed", action="store_true", help="send pages changed since last send")
    ap.add_argument("--dry-run", action="store_true", help="show what would be sent, send nothing")
    a = ap.parse_args()

    if a.changed and not a.dry_run:
        if git("rev-parse", "HEAD").strip() != git("rev-parse", "origin/main").strip():
            sys.exit("ERROR: HEAD is not pushed (HEAD != origin/main); deploy first")

    urls = sitemap_urls() if a.all else changed_urls()
    validate(urls)
    print(f"URLs to send: {len(urls)}")
    for u in urls[:5]:
        print("  ", u)
    if len(urls) > 5:
        print(f"   ... and {len(urls) - 5} more")

    if a.dry_run:
        print("Dry run: nothing sent.")
        return
    if not check_key_online():
        sys.exit("ERROR: key file is not live; nothing sent")
    if urls and not submit(urls):
        sys.exit("ERROR: IndexNow rejected the request; state not updated")
    git("tag", "-f", STATE_TAG, "HEAD")
    print(f"Tag {STATE_TAG} -> HEAD")


if __name__ == "__main__":
    main()
