"""Stage the public Jekyll source and verify the finished Pages artifact."""
import argparse
import csv
import json
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "scripts/retained-2023.tsv"
ARCHIVED = ROOT / "_posts/2023"
HOST = "colinch4.github.io"
VERIFY_FILES = (
    "ads.txt",
    "BingSiteAuth.xml",
    "google42ce57098e08e844.html",
    "googleaad218579c005e63.html",
    "naver9d97b8790e284bb39bb317703205f5a6.html",
    "naver9e97494c13fdc3944c3062b3771c0a0b.html",
    "yandex_fa64896c23573eb4.html",
)


def retained_posts():
    posts = {}
    urls = set()
    with MANIFEST.open(encoding="utf-8") as file:
        for number, (relative, url) in enumerate(csv.reader(file, delimiter="\t"), 1):
            source = (ROOT / relative).resolve(strict=True)
            if ARCHIVED not in source.parents or not source.is_file():
                raise ValueError(f"{MANIFEST.name}:{number}: invalid post path")
            if (
                source in posts or url in urls or not url.startswith("/2023-")
                or not url.endswith("/") or ".." in Path(url).parts
            ):
                raise ValueError(f"{MANIFEST.name}:{number}: invalid or duplicate record")
            posts[source] = url
            urls.add(url)
    if not posts:
        raise ValueError("No retained posts were listed")
    return posts


def omit(directory, names):
    relative = Path(directory).relative_to(ROOT)
    if not relative.parts:
        return {
            name for name in names
            if name.startswith(".") or name.startswith("_subject_")
            or name in {"scripts", "_site", "_drafts", "vendor", "Gemfile", "Gemfile.lock", "Rakefile"}
        }
    if relative == Path("_posts"):
        return {"2023"}
    return {name for name in names if name.startswith(".")}


def stage(destination, posts):
    if destination == ROOT or ROOT in destination.parents:
        raise ValueError("Use a new output directory outside the source repository")
    shutil.copytree(ROOT, destination, ignore=omit)
    for source in posts:
        target = destination / source.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    print(f"Staged {len(posts):,} retained 2023 posts and the other years")


def output_path(destination, url):
    path = destination / unquote(urlsplit(url).path).lstrip("/")
    return path / "index.html" if url.endswith("/") else path


def verify(destination, posts):
    for name in VERIFY_FILES:
        if (destination / name).read_bytes() != (ROOT / name).read_bytes():
            raise ValueError(f"Verification or advertising file changed: {name}")

    sitemap_index = ET.parse(destination / "sitemap_index.xml")
    if [node.text for node in sitemap_index.findall(".//{*}loc")] != [f"https://{HOST}/sitemap.xml"]:
        raise ValueError("Unexpected sitemap index")

    sitemap = ET.parse(destination / "sitemap.xml")
    urls = [node.text for node in sitemap.findall(".//{*}loc")]
    if len(set(urls)) != len(urls) or len(urls) > 50_000:
        raise ValueError("Invalid or duplicate sitemap entries")
    paths = set()
    for url in urls:
        parsed = urlsplit(url)
        if parsed.scheme != "https" or parsed.netloc != HOST or not output_path(destination, url).is_file():
            raise ValueError(f"Invalid sitemap target: {url}")
        paths.add(unquote(parsed.path))

    if missing := set(posts.values()) - paths:
        raise ValueError(f"Retained URLs are missing from sitemap: {sorted(missing)}")
    if retired := {path for path in paths if path.startswith("/2023-")} - set(posts.values()):
        raise ValueError(f"Unexpected 2023 URLs in sitemap: {sorted(retired)}")

    cards = json.loads((destination / "archive/posts.json").read_text(encoding="utf-8"))
    for card in cards:
        if not output_path(destination, card["url"]).is_file():
            raise ValueError(f"Broken archive URL: {card['url']}")
    for page in ("index.html", "archive/index.html", "tags/index.html", "404.html"):
        content = (destination / page).read_text(encoding="utf-8")
        if "pagead2.googlesyndication.com/pagead/js/adsbygoogle.js" not in content:
            raise ValueError(f"Missing AdSense loader in {page}")
    print(f"Verified {len(urls):,} sitemap URLs, {len(cards):,} archive entries and {len(posts):,} retained URLs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("stage", "verify"))
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    posts = retained_posts()
    if args.operation == "stage":
        stage(args.directory.resolve(), posts)
    else:
        verify(args.directory.resolve(), posts)


if __name__ == "__main__":
    main()
