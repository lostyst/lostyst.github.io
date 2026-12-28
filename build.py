"""posts/<폴더>/post.txt 를 읽어 사이트를 만든다. 실행: python build.py"""
import html, json, re
from pathlib import Path

ROOT = Path(__file__).parent
SITE = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
esc = html.escape

INLINE = re.compile(r"\*\*(?P<b>.+?)\*\*|\[(?P<t>[^\[\]]+)\]\((?P<u>https?://[^\s)]+)\)|(?<!\w)_(?P<i>[^_]+)_(?!\w)")


def inline(s):
    out, pos = "", 0
    for m in INLINE.finditer(s):
        out += esc(s[pos:m.start()], quote=False)
        if m["b"]:
            out += f"<strong>{inline(m['b'])}</strong>"
        elif m["u"]:
            out += f'<a href="{esc(m["u"])}">{inline(m["t"])}</a>'
        else:
            out += f"<em>{inline(m['i'])}</em>"
        pos = m.end()
    return out + esc(s[pos:], quote=False)


def keep_bracket(s):
    """<게임 제목>의 여는 괄호만 줄 끝에 남지 않게 묶는다."""
    return re.sub(r"&lt;(?:<a [^>]*>[^<]{1,20}</a>|[^\s<&]+)", r'<span class="nb">\g<0></span>', s)


def png_size(path):
    data = path.read_bytes()[:24]
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return ""
    w, h = int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    return f' width="{w}" height="{h}"'


def body(text, folder):
    out, box = [], []

    def close_box():
        if box:
            out.append('<div class="box">\n' + "\n".join(box) + "\n</div>")
            box.clear()

    for line in filter(None, map(str.strip, text.splitlines())):
        if line.startswith("> "):
            box.append(f"<p>{keep_bracket(inline(line[2:]))}</p>")
            continue
        close_box()
        img = re.fullmatch(r"!\[(.*)\]\(([^)]+)\)", line)
        if img:
            alt, src = esc(img[1]), esc(img[2])
            size = png_size(folder / img[2])
            out.append(f'<div class="figure" tabindex="0" role="group" aria-label="도표">'
                       f'<img src="{src}" alt="{alt}"{size}></div>')
        elif line.startswith("## "):
            out.append(f"<h2>{inline(line[3:])}</h2>")
        else:
            out.append(f"<p>{keep_bracket(inline(line))}</p>")
    close_box()
    return "\n".join(out)


def page(title, desc, path, kind, content, image="/assets/og.png"):
    url = SITE["url"] + path
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#dfe5e2">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{kind}">
<meta property="og:site_name" content="{esc(SITE['name'])}">
<meta property="og:locale" content="ko_KR">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE['url']}{image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Gowun+Batang:wght@400;700&display=swap">
<link rel="stylesheet" href="/assets/style.css">
</head>
<body>
{content}
</body>
</html>
"""


def when(date):
    y, m, d = map(int, date.split("-"))
    return f'<time datetime="{date}">{y}년 {m}월 {d}일</time>'


def cover(meta, path, slug, lazy=False):
    """세로 2:3 게임 표지. 첫 화면과 글 페이지가 같은 이름을 써서 화면 전환 때 이어진다."""
    if "표지" not in meta:
        return ""
    load = ' loading="lazy"' if lazy else ""
    return (f'<img class="cover" src="{path}{esc(meta["표지"])}" alt="" width="596" height="894"'
            f' style="view-transition-name:cover-{slug}"{load}>')


def main():
    posts = []
    for src in (ROOT / "posts").glob("*/post.txt"):
        head, text = src.read_text(encoding="utf-8-sig").split("\n---\n", 1)
        meta = dict(re.split(r":\s*", line, maxsplit=1) for line in head.splitlines() if line.strip())
        posts.append((meta["날짜"], src.parent, meta, text))
    posts.sort(key=lambda p: (p[0], p[1].name), reverse=True)

    name, items = esc(SITE["name"]), []
    for n, (date, folder, meta, text) in enumerate(posts):
        slug = folder.name
        path = f"/posts/{slug}/"
        title, desc = meta["제목"], meta["설명"]
        image = path + "og.png" if (folder / "og.png").exists() else "/assets/og.png"
        credit = f'<p class="credit">{esc(meta["출처"], quote=False)}</p>\n' if "출처" in meta else ""
        (folder / "index.html").write_text(page(title, desc, path, "article", f"""<article>
<header class="top">
<div class="wrap">
<a class="name" href="/">{name}</a>
<div class="title">
<p class="date">{when(date)}</p>
<h1>{esc(title, quote=False)}</h1>
</div>
</div>
</header>
<div class="wrap read">
{cover(meta, "", slug)}
<div class="body">
{body(text, folder)}
{credit}<p class="back"><a href="/">글 목록</a></p>
</div>
</div>
</article>""", image), encoding="utf-8", newline="\n")
        items.append(f"""<li><a href="{path}">
<div class="title">
{when(date)}
<h2>{esc(title, quote=False)}</h2>
</div>
{cover(meta, path, slug, lazy=n > 0)}
</a></li>""")

    (ROOT / "index.html").write_text(page(SITE["name"], SITE["intro"], "/", "website", f"""<main class="home">
<h1 class="name">{name}</h1>
<ul class="shelf">
{chr(10).join(items)}
</ul>
</main>"""), encoding="utf-8", newline="\n")
    print(f"글 {len(posts)}개로 사이트를 만들었습니다.")


if __name__ == "__main__":
    main()
