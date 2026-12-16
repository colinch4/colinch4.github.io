"""Submit updated colinch4.github.io URLs to IndexNow (Bing, Yandex, Naver, Seznam, Yep)."""
from __future__ import annotations
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
HOST = "colinch4.github.io"
ORIGIN = f"https://{HOST}"
INDEXNOW_KEY = "983770a4da210cacfe140edcc897e568"
ENDPOINT = "https://api.indexnow.org/indexnow"
BATCH_SIZE = 10_000


def post_url_from_file(path: Path) -> str | None:
    m = re.match(r'^(\d{4}-\d{2}-\d{2})-(.+)\.md$', path.name)
    if not m:
        return None
    head = path.read_text(encoding="utf-8", errors="replace")[:1500]
    m_pl = re.search(r'^permalink\s*:\s*(.+)$', head, re.M)
    if m_pl:
        rel = m_pl.group(1).strip().strip("\"'")
    else:
        slug = m.group(2).replace(" ", "-")
        rel = f"/{m.group(1)}/{slug}/"
    return ORIGIN + quote(rel, safe="/:@!$&'()*+,;=-._~")


def collect_recent_urls(min_lastmod: str) -> list[str]:
    urls = [f"{ORIGIN}/", f"{ORIGIN}/archive/", f"{ORIGIN}/tags/", f"{ORIGIN}/llms.txt"]
    for path in sorted((ROOT / "_posts").rglob("*.md")):
        if not re.match(r'^\d{4}-\d{2}-\d{2}-', path.name):
            continue
        head = path.read_text(encoding="utf-8", errors="replace")[:1200]
        m_lm = re.search(r'^lastmod\s*:\s*(\d{4}-\d{2}-\d{2})', head, re.M)
        m_dt = re.search(r'^date\s*:\s*(\d{4}-\d{2}-\d{2})', head, re.M)
        eff = m_lm.group(1) if m_lm else (m_dt.group(1) if m_dt else "")
        if eff >= min_lastmod:
            url = post_url_from_file(path)
            if url:
                urls.append(url)
    return list(dict.fromkeys(urls))


def collect_all_urls() -> list[str]:
    urls = [f"{ORIGIN}/", f"{ORIGIN}/archive/", f"{ORIGIN}/tags/", f"{ORIGIN}/about/", f"{ORIGIN}/llms.txt"]
    for path in sorted((ROOT / "_posts").rglob("*.md")):
        url = post_url_from_file(path)
        if url:
            urls.append(url)
    return list(dict.fromkeys(urls))


def collect_git_changed_urls(ref_range: str) -> list[str]:
    out = subprocess.check_output(
        ["git", "-C", str(ROOT), "diff", "--name-only", ref_range, "--", "_posts/"],
        text=True,
    )
    urls = []
    for line in out.splitlines():
        p = ROOT / line.strip()
        if p.is_file():
            url = post_url_from_file(p)
            if url:
                urls.append(url)
    return list(dict.fromkeys(urls))


def submit_batch(urls: list[str], dry_run: bool) -> int:
    payload = {
        "host": HOST,
        "key": INDEXNOW_KEY,
        "keyLocation": f"{ORIGIN}/{INDEXNOW_KEY}.txt",
        "urlList": urls,
    }
    if dry_run:
        print(f"[dry-run] Would submit {len(urls):,} URLs to {ENDPOINT}")
        for sample in urls[:10]:
            print(f"  - {sample}")
        return 200
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = Request(ENDPOINT, data=body, headers={"Content-Type": "application/json; charset=utf-8"}, method="POST")
    try:
        with urlopen(req, timeout=30) as resp:
            print(f"Submitted {len(urls):,} URLs -> HTTP {resp.status}")
            return resp.status
    except HTTPError as err:
        print(f"IndexNow HTTP error {err.code}: {err.read().decode('utf-8', 'replace')[:300]}", file=sys.stderr)
        return err.code
    except URLError as err:
        print(f"IndexNow network error: {err}", file=sys.stderr)
        return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["recent", "all", "git"], default="recent")
    parser.add_argument("--since", default="2026-12-01", help="Minimum date/lastmod for --mode recent")
    parser.add_argument("--git-range", default="HEAD~1..HEAD", help="Git range for --mode git")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    key_file = ROOT / f"{INDEXNOW_KEY}.txt"
    if not key_file.is_file() or key_file.read_text(encoding="utf-8").strip() != INDEXNOW_KEY:
        raise ValueError(f"IndexNow key file missing or mismatched: {key_file}")

    if args.mode == "recent":
        urls = collect_recent_urls(args.since)
    elif args.mode == "all":
        urls = collect_all_urls()
    else:
        urls = collect_git_changed_urls(args.git_range)

    if not urls:
        print("No URLs to submit.")
        return 0

    for offset in range(0, len(urls), BATCH_SIZE):
        status = submit_batch(urls[offset:offset + BATCH_SIZE], args.dry_run)
        if status not in (200, 202):
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
