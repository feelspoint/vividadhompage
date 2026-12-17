"""Send changed vividad.net pages to IndexNow (Bing, Naver, Yandex, Seznam ...).

Usage (run by .github/workflows/indexnow.yml after a push to main):
  python3 tools/indexnow.py <before-sha> <after-sha>   # changed pages only
  python3 tools/indexnow.py --all                       # every URL in sitemap.xml
The key file is the 32-hex-character <key>.txt at the repository root.
If the push adds the key file (first run) or there is no usable before-sha, every sitemap URL is sent.
"""
import json
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOST = "vividad.net"
SITE = f"https://{HOST}"
ENDPOINT = "https://api.indexnow.org/indexnow"
SKIP = re.compile(r"^(404\.html|ko/|google[0-9a-f]+\.html|naver[0-9a-f]+\.html|assets/|images/)")


def find_key():
    keys = [p for p in ROOT.glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}", p.stem)]
    if len(keys) != 1:
        sys.exit(f"expected one IndexNow key file at the root, found {len(keys)}")
    return keys[0].stem


def sitemap_urls():
    return re.findall(r"<loc>(.*?)</loc>", (ROOT / "sitemap.xml").read_text(encoding="utf-8"))


def changed_urls(before, after, key):
    out = subprocess.run(["git", "diff", "--name-only", f"{before}..{after}"], cwd=ROOT,
                         capture_output=True, text=True)
    if out.returncode != 0:
        return None
    files = out.stdout.split()
    if f"{key}.txt" in files:  # first run after adding the key
        return None
    urls = []
    for f in files:
        if not f.endswith(".html") or SKIP.match(f):
            continue
        path = "/" + f[: -len("index.html")] if f.endswith("index.html") else "/" + f
        urls.append(SITE + path)
    return sorted(set(urls))


def wait_for_key(key, tries=30):
    """GitHub Pages deploys in parallel; wait until the key file (and so the new build) is live."""
    for _ in range(tries):
        try:
            with urllib.request.urlopen(f"{SITE}/{key}.txt", timeout=15) as r:
                if r.read().decode().strip() == key:
                    return True
        except Exception:
            pass
        time.sleep(20)
    return False


def main():
    key = find_key()
    if len(sys.argv) > 1 and sys.argv[1] == "--all":
        urls = sitemap_urls()
    else:
        before, after = sys.argv[1], sys.argv[2]
        urls = None if set(before) == {"0"} else changed_urls(before, after, key)
        if urls is None:
            urls = sitemap_urls()
    if not urls:
        print("No page changes to submit.")
        return
    if not wait_for_key(key):
        sys.exit("key file is not reachable on the live site")
    time.sleep(60)  # let the rest of the Pages deploy settle
    body = json.dumps({"host": HOST, "key": key, "keyLocation": f"{SITE}/{key}.txt",
                       "urlList": urls[:10000]}).encode()
    req = urllib.request.Request(ENDPOINT, data=body, method="POST",
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            status = r.status
    except urllib.error.HTTPError as e:
        status = e.code
    print(f"IndexNow: submitted {len(urls)} URL(s), HTTP {status}")
    for u in urls:
        print("  " + u)
    if status not in (200, 202):
        sys.exit(1)


if __name__ == "__main__":
    main()
