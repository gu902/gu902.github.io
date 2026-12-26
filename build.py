#!/usr/bin/env python3
"""Small Life의 모든 것 — 정적 사이트 생성기. 두 섹터: 버리는 법(물건) / 줄이는 법.

content/items/*.md (버리는 법 물건), content/reduce/*.md (줄이는 법 글), content/pages/*.md (소개·방침), content/qa/*.md (묻고 답하기),
data/bulky-waste.yml (전국 대형폐기물 신고처), data/qa.yml (질문 양식 주소), config.yml 을 읽어 dist/ 폴더에 완성된 사이트를 만듭니다.
필요한 것: Python 3.9 이상, PyYAML (pip install pyyaml)
          Pillow 가 있으면 media/ 사진을 알맞은 크기로 줄입니다 (없어도 동작).
사용법: python3 build.py            -> dist/
        python3 build.py 출력폴더
"""
import datetime
import glob
import html
import json
import os
import re
import shutil
import sys

import yaml

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ROOT, "dist")

METHOD_CLASS = {
    "종량제봉투": "m-gen", "재활용": "m-rec", "고철": "m-rec", "대형폐기물": "m-big",
    "불연성 마대": "m-sack", "전용 수거함": "m-box", "음식물": "m-food",
    "무상 방문수거": "m-free", "반납": "m-free",
}

e = html.escape


def read_front(path):
    text = open(path, encoding="utf-8").read()
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", text, re.S)
    if not m:
        raise SystemExit(f"머리말(---)이 없는 파일: {path}")
    fm = yaml.safe_load(m.group(1)) or {}
    fm["body"] = (fm.get("body") or "") + m.group(2)
    return fm


def inline(s):
    """텍스트를 안전하게 바꾸고 **굵게**, [글](https://주소) 만 허용."""
    s = e(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)",
               r'<a href="\2" rel="noopener" target="_blank">\1</a>', s)
    s = re.sub(r"(?<![\"'=])(https://[A-Za-z0-9./?=_&%#:-]+)",
               r'<a href="\1" rel="noopener" target="_blank">\1</a>', s)
    return s


def md(text):
    out, para, lst = [], [], []

    def flush():
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para.clear()
        if lst:
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in lst) + "</ul>")
            lst.clear()

    for line in (text or "").splitlines():
        t = line.strip()
        if not t:
            flush()
        elif t.startswith("## "):
            flush(); out.append(f"<h2>{inline(t[3:])}</h2>")
        elif t.startswith("### "):
            flush(); out.append(f"<h3>{inline(t[4:])}</h3>")
        elif t.startswith("- "):
            if para:
                out.append("<p>" + inline(" ".join(para)) + "</p>"); para.clear()
            lst.append(t[2:])
        else:
            if lst:
                flush()
            para.append(t)
    flush()
    return "\n".join(out)


cfg = yaml.safe_load(open(os.path.join(ROOT, "config.yml"), encoding="utf-8"))
SITE = cfg.get("site_name", "Small Life의 모든 것")
SITE_URL = (cfg.get("site_url") or "").rstrip("/")
ADS = (cfg.get("adsense_client") or "").strip()
CATS = cfg["categories"]
CAT_BY_NAME = {c["name"]: c for c in CATS}
RCATS = cfg.get("reduce_categories") or []
RCAT_BY_NAME = {c["name"]: c for c in RCATS}
TODAY = datetime.date.today().isoformat()

items = []
for f in sorted(glob.glob(os.path.join(ROOT, "content", "items", "*.md"))):
    it = read_front(f)
    if it.get("draft"):
        continue
    it["slug"] = (it.get("slug") or os.path.splitext(os.path.basename(f))[0]).strip()
    if not re.fullmatch(r"[a-z0-9-]+", it["slug"]):
        raise SystemExit(f"slug는 영어 소문자·숫자·하이픈만: {f} -> {it['slug']}")
    if it.get("category") not in CAT_BY_NAME:
        raise SystemExit(f"없는 분류 '{it.get('category')}': {f}")
    for k in ("aliases", "methods", "steps", "cautions", "sources", "step_photos"):
        it[k] = [x for x in (it.get(k) or []) if x]
    it["updated"] = str(it.get("updated") or TODAY)
    it["popular"] = int(it.get("popular") or 0)
    items.append(it)

slugs = [i["slug"] for i in items]
dup = {s for s in slugs if slugs.count(s) > 1}
if dup:
    raise SystemExit(f"같은 slug가 두 번 있습니다: {dup}")

# ---------- 줄이는 법 글 ----------
reduces = []
for f in sorted(glob.glob(os.path.join(ROOT, "content", "reduce", "*.md"))):
    r = read_front(f)
    if r.get("draft"):
        continue
    r["slug"] = str(r.get("slug") or os.path.splitext(os.path.basename(f))[0]).strip()
    if not re.fullmatch(r"[a-z0-9-]+", r["slug"]):
        raise SystemExit(f"줄이는 법 주소용 이름은 영어 소문자·숫자·하이픈만: {f} -> {r['slug']}")
    if r.get("category") not in RCAT_BY_NAME:
        raise SystemExit(f"줄이는 법에 없는 분류 '{r.get('category')}': {f}")
    if not str(r.get("title") or "").strip() or not str(r.get("summary") or "").strip():
        print(f"경고: 제목이나 한 줄 요약이 비어 있어 건너뜀: {f}")
        continue
    for k in ("aliases", "steps", "tips", "sources"):
        r[k] = [x for x in (r.get(k) or []) if x]
    r["items"] = [str(x).strip() for x in (r.get("items") or []) if x and str(x).strip() in slugs]
    r["updated"] = str(r.get("updated") or TODAY)
    r["popular"] = int(r.get("popular") or 0)
    reduces.append(r)
_rs = [r["slug"] for r in reduces]
if len(set(_rs)) != len(_rs):
    raise SystemExit("줄이는 법에 같은 주소용 이름이 두 번 있습니다")
reduces.sort(key=lambda r: (r["updated"], r["slug"]), reverse=True)
REDUCE_BY_ITEM = {}
for r in reduces:
    for sl in r["items"]:
        REDUCE_BY_ITEM.setdefault(sl, []).append(r)

pages = [read_front(f) for f in sorted(glob.glob(os.path.join(ROOT, "content", "pages", "*.md")))]
BULKY = yaml.safe_load(open(os.path.join(ROOT, "data", "bulky-waste.yml"), encoding="utf-8")) or {}
SIDOS = []
for _sd in BULKY.get("sidos") or []:
    if not re.fullmatch(r"[a-z0-9-]+", str(_sd.get("slug") or "")):
        raise SystemExit(f"대형폐기물 시·도 주소용 이름이 이상합니다: {_sd.get('name')}")
    _ds = []
    for _d in _sd.get("districts") or []:
        _link = str(_d.get("link") or "").strip()
        if _link and not re.fullmatch(r"https?://[^\s\"'<>]+", _link):
            print(f"경고: 대형폐기물 주소를 건너뜀 ({_sd['name']} {_d.get('name')}): {_link}")
            _link = ""
        _ok = str(_d.get("check") or "none") in ("page", "search")
        _ds.append({"name": str(_d.get("name") or "").strip(), "how": str(_d.get("how") or "").strip(),
                    "link": _link if _ok else "", "ok": _ok})
    SIDOS.append({"name": _sd["name"], "slug": _sd["slug"], "districts": _ds})
BULKY_CHECKED = str(BULKY.get("checked") or TODAY)


def bulky_href(pre, slug):
    """시·도별 신고처 페이지 주소. 부산은 예전 주소(guides/busan-bulky.html)를 그대로 씁니다."""
    return f"{pre}guides/busan-bulky.html" if slug == "busan" else f"{pre}guides/bulky/{slug}.html"


def bulky_box(pre):
    opts = "".join(f'<option value="{e(sd["slug"])}">{e(sd["name"])}</option>' for sd in SIDOS)
    links = " · ".join(f'<a href="{bulky_href(pre, sd["slug"])}">{e(sd["name"])}</a>' for sd in SIDOS)
    return (f'<section class="box bulky-box"><h2>우리 동네 대형폐기물 신고하는 곳</h2>'
            f'<p>가구, 솜이불, 큰 가전처럼 봉투에 안 들어가는 물건은 사는 시·군·구에 신고하고 버립니다. 사는 곳을 고르면 신고하는 곳을 알려 드려요.</p>'
            f'<div class="bulky-pick" data-pre="{pre}"><select class="b-sido" aria-label="시·도"><option value="">시·도 고르기</option>{opts}</select>'
            f'<select class="b-gu" aria-label="시·군·구" disabled><option value="">시·군·구 고르기</option></select></div>'
            f'<div class="bulky-out" aria-live="polite"></div>'
            f'<p class="small">시·도별 전체 목록: {links}</p>'
            f'<p><a class="more" href="{pre}guides/bulky.html">전국 대형폐기물 신고 안내 보기</a></p></section>')

# ---------- 묻고 답하기 ----------
_qa_cfg_path = os.path.join(ROOT, "data", "qa.yml")
QA_CFG = (yaml.safe_load(open(_qa_cfg_path, encoding="utf-8")) or {}) if os.path.exists(_qa_cfg_path) else {}
FORM_URL = str(QA_CFG.get("form_url") or "").strip()
FORM_OK = re.fullmatch(r"https://(docs\.google\.com/forms/[A-Za-z0-9_/\-]+|forms\.gle/[A-Za-z0-9]+)(\?[A-Za-z0-9=&_.\-]*)?", FORM_URL)
if FORM_URL and not FORM_OK:
    print(f"경고: 질문 양식 주소는 구글 설문지 주소만 씁니다. 건너뜀: {FORM_URL}")
    FORM_URL = ""
FORM_EMBED = ""
_m = re.fullmatch(r"(https://docs\.google\.com/forms/d/e/[A-Za-z0-9_\-]+/viewform)(\?.*)?", FORM_URL)
if _m:
    FORM_EMBED = _m.group(1) + "?embedded=true"

qas = []
for f in sorted(glob.glob(os.path.join(ROOT, "content", "qa", "*.md"))):
    q = read_front(f)
    if q.get("draft"):
        continue
    q["slug"] = str(q.get("slug") or os.path.splitext(os.path.basename(f))[0]).strip()
    if not re.fullmatch(r"[a-z0-9-]+", q["slug"]):
        raise SystemExit(f"묻고 답하기 주소용 이름은 영어 소문자·숫자·하이픈만: {f} -> {q['slug']}")
    if not str(q.get("title") or "").strip() or not str(q.get("answer") or "").strip():
        print(f"경고: 제목이나 답변이 비어 있어 건너뜀: {f}")
        continue
    q["items"] = [str(x).strip() for x in (q.get("items") or []) if x and str(x).strip() in slugs]
    q["answered"] = str(q.get("answered") or q.get("asked") or TODAY)
    q["asked"] = str(q.get("asked") or q["answered"])
    qas.append(q)
qas.sort(key=lambda q: (q["answered"], q["slug"]), reverse=True)
_qs = [q["slug"] for q in qas]
if len(set(_qs)) != len(_qs):
    raise SystemExit("묻고 답하기에 같은 주소용 이름이 두 번 있습니다")
QA_BY_ITEM = {}
for q in qas:
    for sl in q["items"]:
        QA_BY_ITEM.setdefault(sl, []).append(q)


def ad_slot(pre):
    if not ADS:
        return ""
    return ('<div class="ad"><ins class="adsbygoogle" style="display:block" '
            f'data-ad-client="{e(ADS)}" data-ad-format="auto" data-full-width-responsive="true"></ins>'
            '<script>(adsbygoogle=window.adsbygoogle||[]).push({});</script></div>')


import hashlib


def _ver(rel):
    """파일 내용이 바뀌면 주소 끝 ?v= 값이 바뀌어, 방문자 브라우저가 예전 파일을 쓰지 않게 합니다."""
    try:
        return hashlib.sha1(open(os.path.join(ROOT, rel), "rb").read()).hexdigest()[:8]
    except OSError:
        return TODAY.replace("-", "")


ASSET_V = {k: _ver(f"assets/{k}") for k in ("style.css", "app.js")}


def layout(pre, path, title, desc, main, jsonld=None, page_class="", sector=""):
    canon = f"{SITE_URL}/{path}" if SITE_URL else ""
    if canon.endswith("index.html"):
        canon = canon[: -len("index.html")]
    head = [
        '<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        f"<title>{e(title)}</title>",
        f'<meta name="claude:search" content="작고 가볍게 사는 생활 정보 사이트입니다. 버리는 법 섹터는 물건 이름을 검색하면 분리배출, 종량제봉투, 대형폐기물, 폐건전지 수거함 같은 배출 방법을 알려 주고 전국 시·군·구별 대형폐기물 신고처를 모았습니다. 줄이는 법 섹터는 일회용품, 포장, 음식물 쓰레기를 줄이는 방법과 옷장·책상·방 정리하는 법을 공식 안내를 바탕으로 정리합니다.">',
        f'<meta name="description" content="{e(desc)}">',
        f'<meta property="og:type" content="website"><meta property="og:site_name" content="{e(SITE)}">',
        f'<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">',
        '<meta name="theme-color" content="#16325c">',
        f'<link rel="icon" href="{pre}assets/favicon.svg" type="image/svg+xml">',
        '<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/pretendard@1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">',
        f'<link rel="stylesheet" href="{pre}assets/style.css?v={ASSET_V["style.css"]}">',
    ]
    if canon:
        head += [f'<link rel="canonical" href="{e(canon)}">', f'<meta property="og:url" content="{e(canon)}">']
    if cfg.get("google_site_verification"):
        head.append(f'<meta name="google-site-verification" content="{e(cfg["google_site_verification"])}">')
    if cfg.get("naver_site_verification"):
        head.append(f'<meta name="naver-site-verification" content="{e(cfg["naver_site_verification"])}">')
    if ADS:
        head.append(f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={e(ADS)}" crossorigin="anonymous"></script>')
    for j in jsonld or []:
        head.append('<script type="application/ld+json">' + json.dumps(j, ensure_ascii=False).replace("</", "<\\/") + "</script>")
    head.append("</head>")
    on = lambda k: ' on' if sector == k else ''
    nav = (f'<a class="nav-sec{on("dispose")}" href="{pre}dispose.html">버리는 법</a>'
           f'<a class="nav-sec{on("reduce")}" href="{pre}reduce.html">줄이는 법</a>'
           f'<a class="nav-qa" href="{pre}qa.html">묻고 답하기</a>')
    if sector == "reduce":
        nav += "".join(f'<a href="{pre}reduce/category/{c["slug"]}.html">{e(c["name"])}</a>' for c in RCATS)
    elif sector == "dispose":
        nav += "".join(f'<a href="{pre}category/{c["slug"]}.html">{e(c["name"])}</a>' for c in CATS)
    body = f"""<body class="{page_class}">
<header class="top"><div class="wrap top-in">
<a class="logo" href="{pre}index.html"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M26 5C13 5 6 11 6 20c0 2.2.6 4.3 1.6 6.1L5 28.7 6.3 30l2.6-2.6C10.7 28.4 12.8 29 15 29c8 0 12-7 11-24zM9.6 26.2C12 20 16 15.5 21 12.5c-4 3.6-7 8-9 13.3a10 10 0 0 1-2.4.4z"/></svg>{e(SITE)}</a>
<form class="search mini" role="search" data-pre="{pre}"><input type="search" placeholder="검색 (예: 이불, 택배 상자)" aria-label="사이트 검색" autocomplete="off"><ul class="results" hidden></ul></form>
</div><nav class="cats wrap scroll" aria-label="분류">{nav}</nav></header>
<main>{main}</main>
<footer class="foot"><div class="wrap">
<p><strong>{e(SITE)}</strong> · 버리는 법과 줄이는 법을 환경부·지자체 공식 안내를 바탕으로 정리했습니다. 배출 기준은 구·군 조례에 따라 다를 수 있으니 사는 곳 구·군청에 한 번 더 확인하세요.</p>
<p><a href="{pre}dispose.html">버리는 법</a> · <a href="{pre}reduce.html">줄이는 법</a> · <a href="{pre}about.html">사이트 소개</a> · <a href="{pre}qa.html">묻고 답하기</a> · <a href="{pre}privacy.html">개인정보처리방침</a> · <a href="{pre}guides/bulky.html">전국 대형폐기물 신고처</a></p>
</div></footer>
<script src="{pre}assets/search-index.js"></script><script src="{pre}assets/bulky-data.js"></script><script src="{pre}assets/app.js?v={ASSET_V["app.js"]}"></script>
</body></html>"""
    return "\n".join(head) + body


def write(path, content):
    full = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w", encoding="utf-8").write(content)


PHOTO_RE = re.compile(r"/?media/[A-Za-z0-9._/\-]+\.(?:jpe?g|png|webp|gif)", re.I)


def step_figure(it, n):
    """n번째 단계 그림. 순서: 편집 화면의 단계 사진(step_photos) > media/steps/{slug}_{n}.jpg·png > 기본 일러스트."""
    for p in it["step_photos"]:
        try:
            num = int(p.get("step") or 0)
        except (TypeError, ValueError):
            continue
        src = str(p.get("photo") or "").strip()
        if num != n or not src:
            continue
        if ".." in src or not PHOTO_RE.fullmatch(src):
            print(f"경고: 사진 주소를 건너뜀 ({it['slug']} {n}단계): {src}")
            continue
        alt = str(p.get("alt") or "")
        return (f'<figure class="step-fig photo"><img src="../{e(src.lstrip("/"))}" alt="{e(alt)}" '
                f'loading="lazy" decoding="async"></figure>')
    for ext in ("jpg", "jpeg", "png", "webp"):
        auto = f"media/steps/{it['slug']}_{n}.{ext}"
        if os.path.exists(os.path.join(ROOT, auto)):
            return (f'<figure class="step-fig photo"><img src="../{auto}" alt="" '
                    f'loading="lazy" decoding="async"></figure>')
    ill = f"assets/steps/{it['slug']}-{n}.svg"
    if os.path.exists(os.path.join(ROOT, ill)):
        return (f'<figure class="step-fig ill"><img src="../{ill}" alt="" width="240" height="160" '
                f'loading="lazy" decoding="async"></figure>')
    return ""


def steps_html(it):
    out = []
    for n, s in enumerate(it["steps"], 1):
        fig = step_figure(it, n)
        if fig:
            out.append(f'<li class="has-fig">{fig}<div class="step-t">{inline(s)}</div></li>')
        else:
            out.append(f"<li>{inline(s)}</li>")
    return "".join(out)


def copy_media():
    """media/ (편집 화면에서 올린 사진)을 dist/media 로. 큰 사진은 긴 변 1200px로 줄입니다."""
    src_root = os.path.join(ROOT, "media")
    if not os.path.isdir(src_root):
        return
    try:
        from PIL import Image, ImageOps
    except ImportError:
        Image = None
    for dirpath, _, files in os.walk(src_root):
        for fn in files:
            src = os.path.join(dirpath, fn)
            dst = os.path.join(OUT, "media", os.path.relpath(src, src_root))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            ext = fn.lower().rsplit(".", 1)[-1]
            if Image and ext in ("jpg", "jpeg", "png", "webp"):
                try:
                    im = ImageOps.exif_transpose(Image.open(src))
                    im.thumbnail((1200, 1200))
                    if ext in ("jpg", "jpeg"):
                        im.convert("RGB").save(dst, quality=82, optimize=True, progressive=True)
                    else:
                        im.save(dst, optimize=True)
                    continue
                except Exception as ex:  # 읽을 수 없는 파일은 그대로 복사
                    print(f"경고: 사진 줄이기 실패, 그대로 복사: {fn} ({ex})")
            shutil.copy2(src, dst)


def badges(methods):
    return "".join(f'<span class="badge {METHOD_CLASS.get(m, "m-gen")}">{e(m)}</span>' for m in methods)


def card(it, pre):
    fire = '<span class="badge m-fire">화재 주의</span>' if it.get("fire") else ""
    return (f'<a class="card" href="{pre}items/{it["slug"]}.html"><span class="card-t">{e(it["title"])}</span>'
            f'<span class="card-b">{badges(it["methods"][:2])}{fire}</span>'
            f'<span class="card-a">{e(it["answer"])}</span></a>')


def rcard(r, pre):
    cat = RCAT_BY_NAME[r["category"]]
    return (f'<a class="card r-card" href="{pre}reduce/{r["slug"]}.html"><span class="card-t">{e(r["title"])}</span>'
            f'<span class="card-b"><span class="badge m-red">{e(cat["name"])}</span></span>'
            f'<span class="card-a">{e(r["summary"])}</span></a>')


def qa_card(q, pre):
    plain = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", str(q["answer"]))
    plain = re.sub(r"[*#>`-]+", " ", plain)
    plain = re.sub(r"\s+", " ", plain).strip()
    return (f'<a class="card qa-card" href="{pre}qa/{q["slug"]}.html"><span class="qa-q">Q</span>'
            f'<span class="card-t">{e(q["title"])}</span>'
            f'<span class="card-a">{e(plain[:120])}</span><span class="small">{e(q["answered"])} 답변</span></a>')


def ask_box(pre):
    return (f'<section class="box ask-box"><h2>찾는 내용이 없나요?</h2><p>버리는 방법이나 줄이는 방법이 궁금한 것을 남겨 주시면 '
            f'공식 안내를 찾아 답을 올려 드립니다.</p><p><a class="btn" href="{pre}qa.html#ask">질문 남기기</a></p></section>')


if os.path.isdir(OUT):
    shutil.rmtree(OUT)
os.makedirs(OUT)
shutil.copytree(os.path.join(ROOT, "assets"), os.path.join(OUT, "assets"))
copy_media()

# ---------- 검색 색인 ----------
index = [{"t": i["title"], "s": i["slug"], "u": f"items/{i['slug']}.html", "k": "버리는 법", "a": i["aliases"],
          "c": i["category"], "m": i["methods"][:2], "p": i["popular"]} for i in items]
index += [{"t": r["title"], "s": r["slug"], "u": f"reduce/{r['slug']}.html", "k": "줄이는 법", "a": r["aliases"],
           "c": r["category"], "m": [r["category"]], "p": r["popular"]} for r in reduces]
write("assets/search-index.js", "window.SEARCH_INDEX=" + json.dumps(index, ensure_ascii=False) + ";")

by_pop = sorted(items, key=lambda i: (-i["popular"], i["title"]))
sitemap = []

# ---------- 물건 페이지 ----------
for it in items:
    pre = "../"
    cat = CAT_BY_NAME[it["category"]]
    steps = steps_html(it)
    cautions = "".join(f"<li>{inline(s)}</li>" for s in it["cautions"])
    srcs = "".join(
        f'<li><a href="{e(s["url"])}" rel="noopener" target="_blank">{e(s["name"])}</a></li>' if s.get("url")
        else f"<li>{e(s.get('name', ''))}</li>" for s in it["sources"])
    region = ""
    if it.get("region_note"):
        region = f'<section class="box region"><h2>부산에서는</h2><p>{inline(it.get("region_note") or "")}</p></section>'
    if "대형폐기물" in it["methods"]:
        region += ('<section class="box region"><h2>신고는 사는 시·군·구에</h2><p>대형폐기물은 사는 시·군·구에 신고하고 수수료를 낸 뒤 내놓습니다. '
                   '신고하는 곳은 지역마다 다릅니다.</p><p><a class="more" href="../guides/bulky.html">전국 시·군·구별 대형폐기물 신고하는 곳 보기</a></p></section>')
    related = [x for x in items if x["category"] == it["category"] and x["slug"] != it["slug"]][:6]
    rel_html = "".join(card(x, pre) for x in related)
    fire = ('<p class="fire-note">잘못 버리면 수거차나 선별장에서 불이 날 수 있는 물건입니다.</p>'
            if it.get("fire") else "")
    body_html = md(it.get("body", ""))
    item_qas = QA_BY_ITEM.get(it["slug"], [])
    item_rs = REDUCE_BY_ITEM.get(it["slug"], [])
    red_sec = ""
    if item_rs:
        red_sec = ('<section class="box reduce-rel"><h2>버리기 전에, 줄여 볼까요</h2><ul>'
                   + "".join(f'<li><a href="../reduce/{r["slug"]}.html">{e(r["title"])}</a></li>' for r in item_rs[:6])
                   + '</ul></section>')
    qa_sec = ""
    if item_qas:
        qa_sec = ('<section class="box qa-rel"><h2>이 물건에 대한 질문</h2><ul>'
                  + "".join(f'<li><a href="../qa/{q["slug"]}.html">{e(q["title"])}</a></li>' for q in item_qas[:8])
                  + '</ul></section>')
    main = f"""
<section class="hero item-hero"><div class="wrap">
<p class="crumb"><a href="../index.html">처음</a> › <a href="../dispose.html">버리는 법</a> › <a href="../category/{cat['slug']}.html">{e(cat['name'])}</a></p>
<h1>{e(it['title'])} 버리는 법</h1>
<div class="answer"><div class="badges">{badges(it['methods'])}</div><p>{inline(it['answer'])}</p></div>
{fire}
</div></section>
<div class="wrap item-body">
<section class="box"><h2>이렇게 버리세요</h2><ol class="steps">{steps}</ol></section>
{f'<section class="box warn"><h2>주의할 점</h2><ul>{cautions}</ul></section>' if cautions else ''}
{region}
{ad_slot(pre)}
{f'<section class="box prose">{body_html}</section>' if body_html.strip() else ''}
<section class="box src"><h2>근거로 삼은 안내</h2><ul>{srcs}</ul>
<p class="small">정리한 날 {e(it['updated'])}. 배출 기준은 구·군 조례에 따라 다를 수 있습니다. 사는 곳 구·군청이나 행정복지센터에 한 번 더 확인하세요.</p></section>
{red_sec}
{qa_sec}
<p class="ask-line">더 궁금한 점이 있으면 <a href="../qa.html#ask">묻고 답하기</a>에 남겨 주세요.</p>
{f'<section class="related"><h2>{e(cat["name"])} 다른 물건</h2><div class="grid">{rel_html}</div></section>' if rel_html else ''}
</div>"""
    title = f"{it['title']} 버리는 법 | {SITE}"
    desc = it["answer"][:150]
    url = f"{SITE_URL}/items/{it['slug']}.html" if SITE_URL else ""
    faq = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{
        "@type": "Question", "name": f"{it['title']}는 어떻게 버리나요?",
        "acceptedAnswer": {"@type": "Answer", "text": it["answer"] + " " + " ".join(it["steps"])}}]}
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": SITE, **({"item": SITE_URL + "/"} if SITE_URL else {})},
        {"@type": "ListItem", "position": 2, "name": "버리는 법", **({"item": f"{SITE_URL}/dispose.html"} if SITE_URL else {})},
        {"@type": "ListItem", "position": 3, "name": cat["name"], **({"item": f"{SITE_URL}/category/{cat['slug']}.html"} if SITE_URL else {})},
        {"@type": "ListItem", "position": 4, "name": it["title"], **({"item": url} if url else {})}]}
    write(f"items/{it['slug']}.html", layout(pre, f"items/{it['slug']}.html", title, desc, main, [faq, crumbs], "page-item", "dispose"))
    sitemap.append((f"items/{it['slug']}.html", it["updated"]))

# ---------- 분류 페이지 ----------
for c in CATS:
    pre = "../"
    lst = sorted([i for i in items if i["category"] == c["name"]], key=lambda i: (-i["popular"], i["title"]))
    cards = "".join(card(i, pre) for i in lst) or '<p class="empty">아직 등록된 물건이 없습니다.</p>'
    main = f"""<section class="hero cat-hero"><div class="wrap">
<p class="crumb"><a href="../index.html">처음</a> › <a href="../dispose.html">버리는 법</a></p><h1>{e(c['name'])}</h1><p class="lead">{e(c['desc'])} · {len(lst)}개</p></div></section>
<div class="wrap"><div class="grid">{cards}</div>{ad_slot(pre)}</div>"""
    write(f"category/{c['slug']}.html", layout(pre, f"category/{c['slug']}.html", f"{c['name']} 버리는 법 모음 | {SITE}",
                                                f"{c['name']}({c['desc']}) 버리는 법을 물건별로 정리했습니다.", main, None, "page-cat", "dispose"))
    sitemap.append((f"category/{c['slug']}.html", TODAY))

# ---------- 전국 대형폐기물 신고처 ----------
write("assets/bulky-data.js", "window.BULKY_DATA=" + json.dumps(
    [{"n": sd["name"], "s": sd["slug"], "d": [{"n": d["name"], "h": d["how"], "l": d["link"], "o": d["ok"]} for d in sd["districts"]]}
     for sd in SIDOS], ensure_ascii=False) + ";")

BULKY_STEPS = """<section class="box"><h2>신고 순서</h2><ol class="steps">
<li>아래 표에서 사는 시·군·구의 신고처로 들어갑니다. 인터넷이 어려우면 읍·면·동 행정복지센터에서도 신고할 수 있습니다.</li>
<li>품목과 크기를 고르고 수수료를 냅니다.</li>
<li>받은 필증을 붙이거나 신고번호를 적어 정해진 날, 정해진 곳에 내놓습니다.</li></ol></section>"""
BULKY_FREE = """<section class="box warn"><h2>돈 안 들이고 버리는 방법</h2><ul>
<li>냉장고·세탁기·TV·에어컨 같은 큰 가전은 신고하지 말고 <a href="{pre}items/large-appliance.html">폐가전 무상방문수거</a>를 이용하면 무료입니다.</li>
<li>상태 좋은 가구는 중고 거래나 재활용센터로 보내면 수수료가 들지 않습니다.</li></ul></section>"""


def bulky_rows(sd):
    out = []
    for d in sd["districts"]:
        if d["ok"]:
            go = (f'<a href="{e(d["link"])}" rel="noopener" target="_blank">바로가기</a>' if d["link"] else "")
            out.append(f'<tr><td>{e(d["name"])}</td><td>{e(d["how"])}</td><td>{go}</td></tr>')
        else:
            out.append(f'<tr class="b-none"><td>{e(d["name"])}</td><td>확인 중입니다. {e(d["name"])} 누리집에서 "대형폐기물"을 찾거나 행정복지센터에 물어보세요.</td><td></td></tr>')
    return "".join(out)


total_d = sum(len(sd["districts"]) for sd in SIDOS)
ok_d = sum(1 for sd in SIDOS for d in sd["districts"] if d["ok"])
for sd in SIDOS:
    pre = "../" if sd["slug"] == "busan" else "../../"
    path = "guides/busan-bulky.html" if sd["slug"] == "busan" else f"guides/bulky/{sd['slug']}.html"
    n = len(sd["districts"])
    main = f"""<section class="hero cat-hero"><div class="wrap"><p class="crumb"><a href="{pre}index.html">처음</a> › <a href="{pre}dispose.html">버리는 법</a> › <a href="{pre}guides/bulky.html">전국 대형폐기물 신고</a></p>
<h1>{e(sd['name'])} 대형폐기물 신고하는 곳</h1><p class="lead">가구, 솜이불, 소화기처럼 봉투에 안 들어가는 물건은 사는 시·군·구에 신고하고 수수료를 낸 뒤 내놓습니다. {e(sd['name'])} {n}개 시·군·구를 정리했습니다.</p></div></section>
<div class="wrap item-body">
{BULKY_STEPS}
<section class="box"><h2>시·군·구별 신고하는 곳</h2><table class="stack"><thead><tr><th>시·군·구</th><th>신고 방법</th><th>주소</th></tr></thead><tbody>{bulky_rows(sd)}</tbody></table>
<p class="small">각 시·군·구 공식 누리집과, 공식 누리집이 안내하는 신고 서비스를 바탕으로 {e(BULKY_CHECKED)}에 정리했습니다. 신고 방법은 바뀔 수 있으니 시·군·구청에 한 번 더 확인하세요.</p></section>
{BULKY_FREE.replace("{pre}", pre)}
{ad_slot(pre)}
<p class="ask-line"><a href="{pre}guides/bulky.html">다른 시·도 보기</a></p>
</div>"""
    write(path, layout(pre, path, f"{sd['name']} 대형폐기물 신고 방법 (시·군·구별) | {SITE}",
                       f"{sd['name']} {n}개 시·군·구의 대형폐기물 신고하는 곳과 순서를 한눈에 정리했습니다.", main, None, "page-guide", "dispose"))
    sitemap.append((path, BULKY_CHECKED))

pre = "../"
sido_tiles = "".join(
    f'<a class="tile" href="{bulky_href(pre, sd["slug"])}"><strong>{e(sd["name"])}</strong><em>{len(sd["districts"])}개 시·군·구</em></a>'
    for sd in SIDOS)
main = f"""<section class="hero cat-hero"><div class="wrap"><p class="crumb"><a href="../index.html">처음</a> › <a href="../dispose.html">버리는 법</a> › <a href="../category/large.html">가구·대형</a></p>
<h1>전국 대형폐기물 신고하는 곳</h1><p class="lead">대형폐기물은 사는 시·군·구마다 신고하는 곳이 다릅니다. 전국 시·군·구 {total_d}곳(세종시, 제주 행정시 포함) 가운데 {ok_d}곳을 공식 누리집으로 확인해 정리했습니다.</p></div></section>
<div class="wrap item-body">
{bulky_box(pre)}
{BULKY_STEPS}
<section class="related"><h2>시·도별 목록</h2><div class="tiles flat">{sido_tiles}</div></section>
{BULKY_FREE.replace("{pre}", pre)}
<p class="small">"확인 중"으로 적힌 곳은 아직 공식 안내를 찾지 못한 곳입니다. 확인되는 대로 채워 넣겠습니다. {e(BULKY_CHECKED)} 정리.</p>
{ad_slot(pre)}
</div>"""
write("guides/bulky.html", layout(pre, "guides/bulky.html", f"전국 대형폐기물 신고 방법 (시·도 구·군별) | {SITE}",
                                  f"전국 시·도 시·군·구별 대형폐기물 신고하는 곳을 한눈에 정리했습니다. 사는 곳을 고르면 신고처가 나옵니다.",
                                  main, None, "page-guide", "dispose"))
sitemap.append(("guides/bulky.html", BULKY_CHECKED))

# ---------- 소개·방침 ----------
for p in pages:
    body = md(p["body"])
    if p.get("slug") == "about" and cfg.get("contact_email"):
        body += f'<h2>연락처</h2><p>{e(cfg["contact_email"])}</p>'
    main = f'<section class="hero cat-hero"><div class="wrap"><h1>{e(p["title"])}</h1></div></section><div class="wrap item-body"><section class="box prose">{body}</section></div>'
    write(f"{p['slug']}.html", layout("", f"{p['slug']}.html", f"{p['title']} | {SITE}", p.get("description", ""), main, None, "page-plain"))
    sitemap.append((f"{p['slug']}.html", TODAY))

# ---------- 묻고 답하기 페이지 ----------
intro = md(str(QA_CFG.get("intro") or "버리는 방법이나 줄이는 방법이 궁금한 것을 적어 주세요. 공식 안내를 찾아 확인한 뒤 이 페이지에 답을 올려 드립니다. 이름, 전화번호, 집 주소 같은 개인정보는 적지 마세요."))
if FORM_EMBED:
    form_html = (f'<div class="qa-form"><iframe src="{e(FORM_EMBED)}" title="질문 남기기" loading="lazy">불러오는 중…</iframe></div>'
                 f'<p class="small">양식이 잘 안 보이면 <a href="{e(FORM_URL)}" rel="noopener" target="_blank">새 창에서 질문하기</a>를 눌러 주세요.</p>')
elif FORM_URL:
    form_html = f'<p><a class="btn" href="{e(FORM_URL)}" rel="noopener" target="_blank">질문 남기러 가기</a></p>'
else:
    form_html = '<p class="small">질문 받기를 준비하고 있습니다. 곧 열어 둘게요.</p>'
qa_cards = "".join(qa_card(q, "") for q in qas) or '<p class="empty">아직 올라온 답변이 없습니다. 첫 질문을 남겨 주세요.</p>'
main = f"""<section class="hero cat-hero"><div class="wrap"><p class="crumb"><a href="index.html">처음</a></p>
<h1>묻고 답하기</h1><p class="lead">사이트에 없는 내용이나 헷갈리는 점을 물어보세요. 공식 안내를 찾아 답을 올려 드립니다.</p></div></section>
<div class="wrap item-body">
<section class="box" id="ask"><h2>질문 남기기</h2>{intro}{form_html}
<p class="small">답변은 보통 하루 이틀 안에 이 페이지에 올라갑니다. 같은 질문이 여러 번 오면 하나로 묶어 답합니다. 광고나 사이트 주제와 맞지 않는 글에는 답하지 않습니다.</p></section>
{ad_slot("")}
<section class="related"><h2>답변 모음</h2><div class="grid qa-grid">{qa_cards}</div></section>
</div>"""
write("qa.html", layout("", "qa.html", f"묻고 답하기 | {SITE}",
                        "버리는 방법이나 줄이는 방법이 궁금한 것을 물어보면 공식 안내를 찾아 답해 드립니다. 지금까지 받은 질문과 답변 모음.", main, None, "page-qa"))
sitemap.append(("qa.html", qas[0]["answered"] if qas else TODAY))

for q in qas:
    pre = "../"
    rel = [i for i in items if i["slug"] in q["items"]]
    rel_html = "".join(card(i, pre) for i in rel)
    region = f'<p class="small">지역: {e(str(q["region"]))}</p>' if q.get("region") else ""
    question = str(q.get("question") or q["title"])
    main = f"""<section class="hero cat-hero"><div class="wrap"><p class="crumb"><a href="../index.html">처음</a> › <a href="../qa.html">묻고 답하기</a></p>
<h1>{e(q['title'])}</h1></div></section>
<div class="wrap item-body">
<section class="box qa-ask"><h2><span class="qa-q">Q</span> 받은 질문</h2><p>{inline(question)}</p>{region}<p class="small">{e(q['asked'])} 질문</p></section>
<section class="box qa-ans"><h2><span class="qa-a">A</span> 답변</h2>{md(str(q['answer']))}
<p class="small">{e(q['answered'])} 답변. 배출 기준은 구·군 조례에 따라 다를 수 있습니다. 사는 곳 구·군청이나 행정복지센터에 한 번 더 확인하세요.</p></section>
{ad_slot(pre)}
{f'<section class="related"><h2>관련 물건</h2><div class="grid">{rel_html}</div></section>' if rel_html else ''}
<p class="ask-line"><a href="../qa.html">다른 질문 보기</a> · <a href="../qa.html#ask">질문 남기기</a></p>
</div>"""
    faq = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{
        "@type": "Question", "name": q["title"],
        "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"\s+", " ", str(q["answer"])).strip()}}]}
    desc = re.sub(r"\s+", " ", str(q["answer"])).strip()[:150]
    write(f"qa/{q['slug']}.html", layout(pre, f"qa/{q['slug']}.html", f"{q['title']} | {SITE}", desc, main, [faq], "page-qa"))
    sitemap.append((f"qa/{q['slug']}.html", q["answered"]))

# ---------- 줄이는 법 글 페이지 ----------
for r in reduces:
    pre = "../"
    cat = RCAT_BY_NAME[r["category"]]
    steps = "".join(f"<li>{inline(x)}</li>" for x in r["steps"])
    tips = "".join(f"<li>{inline(x)}</li>" for x in r["tips"])
    srcs = "".join(
        f'<li><a href="{e(s["url"])}" rel="noopener" target="_blank">{e(s["name"])}</a></li>' if s.get("url")
        else f"<li>{e(s.get('name', ''))}</li>" for s in r["sources"])
    why = md(str(r.get("why") or ""))
    body_html = md(r.get("body", ""))
    rel_items = [i for i in items if i["slug"] in r["items"]]
    rel_items_html = "".join(card(i, pre) for i in rel_items)
    others = [x for x in reduces if x["category"] == r["category"] and x["slug"] != r["slug"]][:6]
    others_html = "".join(rcard(x, pre) for x in others)
    main = f"""
<section class="hero item-hero reduce-hero"><div class="wrap">
<p class="crumb"><a href="../index.html">처음</a> › <a href="../reduce.html">줄이는 법</a> › <a href="category/{cat['slug']}.html">{e(cat['name'])}</a></p>
<h1>{e(r['title'])}</h1>
<div class="answer"><div class="badges"><span class="badge m-red">{e(cat['name'])}</span></div><p>{inline(r['summary'])}</p></div>
</div></section>
<div class="wrap item-body">
{f'<section class="box prose"><h2>왜 줄이면 좋을까요</h2>{why}</section>' if why.strip() else ''}
{f'<section class="box"><h2>이렇게 줄여요</h2><ol class="steps">{steps}</ol></section>' if steps else ''}
{f'<section class="box tip"><h2>알아 두면 좋은 점</h2><ul>{tips}</ul></section>' if tips else ''}
{ad_slot(pre)}
{f'<section class="box prose">{body_html}</section>' if body_html.strip() else ''}
{f'<section class="related"><h2>다 쓴 뒤에는 이렇게 버리세요</h2><div class="grid">{rel_items_html}</div></section>' if rel_items_html else ''}
<section class="box src"><h2>근거로 삼은 안내</h2><ul>{srcs}</ul>
<p class="small">정리한 날 {e(r['updated'])}. 제도와 기준은 바뀔 수 있으니 안내문 원문을 한 번 더 확인하세요.</p></section>
<p class="ask-line">더 궁금한 점이 있으면 <a href="../qa.html#ask">묻고 답하기</a>에 남겨 주세요.</p>
{f'<section class="related"><h2>{e(cat["name"])} 다른 글</h2><div class="grid">{others_html}</div></section>' if others_html else ''}
</div>"""
    url = f"{SITE_URL}/reduce/{r['slug']}.html" if SITE_URL else ""
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": SITE, **({"item": SITE_URL + "/"} if SITE_URL else {})},
        {"@type": "ListItem", "position": 2, "name": "줄이는 법", **({"item": f"{SITE_URL}/reduce.html"} if SITE_URL else {})},
        {"@type": "ListItem", "position": 3, "name": cat["name"], **({"item": f"{SITE_URL}/reduce/category/{cat['slug']}.html"} if SITE_URL else {})},
        {"@type": "ListItem", "position": 4, "name": r["title"], **({"item": url} if url else {})}]}
    art = {"@context": "https://schema.org", "@type": "Article", "headline": r["title"], "description": r["summary"][:150],
           "dateModified": r["updated"], **({"mainEntityOfPage": url} if url else {})}
    write(f"reduce/{r['slug']}.html", layout(pre, f"reduce/{r['slug']}.html", f"{r['title']} | {SITE}",
                                             r["summary"][:150], main, [art, crumbs], "page-item page-reduce", "reduce"))
    sitemap.append((f"reduce/{r['slug']}.html", r["updated"]))

# ---------- 줄이는 법 분류 페이지 ----------
for c in RCATS:
    pre = "../../"
    lst = [r for r in reduces if r["category"] == c["name"]]
    cards = "".join(rcard(r, pre) for r in lst) or '<p class="empty">이 분류의 글을 준비하고 있습니다.</p>'
    main = f"""<section class="hero cat-hero reduce-hero"><div class="wrap">
<p class="crumb"><a href="../../index.html">처음</a> › <a href="../../reduce.html">줄이는 법</a></p><h1>{e(c['name'])}</h1><p class="lead">{e(c['desc'])} · {len(lst)}개</p></div></section>
<div class="wrap"><div class="grid">{cards}</div>{ad_slot(pre)}</div>"""
    write(f"reduce/category/{c['slug']}.html", layout(pre, f"reduce/category/{c['slug']}.html", f"줄이는 법: {c['name']} | {SITE}",
                                                       f"줄이는 법 {c['name']}({c['desc']}) 글을 모았습니다.", main, None, "page-cat", "reduce"))
    if lst:
        sitemap.append((f"reduce/category/{c['slug']}.html", max(r["updated"] for r in lst)))

# ---------- 줄이는 법 섹터 첫 화면 ----------
pre = ""
rtiles = "".join(
    f'<a class="tile r-tile" href="reduce/category/{c["slug"]}.html"><strong>{e(c["name"])}</strong><span>{e(c["desc"])}</span>'
    f'<em>{sum(1 for r in reduces if r["category"] == c["name"])}개</em></a>' for c in RCATS)
rcards = "".join(rcard(r, pre) for r in reduces) or '<p class="empty">줄이는 법 첫 글을 준비하고 있습니다. 곧 올라옵니다.</p>'
main = f"""<section class="hero home-hero reduce-hero"><div class="wrap">
<p class="crumb"><a href="index.html">처음</a></p>
<h1>덜 쓰고, 덜 버리기</h1>
<p class="lead">일회용품, 포장, 음식물 쓰레기부터 옷장·책상·방 정리까지. 버리기 전에 처음부터 덜 쓰고 비우는 방법을 공식 안내를 바탕으로 정리합니다.</p>
<form class="search big" role="search" data-pre=""><input type="search" placeholder="예: 텀블러, 음식물, 옷장 정리" aria-label="사이트 검색" autocomplete="off"><button type="submit">찾기</button><ul class="results" hidden></ul></form>
</div></section>
<div class="wrap">
<section class="tiles">{rtiles}</section>
{ad_slot(pre)}
<section class="related"><h2>줄이는 법 글</h2><div class="grid">{rcards}</div></section>
{ask_box(pre)}
</div>"""
write("reduce.html", layout(pre, "reduce.html", f"줄이는 법 | {SITE}",
                            "일회용품, 포장, 음식물 쓰레기를 줄이는 방법과 옷장·책상·방 정리하는 법을 공식 안내를 바탕으로 정리했습니다.",
                            main, None, "page-home page-sector", "reduce"))
sitemap.append(("reduce.html", reduces[0]["updated"] if reduces else TODAY))

# ---------- 버리는 법 섹터 첫 화면 ----------
pre = ""
popular = "".join(f'<a class="chip" href="items/{i["slug"]}.html">{e(i["title"])}</a>' for i in by_pop[:12])
cat_tiles = "".join(
    f'<a class="tile t-{c["slug"]}" href="category/{c["slug"]}.html"><strong>{e(c["name"])}</strong><span>{e(c["desc"])}</span>'
    f'<em>{sum(1 for i in items if i["category"] == c["name"])}개</em></a>' for c in CATS)
fire_cards = "".join(card(i, pre) for i in items if i.get("fire"))
main = f"""<section class="hero home-hero"><div class="wrap">
<p class="crumb"><a href="index.html">처음</a></p>
<h1>이건 어떻게 버리지?</h1>
<p class="lead">물건 이름만 쓰면 버리는 방법이 바로 나옵니다. 지금 {len(items)}개 물건을 정리해 두었습니다.</p>
<form class="search big" role="search" data-pre=""><input type="search" placeholder="예: 이불, 보조배터리, 프라이팬, ㅂㅈㅂㅌㄹ" aria-label="물건 이름 검색" autocomplete="off" autofocus><button type="submit">찾기</button><ul class="results" hidden></ul></form>
<div class="chips"><span>많이 찾는 물건</span>{popular}</div>
</div></section>
<div class="wrap">
<section class="tiles">{cat_tiles}</section>
{ad_slot(pre)}
<section class="related fire-sec"><h2>잘못 버리면 불나는 물건</h2><p class="lead2">배터리와 가스가 든 물건은 수거차와 선별장에서 눌리면 불이 납니다. 버리기 전에 꼭 확인하세요.</p><div class="grid">{fire_cards}</div></section>
{ask_box(pre)}
{bulky_box(pre)}
</div>"""
write("dispose.html", layout(pre, "dispose.html", f"버리는 법 | 물건별 분리배출·버리는 방법 | {SITE}",
                             f"이불, 보조배터리, 프라이팬, 깨진 유리, 폐의약품까지. 물건 {len(items)}개를 어떻게 버리는지 공식 안내를 바탕으로 정리했습니다.",
                             main, None, "page-home page-sector", "dispose"))
sitemap.append(("dispose.html", TODAY))

# ---------- 사이트 첫 화면 ----------
pre = ""
mixed = sorted([("items", i) for i in items] + [("reduce", r) for r in reduces],
               key=lambda x: (-x[1]["popular"], x[1]["title"]))
chips = "".join(f'<a class="chip" href="{k}/{x["slug"]}.html">{e(x["title"])}</a>' for k, x in mixed[:12])
dtiles = "".join(
    f'<a class="tile t-{c["slug"]}" href="category/{c["slug"]}.html"><strong>{e(c["name"])}</strong><span>{e(c["desc"])}</span>'
    f'<em>{sum(1 for i in items if i["category"] == c["name"])}개</em></a>' for c in CATS)
r_new = "".join(rcard(r, pre) for r in reduces[:6])
r_count = f"{len(reduces)}개 글" if reduces else "첫 글 준비 중"
HERO = cfg.get("hero") or {}
_hs = str(HERO.get("style") or "none").strip()
_hi = str(HERO.get("image") or "").strip()
if _hi and not (re.fullmatch(r"assets/[A-Za-z0-9._/-]+\.(svg|png|jpe?g|webp)", _hi) or re.fullmatch(r"https://images\.unsplash\.com/[A-Za-z0-9._/?=&%-]+", _hi)):
    print(f"경고: 첫 화면 배경 주소를 건너뜀: {_hi}")
    _hi = ""
hero_cls, hero_style, hero_art, hero_credit = "", "", "", ""
if _hs == "illustration" and _hi:
    hero_cls = " hero-ill"
    hero_art = f'<img class="hero-art" src="{e(_hi)}" alt="" width="1200" height="640" decoding="async">'
elif _hs == "photo" and _hi:
    hero_cls = " hero-photo"
    hero_style = (' style="background-image:linear-gradient(90deg,rgba(12,26,46,.78),rgba(12,26,46,.4)),'
                  f'url(\'{e(_hi)}\');background-size:cover;background-position:center;background-repeat:no-repeat"')
_cn, _cu = str(HERO.get("credit") or "").strip(), str(HERO.get("credit_url") or "").strip()
if hero_cls and _cn:
    hero_credit = (f'<p class="hero-credit"><a href="{e(_cu)}" rel="noopener" target="_blank">{e(_cn)}</a></p>'
                   if re.fullmatch(r"https://[^\s\"'<>]+", _cu) else f'<p class="hero-credit">{e(_cn)}</p>')
main = f"""<section class="hero home-hero hub-hero{hero_cls}"{hero_style}>{hero_art}<div class="wrap">
<h1>{e(SITE)}</h1>
<p class="lead">{e(cfg.get("tagline", ""))}</p>
<form class="search big" role="search" data-pre=""><input type="search" placeholder="예: 이불, 보조배터리, 택배 상자, ㅂㅈㅂㅌㄹ" aria-label="사이트 검색" autocomplete="off" autofocus><button type="submit">찾기</button><ul class="results" hidden></ul></form>
<div class="chips"><span>많이 찾는 글</span>{chips}</div>
</div>{hero_credit}</section>
<div class="wrap">
<section class="sectors">
<a class="sector s-dispose" href="dispose.html"><strong>버리는 법</strong><span>헷갈리는 물건, 어떻게 버리는지 한 번에 찾아보세요.</span><em>물건 {len(items)}개</em></a>
<a class="sector s-reduce" href="reduce.html"><strong>줄이는 법</strong><span>일회용품·포장·음식물 쓰레기 줄이기와 옷장·책상·방 정리.</span><em>{r_count}</em></a>
</section>
<section class="related"><h2><a href="dispose.html">버리는 법</a></h2><div class="tiles flat">{dtiles}</div></section>
{f'<section class="related"><h2><a href="reduce.html">줄이는 법</a> 새 글</h2><div class="grid">{r_new}</div></section>' if r_new else ''}
{ad_slot(pre)}
{ask_box(pre)}
{bulky_box(pre)}
</div>"""
site_ld = {"@context": "https://schema.org", "@type": "WebSite", "name": SITE, **({"url": SITE_URL + "/"} if SITE_URL else {})}
write("index.html", layout(pre, "index.html", f"{SITE} | 버리는 법·줄이는 법 생활 정보", cfg.get("description", ""), main, [site_ld], "page-home"))
sitemap.insert(0, ("", TODAY))

# ---------- 404, sitemap, robots ----------
write("404.html", layout((SITE_URL + "/") if SITE_URL else "", "404.html", f"찾는 페이지가 없습니다 | {SITE}", "", '<section class="hero cat-hero"><div class="wrap"><h1>찾는 페이지가 없습니다</h1><p class="lead">위 검색창에 찾는 물건이나 궁금한 것을 써 보세요.</p></div></section>'))
if SITE_URL:
    urls = "".join(f"<url><loc>{e(SITE_URL + '/' + p)}</loc><lastmod>{d}</lastmod></url>" for p, d in sitemap)
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>')
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n")
else:
    write("robots.txt", "User-agent: *\nAllow: /\n")
if ADS and ADS.startswith("ca-pub-"):
    write("ads.txt", f"google.com, {ADS.replace('ca-', '')}, DIRECT, f08c47fec0942fa0\n")
open(os.path.join(OUT, ".nojekyll"), "w").close()
print(f"완료: 물건 {len(items)}개, 줄이는 법 {len(reduces)}개, 묻고 답하기 {len(qas)}개, 페이지 {len(sitemap)}개 -> {OUT}")
