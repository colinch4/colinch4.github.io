"""Generate navigable archives and sitemaps from the rendered Jekyll posts."""
import argparse
import gzip
import json
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from html import escape, unescape
from pathlib import Path
from urllib.parse import unquote, urlsplit
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://colinch4.github.io"
NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
PAGES_SIZE_LIMIT = 1_000_000_000
SITEMAP_URL_LIMIT = 50_000
SITEMAP_BYTE_LIMIT = 52_428_800
ARCHIVE_PAGE_SIZE = 120
VERIFY_FILES = (
    "ads.txt",
    "BingSiteAuth.xml",
    "google42ce57098e08e844.html",
    "googleaad218579c005e63.html",
    "naver9d97b8790e284bb39bb317703205f5a6.html",
    "naver9e97494c13fdc3944c3062b3771c0a0b.html",
    "yandex_fa64896c23573eb4.html",
)
PUBLIC_PAGES = ("/", "/archive/", "/tags/", "/about/")
RESTORED_POST = "/2021-05-31/컴퓨터-시스템-구조/"
CANONICAL = re.compile(r'<link rel="canonical" href="([^"]+)"')
TITLE = re.compile(r"<title(?:[\s>])", re.I)
DESCRIPTION = re.compile(r'<meta name="description"')
SOCIAL_URL = re.compile(r'<meta property="og:url"')


def output_path(directory, url):
    parsed = urlsplit(url)
    if parsed.netloc or parsed.scheme or not parsed.path.startswith("/"):
        raise ValueError(f"Expected a root-relative URL: {url}")
    path = Path(unquote(parsed.path).lstrip("/"))
    if ".." in path.parts or parsed.query or parsed.fragment:
        raise ValueError(f"Invalid output path: {url}")
    return directory / (path / "index.html" if parsed.path.endswith("/") else path)


def write(directory, url, content):
    path = output_path(directory, url)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def read_posts(directory):
    source = directory / "archive/posts.json"
    posts = json.loads(source.read_text(encoding="utf-8"))
    if not posts:
        raise ValueError("The build contains no posts")
    seen = set()
    for post in posts:
        key = unquote(post["url"])
        path = output_path(directory, post["url"])
        if key in seen or not path.is_file():
            raise ValueError(f"Duplicate or missing rendered post: {post['url']}")
        with path.open(encoding="utf-8") as file:
            head = file.read(16_384).split("</head>", 1)[0]
        canonical = [unquote(unescape(value)) for value in CANONICAL.findall(head)]
        if canonical != [ORIGIN + key] or len(TITLE.findall(head)) != 1:
            raise ValueError(f"Conflicting title or canonical: {post['url']}")
        if len(DESCRIPTION.findall(head)) > 1 or len(SOCIAL_URL.findall(head)) > 1:
            raise ValueError(f"Conflicting metadata: {post['url']}")
        seen.add(key)
    return posts


def xml(kind, entries):
    root = ET.Element(kind, xmlns=NS)
    for url, lastmod in entries:
        node = ET.SubElement(root, "sitemap" if kind == "sitemapindex" else "url")
        ET.SubElement(node, "loc").text = ORIGIN + url
        if lastmod:
            ET.SubElement(node, "lastmod").text = lastmod
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"


def write_sitemaps(directory, groups):
    files = [("/sitemap-pages.xml", None)]
    write(directory, files[0][0], xml("urlset", [(path, None) for path in PUBLIC_PAGES]))
    for month, posts in groups.items():
        entries = [(post["url"], post["lastmod"]) for post in posts if post["indexable"]]
        for offset in range(0, len(entries), SITEMAP_URL_LIMIT):
            number = offset // SITEMAP_URL_LIMIT + 1
            path = f"/sitemap-{month}-{number}.xml"
            data = xml("urlset", entries[offset:offset + SITEMAP_URL_LIMIT])
            if len(data.encode("utf-8")) > SITEMAP_BYTE_LIMIT:
                raise ValueError(f"Sitemap is too large: {path}")
            write(directory, path, data)
            files.append((path, None))
    index = xml("sitemapindex", files)
    write(directory, "/sitemap_index.xml", index)
    write(directory, "/sitemap.xml", index)
    for number in range(1, 5):
        write(directory, f"/sitemap_{number}.xml", index)


def archive_template(directory):
    html = (directory / "archive/index.html").read_text(encoding="utf-8")
    if html.count("<!-- archive-months -->") != 1:
        raise ValueError("The archive is missing its month navigation marker")
    return html


def nav_link(url, label):
    return f'<li><a href="{escape(url, quote=True)}">{escape(label)}</a></li>'


def date_label(date):
    return date.replace("-", ".")


def archive_page(directory, outline, url, title, content):
    header, rest = outline.split("<main ", 1)
    _, footer = rest.split("</main>", 1)
    header = re.sub(r"<title>[^<]*</title>", f"<title>{escape(title)} | Colin’s Blog</title>", header, count=1)
    header = re.sub(r'(<meta property="og:title" content=")[^"]*', lambda match: match[1] + escape(title), header)
    header = re.sub(r'<script type="application/ld\+json">.*?</script>', '', header, flags=re.S)
    header = header.replace(f'{ORIGIN}/archive/', ORIGIN + url)
    write(directory, url, header + f'<main id="content" class="shell" tabindex="-1"><h1>{escape(title)}</h1>{content}</main>' + footer)


def write_archive(directory, groups):
    outline = archive_template(directory)
    months = []
    for month, posts in groups.items():
        month_url = f"/archive/{month}/"
        months.append(nav_link(month_url, f"{date_label(month)} · {len(posts):,}개"))
        days = defaultdict(list)
        for post in posts:
            days[post["date"]].append(post)
        day_links = []
        for day, articles in days.items():
            day_url = f"{month_url}{day[-2:]}/"
            day_links.append(nav_link(day_url, f"{day[-2:]}일 · {len(articles):,}개"))
            count = (len(articles) + ARCHIVE_PAGE_SIZE - 1) // ARCHIVE_PAGE_SIZE
            pagination = "".join(
                nav_link(day_url if n == 1 else f"{day_url}{n}/", str(n))
                for n in range(1, count + 1)
            )
            for offset in range(0, len(articles), ARCHIVE_PAGE_SIZE):
                number = offset // ARCHIVE_PAGE_SIZE + 1
                url = day_url if number == 1 else f"{day_url}{number}/"
                links = "".join(nav_link(unquote(article["url"]), article["title"])
                                for article in articles[offset:offset + ARCHIVE_PAGE_SIZE])
                pages = f'<nav aria-label="글 목록 페이지"><ul class="pills">{pagination}</ul></nav>' if count > 1 else ""
                title = f"{date_label(day)} 게시글" + (f" · {number}페이지" if count > 1 else "")
                archive_page(directory, outline, url, title,
                             f'<p><a href="{month_url}">이달의 게시글</a></p>{pages}'
                             f'<ul class="archive-links">{links}</ul>')
        archive_page(directory, outline, month_url, f"{date_label(month)} 게시글",
                     f'<p><a href="/archive/">모든 게시 월</a></p><ul class="pills">{"".join(day_links)}</ul>')
        search_rows = [{"title": post["title"], "url": unquote(post["url"]),
                        "date": post["date"], "tags": post["tags"]} for post in posts]
        write(directory, f"/archive/search-{month}.json",
              json.dumps(search_rows, ensure_ascii=False, separators=(",", ":")))
    navigation = f'<section><h2>게시 월별로 보기</h2><ul class="pills">{"".join(months)}</ul></section>'
    write(directory, "/archive/", outline.replace("<!-- archive-months -->", navigation))
    write(directory, "/archive/catalog.json", json.dumps(list(groups), separators=(",", ":")))


def production_posts():
    def fetch(url):
        parsed = urlsplit(url)
        if not url.startswith(ORIGIN + "/sitemap") or not parsed.path.endswith(".xml"):
            raise ValueError(f"Unexpected production sitemap: {url}")
        with urlopen(url, timeout=30) as response:
            return ET.parse(response).findall(".//{*}loc")

    live = set()
    for entry in fetch(ORIGIN + "/sitemap_index.xml"):
        for node in fetch(entry.text):
            path = unquote(urlsplit(node.text).path)
            if re.match(r"^/\d{4}-\d{2}-\d{2}/", path):
                live.add(path)
    if not live:
        raise ValueError("The production sitemaps contain no posts to compare")
    return live


def write_post_redirects(directory, posts):
    redirects = json.loads((ROOT / "scripts/post-redirects.json").read_text(encoding="utf-8"))
    published = {unquote(post["url"]) for post in posts}
    indexable = {unquote(post["url"]) for post in posts if post["indexable"]}
    for source, target in redirects.items():
        if not re.fullmatch(r"/\d{4}-\d{2}-\d{2}/[^/]+/", source) or unquote(source) != source:
            raise ValueError(f"Expected a decoded post URL: {source}")
        path = output_path(directory, source)
        if source in published or path.exists():
            raise ValueError(f"Redirect source still exists: {source}")
        if target not in indexable:
            raise ValueError(f"Redirect target must be an indexable post: {target}")
        destination = escape(ORIGIN + target, quote=True)
        write(directory, source, (
            '<!doctype html><html lang="ko"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<title>통합 게시물로 이동</title>'
            f'<link rel="canonical" href="{destination}">'
            f'<meta http-equiv="refresh" content="0;url={destination}"></head>'
            f'<body><p><a href="{destination}">통합 게시물 읽기</a></p></body></html>\n'
        ))
    return set(redirects)


def verify_post_removals(directory, posts, redirects):
    removed = json.loads((ROOT / "scripts/post-removals.json").read_text(encoding="utf-8"))
    published = {unquote(post["url"]) for post in posts}
    if len(removed) != len(set(removed)):
        raise ValueError("Duplicate post removal URL")
    for url in removed:
        if not re.fullmatch(r"/\d{4}-\d{2}-\d{2}/[^/]+/", url) or unquote(url) != url:
            raise ValueError(f"Expected a decoded post URL: {url}")
        if url in published or url in redirects or output_path(directory, url).exists():
            raise ValueError(f"Removed post still exists: {url}")
    return set(removed)


def verify(directory, posts, live, redirects, removed):
    for name in VERIFY_FILES:
        if (directory / name).read_bytes() != (ROOT / name).read_bytes():
            raise ValueError(f"Verification or advertising file changed: {name}")
    public = {unquote(post["url"]) for post in posts}
    if RESTORED_POST not in public:
        raise ValueError("The repaired article URL is missing")
    if live:
        if missing := live - public - redirects - removed:
            raise ValueError(f"{len(missing)} production URLs are missing: {sorted(missing)[:12]}")
        print(f"Checked {len(live):,} production post URLs: "
              f"{len(live & redirects):,} redirects and {len(live & removed):,} confirmed removals")

    index = ET.parse(directory / "sitemap_index.xml").getroot()
    sitemap_paths = set()
    for node in index.findall(".//{*}loc"):
        path = output_path(directory, node.text.removeprefix(ORIGIN))
        if path.stat().st_size > SITEMAP_BYTE_LIMIT:
            raise ValueError(f"Overlarge sitemap: {path}")
        entries = ET.parse(path).findall(".//{*}loc")
        if not 0 < len(entries) <= SITEMAP_URL_LIMIT:
            raise ValueError(f"Invalid sitemap entry count: {path}")
        for entry in entries:
            route = entry.text.removeprefix(ORIGIN)
            normalized = unquote(route)
            if normalized in sitemap_paths or not output_path(directory, route).is_file():
                raise ValueError(f"Duplicate or missing sitemap target: {entry.text}")
            sitemap_paths.add(normalized)
    expected = {unquote(post["url"]) for post in posts if post["indexable"]} | set(PUBLIC_PAGES)
    if sitemap_paths != expected:
        raise ValueError("Sitemap entries do not match the rendered indexable URLs")

    for path in ("/", "/archive/", "/tags/", "/404.html", RESTORED_POST):
        content = output_path(directory, path).read_text(encoding="utf-8")
        if "pagead2.googlesyndication.com/pagead/js/adsbygoogle.js" not in content:
            raise ValueError(f"Missing AdSense loader at {path}")
    intermediate = directory / "archive/posts.json"
    size = sum(path.stat().st_size for path in directory.rglob("*") if path != intermediate and path.is_file())
    print(f"Verified {len(public):,} posts and {len(expected):,} sitemap entries; {size:,} bytes")
    if size > PAGES_SIZE_LIMIT:
        raise ValueError(f"The full site exceeds GitHub Pages' documented 1 GB limit: {size:,} bytes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    baseline = parser.add_mutually_exclusive_group()
    baseline.add_argument("--baseline", type=Path, help="Newline-separated production post paths, optionally gzip-compressed")
    baseline.add_argument("--compare-live", action="store_true", help="Check URLs in the live sitemap index")
    args = parser.parse_args()
    directory = args.directory.resolve()
    if directory == ROOT:
        raise ValueError("Provide the Jekyll output directory")
    posts = read_posts(directory)
    groups = defaultdict(list)
    for post in posts:
        groups[post["date"][:7]].append(post)
    write_sitemaps(directory, groups)
    write_archive(directory, groups)
    redirects = write_post_redirects(directory, posts)
    removed = verify_post_removals(directory, posts, redirects)
    live = production_posts() if args.compare_live else set()
    if args.baseline:
        open_baseline = gzip.open if args.baseline.suffix == ".gz" else open
        with open_baseline(args.baseline, "rt", encoding="utf-8") as file:
            live = set(file.read().splitlines())
        if not live:
            raise ValueError("The published URL baseline is empty")
    verify(directory, posts, live, redirects, removed)
    (directory / "archive/posts.json").unlink()


if __name__ == "__main__":
    main()
