"""Generate the home and blog listings from docs/blog/<slug>/index.html."""
import json
import re
import subprocess
import sys
from datetime import date
from html import escape, unescape
from pathlib import Path
from textwrap import indent

ROOT = Path(__file__).resolve().parents[1]
MONTHS = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
PAGES = ("docs/index.html", "docs/blog.html", "docs/blog/index.html")


def git(*args, data=None):
    return subprocess.check_output(["git", *args], cwd=ROOT, input=data).decode("utf-8")


def parse_post(path, html):
    def field(pattern):
        found = re.search(pattern, html, re.I | re.S)
        if not found:
            raise ValueError(f"{path}: falta {pattern}")
        return unescape(re.sub(r"<[^>]+>", "", found[1])).strip()

    stamp = re.search(r'<time\b[^>]*datetime=["\'](\d{4}-\d\d-\d\d)', html)
    if stamp:
        published = date.fromisoformat(stamp[1])
    else:
        day, month, year = field(r'class="post-date"[^>]*>(.*?)</').lower().split(" de ")
        published = date(int(year), MONTHS.index(month) + 1, int(day))

    url = path[len("docs/"):-len("index.html")]
    image = field(r'<meta\s+property="og:image"\s+content="([^"]+)"')
    image = image.removeprefix("https://fotografiabelenbuuur.com/").lstrip("/")
    if url == "blog/geometria-ciudad-mar-iv-porec/" and image == "media/logos/socialpre.jpg":
        image = "media/img/blogs/porec.jpg"
    alt = next((unescape(a) for src, a in re.findall(r'<img\s+src="([^"]+)"\s+alt="([^"]+)"', html)
                if src == image), None)
    summary = re.search(r'<meta name="blog-excerpt" content="([^"]+)"', html)
    return published, dict(title=field(r"<h1\b[^>]*>(.*?)</h1>"),
                           date=f"{MONTHS[published.month-1].capitalize()} de {published.year}",
                           excerpt=unescape(summary[1]) if summary else field(r'class="post-subtitle"[^>]*>(.*?)</p>'),
                           image=image, url=url, alt=alt)


def card(post, featured=False, latest=False):
    heading = "h2" if featured else "h3"
    badge = '<span class="blog-post-badge">Blog más reciente</span>\n        ' if latest else ""
    alt = escape(post["alt"] or post["title"])
    p = {k: escape(v) for k, v in post.items() if v}
    style = ' class="blog-cover-tics"' if "arquitectura-tics-barrio" in p["image"] else ""
    return f"""<article class="blog-post">
    <div class="blog-post-image">
        <img src="{p['image']}" alt="{alt}"{style} loading="lazy">
    </div>
    <div class="blog-post-content">
        {badge}<span class="blog-post-date">{p['date']}</span>
        <{heading}>{p['title']}</{heading}>
        <p>{p['excerpt']}</p>
        <a href="{p['url']}" class="blog-post-link">Leer más →</a>
    </div>
</article>"""


def render(path, html, posts):
    if path == PAGES[0]:
        latest = json.dumps(posts[:1], ensure_ascii=False).replace("<", "\\u003c")
        start = html.index("const rawPosts = ")
        end = html.index("];", start) + 2
        return html[:start] + "const rawPosts = " + latest + ";" + html[end:]

    # Replace only the featured cards and "Todos los blogs", preserving categories.
    start = html.index("\n", html.index('<div class="blog-grid">')) + 1
    end = html.index("</article>", html.rindex("<article", start, html.index('<section class="blog-history"'))) + len("</article>")
    featured = "\n\n".join(card(p, True, i == 0) for i, p in enumerate(posts[:2]))
    html = html[:start] + indent(featured, " " * 16) + html[end:]
    start = html.index("\n", html.index('<div class="blog-history-grid">')) + 1
    end = html.index('                        <article class="blog-post blog-post-archive">', start)
    archive = "\n\n".join(card(p) for p in posts)
    return html[:start] + indent(archive, " " * 24) + "\n\n" + html[end:]


def main(staged):
    if staged:
        changed = git("diff", "--cached", "--name-only", "--no-renames", "--", "docs/blog").splitlines()
        if not any(re.fullmatch(r"docs/blog/[^/]+/index.html", p) for p in changed):
            return
        paths = git("ls-files", "--", "docs/blog/*/index.html").splitlines()
    else:
        paths = [p.relative_to(ROOT).as_posix() for p in (ROOT / "docs/blog").glob("*/index.html")]

    def read(path):
        return git("show", ":" + path) if staged else (ROOT / path).read_text(encoding="utf-8")

    entries = [parse_post(p, read(p)) for p in paths if re.fullmatch(r"docs/blog/[^/]+/index.html", p)]
    posts = [p for _, p in sorted(entries, key=lambda item: (item[0], item[1]["url"]), reverse=True)]
    if not posts:
        raise ValueError("No se encontraron artículos en docs/blog")

    originals = {p: read(p) for p in PAGES}
    outputs = {p: render(p, originals[p], posts) for p in PAGES}
    for path, content in outputs.items():
        if content == originals[path]:
            continue
        file = ROOT / path
        if staged:
            # Never include unrelated, unstaged edits in the commit.
            blob = git("hash-object", "-w", "--stdin", data=content.encode()).strip()
            git("update-index", "--cacheinfo", "100644", blob, path)
            if not file.exists() or file.read_text(encoding="utf-8") != originals[path]:
                continue
        file.write_bytes(content.encode("utf-8"))
        print("Actualizado", path)


if __name__ == "__main__":
    main("--staged" in sys.argv)

