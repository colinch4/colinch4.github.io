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
    "983770a4da210cacfe140edcc897e568.txt",
)
PUBLIC_PAGES = (
    "/",
    "/topics/",
    "/topics/python/",
    "/topics/javascript/",
    "/topics/java/",
    "/topics/flutter/",
    "/topics/android/",
    "/topics/ios/",
    "/topics/systems/",
    "/topics/infra/",
    "/archive/",
    "/tags/",
    "/about/",
    "/privacy/",
)
TOPIC_PAGE_SIZE = 48
TOPICS = (
    (
        "python",
        "Python · 데이터 · 자동화",
        "Python 문법, 데이터 시각화, 자동화, NLP·머신러닝 실전 가이드를 모았다.",
        {
            "python", "파이썬", "matplotlib", "moviepy", "pydub", "pyautogui", "pygame",
            "selenium", "keras", "pandas", "numpy", "scipy", "seaborn", "fastapi",
            "django", "flask", "tkinter", "pypdf", "pypdf2", "konlpy", "python-pptx",
            "머신러닝", "딥러닝", "nlp", "labelimg", "anaconda", "ffmpeg", "generator",
            "list-comprehension", "for-else", "regex", "venv",
        },
        ("python", "파이썬", "matplotlib", "moviepy", "pandas", "numpy", "selenium", "tkinter", "pypdf", "konlpy", "pygame", "keras", "scipy", "seaborn", "fastapi", "django"),
    ),
    (
        "javascript",
        "JavaScript · TypeScript · 웹",
        "JavaScript, TypeScript, React, Node.js, HTML/CSS 프론트엔드·웹 개발 노트다.",
        {
            "javascript", "js", "typescript", "ts", "react", "angular", "vue", "vue.js",
            "nodejs", "node.js", "jquery", "chartjs", "html", "css", "webpack", "json",
            "print", "security", "phaser",
        },
        ("javascript", "자바스크립트", "typescript", "react", "angular", "vue", "node.js", "jquery", "chart.js", "css", "html"),
    ),
    (
        "java",
        "Java · Spring · 백엔드",
        "Java 핵심 문법, Spring·MyBatis·Kafka·PDFBox 백엔드 구현과 오류 해결 기록이다.",
        {
            "java", "자바", "spring", "springboot", "스프링", "mybatis", "kafka",
            "pdfbox", "commons-vfs", "rxjava", "effective-java",
        },
        ("java", "자바", "spring", "스프링", "mybatis", "kafka", "pdfbox"),
    ),
    (
        "flutter",
        "Flutter · Dart",
        "Flutter 위젯, 상태·네이티브 플러그인, Dart 문법과 앱 구현 문제 해결 노트다.",
        {"flutter", "플러터", "dart", "다트", "nfc"},
        ("flutter", "플러터", "dart"),
    ),
    (
        "android",
        "Android · Kotlin",
        "Android 앱 생명주기, 권한, WakeLock, Kotlin 및 RxAndroid 실전 정리다.",
        {"android", "안드로이드", "kotlin", "코틀린", "rxandroid"},
        ("android", "안드로이드", "kotlin", "코틀린", "rxandroid"),
    ),
    (
        "ios",
        "iOS · Swift",
        "iOS 앱 개발, Swift 문법, UIKit·SwiftUI·인증 및 저장소 처리 가이드다.",
        {"ios", "swift", "swiftui", "uikit", "authentication"},
        ("ios", "swift", "uikit", "swiftui"),
    ),
    (
        "systems",
        "C · C++ · Go · 기타 언어",
        "C, C++, C#, Go, Rust, PHP, Ruby, Clojure, Elixir, Perl, R 언어별 노트다.",
        {
            "c", "c언어", "c++", "cpp", "c#", "csharp", "go", "golang", "rust", "php",
            "ruby", "clojure", "elixir", "perl", "r", "r언어", "rlang", "concurrency",
        },
        ("c++", "c#", "c언어", "golang", "rust", "php", "ruby", "clojure", "elixir", "perl"),
    ),
    (
        "infra",
        "Linux · DB · 네트워크 · 도구",
        "Linux, Shell, SQL, Docker, Git, 네트워크, CS·개발 용어 정리다.",
        {
            "linux", "리눅스", "shell", "bash", "sql", "mysql", "postgresql", "redis",
            "dynamodb", "database", "데이터베이스", "nosql", "docker", "kubernetes",
            "aws", "cloud", "devops", "monitoring", "serverless", "message-queue",
            "git", "sourcetree", "network", "rest-api", "socket", "nginx", "cs", "os",
            "oop", "blockchain", "개발", "용어정리", "기획", "career", "book",
        },
        ("linux", "리눅스", "docker", "도커", "git", "소스트리", "sql", "mysql", "postgres", "redis", "네트워크", "소켓", "nginx", "aws"),
    ),
)
TOPIC_BY_SLUG = {slug: (name, desc) for slug, name, desc, _, _ in TOPICS}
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
    all_lastmods = [post["lastmod"] for posts in groups.values() for post in posts if post["indexable"] and post.get("lastmod")]
    site_lastmod = max(all_lastmods) if all_lastmods else None
    files = [("/sitemap-pages.xml", site_lastmod)]
    write(directory, files[0][0], xml("urlset", [(path, site_lastmod) for path in PUBLIC_PAGES]))
    for month, posts in groups.items():
        entries = [(post["url"], post["lastmod"]) for post in posts if post["indexable"]]
        for offset in range(0, len(entries), SITEMAP_URL_LIMIT):
            chunk = entries[offset:offset + SITEMAP_URL_LIMIT]
            number = offset // SITEMAP_URL_LIMIT + 1
            path = f"/sitemap-{month}-{number}.xml"
            data = xml("urlset", chunk)
            if len(data.encode("utf-8")) > SITEMAP_BYTE_LIMIT:
                raise ValueError(f"Sitemap is too large: {path}")
            write(directory, path, data)
            chunk_lastmod = max((lm for _, lm in chunk if lm), default=None)
            files.append((path, chunk_lastmod))
    index = xml("sitemapindex", files)
    write(directory, "/sitemap_index.xml", index)
    write(directory, "/sitemap.xml", index)
    for number in range(1, 5):
        write(directory, f"/sitemap_{number}.xml", index)


def write_llms_txt(directory, posts):
    """Generate /llms.txt following the llmstxt.org convention for AI search & retrieval."""
    indexable = [p for p in posts if p["indexable"]]
    tag_counts = defaultdict(int)
    for p in indexable:
        for t in p.get("tags") or []:
            tag_counts[str(t).strip().lower()] += 1
    top_tags = [tag for tag, _ in sorted(tag_counts.items(), key=lambda x: (-x[1], x[0]))[:20]]

    # Featured: recently curated/updated posts (sorted by lastmod desc, then date desc)
    featured = sorted(
        [p for p in indexable if p.get("lastmod", "") >= "2026-01-01" or p.get("date", "") >= "2026-01-01"],
        key=lambda p: (p.get("lastmod", ""), p.get("date", ""), p["url"]),
        reverse=True,
    )[:60]

    lines = [
        "# Colin's Blog",
        "",
        "> Flutter, Python, JavaScript, Java, Android, iOS, Docker, 백엔드 및 CS 개발 실전 노트를 정리하는 기술 블로그다. 각 글은 핵심 결론과 실행·비교 기준, 공식 문서 출처를 함께 제공한다.",
        "",
        f"- Site: {ORIGIN}/",
        f"- Total Published Guides: {len(indexable):,}",
        f"- Primary Languages: Korean (ko), English (en)",
        f"- Sitemap Index: {ORIGIN}/sitemap_index.xml",
        f"- RSS Feed: {ORIGIN}/feed.xml",
        "",
        "## Core Navigation",
        "",
        f"- [홈 (최근 게시글)]({ORIGIN}/): 최신 검증 개발 가이드 목록",
        f"- [주제별 허브 (Topics)]({ORIGIN}/topics/): 8개 핵심 기술 주제별 분류 (Python, JavaScript, Java, Flutter, Android, iOS, 언어, 인프라/DB)",
        f"- [전체 글 검색 (Archive)]({ORIGIN}/archive/): 키워드·태그·게시 월별 전체 글 검색",
        f"- [태그 디렉터리]({ORIGIN}/tags/): 주요 주제 태그 ({', '.join(top_tags)})",
        f"- [블로그 소개]({ORIGIN}/about/): 블로그 안내 및 연락처",
        "",
        "## Verified & Recently Updated Guides",
        "",
    ]
    for p in featured:
        url = ORIGIN + unquote(p["url"])
        desc = (p.get("description") or "").replace("\n", " ").strip()
        suffix = f": {desc}" if desc else ""
        lines.append(f"- [{p['title']}]({url}){suffix}")

    lines.extend([
        "",
        "## Optional",
        "",
        f"- [Sitemap Index]({ORIGIN}/sitemap_index.xml): 월별 전체 게시물 URL 색인",
        f"- [RSS 2.0 Feed]({ORIGIN}/feed.xml): 최신 50개 게시물 피드",
        f"- [Alternate RSS Feed]({ORIGIN}/rss.xml): 최신 50개 게시물 피드 (호환 경로)",
        "",
    ])
    write(directory, "/llms.txt", "\n".join(lines))


def archive_template(directory):
    html = (directory / "archive/index.html").read_text(encoding="utf-8")
    if html.count("<!-- archive-months -->") != 1:
        raise ValueError("The archive is missing its month navigation marker")
    return html


def nav_link(url, label):
    return f'<li><a href="{escape(url, quote=True)}">{escape(label)}</a></li>'


def date_label(date):
    return date.replace("-", ".")


def archive_page(directory, outline, url, title, content, description=None):
    header, rest = outline.split("<main ", 1)
    _, footer = rest.split("</main>", 1)
    header = re.sub(r"<title>[^<]*</title>", f"<title>{escape(title)} | Colin’s Blog</title>", header, count=1)
    header = re.sub(r'(<meta property="og:title" content=")[^"]*', lambda match: match[1] + escape(title), header)
    if description:
        header = re.sub(r'(<meta name="description" content=")[^"]*', lambda match: match[1] + escape(description), header)
        header = re.sub(r'(<meta property="og:description" content=")[^"]*', lambda match: match[1] + escape(description), header)
    header = re.sub(r'<script type="application/ld\+json">.*?</script>', '', header, flags=re.S)
    header = header.replace(f'{ORIGIN}/archive/', ORIGIN + url)
    write(directory, url, header + f'<main id="content" class="shell" tabindex="-1"><h1>{escape(title)}</h1>{content}</main>' + footer)


def classify_topic(post):
    tags = {str(t).strip().lower() for t in (post.get("tags") or []) if str(t).strip()}
    for slug, _, _, tag_set, _ in TOPICS:
        if tags & tag_set:
            return slug
    title_low = post.get("title", "").lower()
    for slug, _, _, _, keywords in TOPICS:
        if any(k in title_low for k in keywords):
            return slug
    return "infra"


def render_article_items(articles):
    items = []
    for post in articles:
        url = escape(unquote(post["url"]), quote=True)
        title = escape(post["title"])
        date = escape(date_label(post["date"]))
        desc = (post.get("description") or "").strip()
        desc_html = f'<p class="article-desc">{escape(desc[:115])}</p>' if desc else ""
        items.append(
            f'<li><time datetime="{escape(post["date"])}">{date}</time>'
            f'<div class="article-item"><a href="{url}">{title}</a>{desc_html}</div></li>'
        )
    return f'<ul class="article-list">{"".join(items)}</ul>'


def write_topics(directory, outline, posts):
    by_topic = defaultdict(list)
    for post in posts:
        if post["indexable"]:
            by_topic[classify_topic(post)].append(post)

    cards = []
    for slug, name, desc, _, _ in TOPICS:
        articles = by_topic.get(slug, [])
        articles.sort(key=lambda p: (p.get("lastmod", ""), p.get("date", ""), p["url"]), reverse=True)
        cards.append(
            f'<li><a href="/topics/{slug}/"><strong>{escape(name)}</strong>'
            f'<span>{len(articles):,}개 글 · {escape(desc)}</span></a></li>'
        )

        featured = [p for p in articles if p.get("lastmod", "") >= "2026-01-01" or p.get("date", "") >= "2026-01-01"][:12]
        page_count = max(1, (len(articles) + TOPIC_PAGE_SIZE - 1) // TOPIC_PAGE_SIZE)
        for page_num in range(1, page_count + 1):
            offset = (page_num - 1) * TOPIC_PAGE_SIZE
            chunk = articles[offset:offset + TOPIC_PAGE_SIZE]
            url = f"/topics/{slug}/" if page_num == 1 else f"/topics/{slug}/{page_num}/"
            page_title = name if page_num == 1 else f"{name} · {page_num}페이지"
            parts = [
                f'<p class="topic-lead">{escape(desc)} 총 {len(articles):,}개 글이 정리되어 있다. '
                f'<a href="/topics/">전체 주제</a> · <a href="/archive/">키워드 검색</a></p>'
            ]
            if page_num == 1 and featured:
                parts.append(f'<section class="home-section"><h2>추천 · 검증 가이드</h2>{render_article_items(featured)}</section>')
            if page_count > 1:
                nav_links = []
                if page_num > 1:
                    prev_url = f"/topics/{slug}/" if page_num == 2 else f"/topics/{slug}/{page_num - 1}/"
                    nav_links.append(f'<a rel="prev" href="{prev_url}">이전 페이지</a>')
                nav_links.append(f'<span>{page_num} / {page_count}</span>')
                if page_num < page_count:
                    nav_links.append(f'<a rel="next" href="/topics/{slug}/{page_num + 1}/">다음 페이지</a>')
                pager = f'<nav class="pagination" aria-label="주제 글 목록 페이지">{"".join(nav_links)}</nav>'
            else:
                pager = ""
            parts.append(f'<section class="home-section"><h2>전체 글</h2>{render_article_items(chunk)}{pager}</section>')
            archive_page(directory, outline, url, page_title, "".join(parts), description=desc)

    hub_content = (
        '<p class="topic-lead">관심 있는 기술 주제를 선택하면 대표 검증 가이드와 전체 글 목록을 한 번에 볼 수 있다.</p>'
        f'<ul class="topic-grid topic-grid-wide">{"".join(cards)}</ul>'
    )
    archive_page(
        directory,
        outline,
        "/topics/",
        "주제별 가이드",
        hub_content,
        description="Python, JavaScript, Java, Flutter, Android, iOS, 시스템 언어, Linux/DB 주제별로 Colin's Blog 글을 탐색한다.",
    )


def enrich_posts(directory, posts):
    """Inject static HTML breadcrumbs (+ BreadcrumbList JSON-LD) and related posts into rendered post HTML."""
    indexable = [p for p in posts if p["indexable"]]
    by_tag = defaultdict(list)
    by_topic = defaultdict(list)
    for p in indexable:
        topic = classify_topic(p)
        by_topic[topic].append(p)
        for t in p.get("tags") or []:
            key = str(t).strip().lower()
            if key:
                by_tag[key].append(p)

    # Sort pools: curated/updated first, then recent date
    sort_key = lambda p: (1 if (p.get("lastmod", "") >= "2026-01-01" or p.get("date", "") >= "2026-01-01") else 0, p.get("lastmod", ""), p.get("date", ""))
    for pool in by_tag.values():
        pool.sort(key=sort_key, reverse=True)
    for pool in by_topic.values():
        pool.sort(key=sort_key, reverse=True)

    for post in posts:
        path = output_path(directory, post["url"])
        html = path.read_text(encoding="utf-8")
        if "<!-- post-breadcrumb -->" not in html and "<!-- post-related -->" not in html:
            continue

        topic = classify_topic(post)
        topic_name = TOPIC_BY_SLUG[topic][0]
        topic_url = f"/topics/{topic}/"
        post_url_full = ORIGIN + post["url"]

        bc_ld = json.dumps({
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "홈", "item": ORIGIN + "/"},
                {"@type": "ListItem", "position": 2, "name": topic_name, "item": ORIGIN + topic_url},
                {"@type": "ListItem", "position": 3, "name": post["title"], "item": post_url_full},
            ],
        }, ensure_ascii=False).replace("</", "<\\/")
        bc_html = (
            f'<nav class="breadcrumb" aria-label="현재 위치">'
            f'<a href="/">홈</a><span aria-hidden="true">›</span>'
            f'<a href="{topic_url}">{escape(topic_name)}</a>'
            f'</nav><script type="application/ld+json">{bc_ld}</script>'
        )

        # Pick up to 6 diverse indexable related posts
        related = []
        seen_urls = {post["url"]}
        post_tags = [str(t).strip().lower() for t in (post.get("tags") or []) if str(t).strip()]
        # Prefer specific tags (smaller pools first) before broad topic pool
        post_tags.sort(key=lambda t: len(by_tag.get(t, [])))
        for t in post_tags:
            for cand in by_tag.get(t, [])[:24]:
                if cand["url"] not in seen_urls:
                    related.append(cand)
                    seen_urls.add(cand["url"])
                    if len(related) >= 6:
                        break
            if len(related) >= 6:
                break
        if len(related) < 6:
            for cand in by_topic.get(topic, [])[:30]:
                if cand["url"] not in seen_urls:
                    related.append(cand)
                    seen_urls.add(cand["url"])
                    if len(related) >= 6:
                        break

        if related:
            rel_html = (
                f'<section class="related-posts" aria-label="관련 글">'
                f'<div class="section-head"><h2>함께 읽을 {escape(topic_name)} 글</h2>'
                f'<a href="{topic_url}">전체 보기 →</a></div>'
                f'{render_article_items(related)}'
                f'</section>'
            )
        else:
            rel_html = ""

        html = html.replace("<!-- post-breadcrumb -->", bc_html, 1)
        html = html.replace("<!-- post-related -->", rel_html, 1)
        path.write_text(html, encoding="utf-8")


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
        search_rows = []
        for post in posts:
            row = {
                "title": post["title"],
                "url": unquote(post["url"]),
                "date": post["date"],
                "tags": post["tags"],
            }
            desc = (post.get("description") or "").strip()
            if desc:
                row["desc"] = desc[:120]
            if post.get("lastmod") and post["lastmod"] != post["date"]:
                row["lastmod"] = post["lastmod"]
            if not post["indexable"]:
                row["ni"] = 1
            search_rows.append(row)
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
    if not (directory / "llms.txt").is_file():
        raise ValueError("Missing generated /llms.txt file")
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
    write_llms_txt(directory, posts)
    outline = archive_template(directory)
    write_topics(directory, outline, posts)
    write_archive(directory, groups)
    enrich_posts(directory, posts)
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
