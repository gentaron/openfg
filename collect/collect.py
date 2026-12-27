#!/usr/bin/env python3
"""世界の「無料で使えるもの」を公開リストから集め、1つの catalog.json にまとめる。標準ライブラリだけで動く。

使い方: collect.py 出力先 [--previous 前回の catalog.json] [--from 取得済みファイルの置き場所]
"""
import argparse
import datetime
import hashlib
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

RAW = "https://raw.githubusercontent.com/"
DEV, AI, API, ART, STUDY, WORK, SELF, GAME = (
    "開発・サーバー", "AI", "API・データ", "素材・デザイン", "学ぶ・読む", "仕事の道具", "自分で動かす", "期間限定")

# 並び順は優先順。同じものが複数のリストにあれば、先のリストの説明を使う
SOURCES = {
    "giveaways": {"name": "GamerPower", "url": "https://www.gamerpower.com/api/giveaways", "format": "giveaways"},
    "llm": {"name": "awesome-free-llm-apis", "url": RAW + "mnfst/awesome-free-llm-apis/main/README.md", "format": "llm", "cat": AI},
    "dev": {"name": "free-for.dev", "url": RAW + "ripienaar/free-for-dev/master/README.md", "format": "list", "cat": DEV},
    "api": {"name": "public-apis", "url": RAW + "public-apis/public-apis/master/README.md", "format": "apis", "cat": API},
    "stock": {"name": "awesome-stock-resources", "url": RAW + "neutraltone/awesome-stock-resources/master/README.md", "format": "list", "cat": ART},
    "design": {"name": "design-resources-for-developers", "url": RAW + "bradtraversy/design-resources-for-developers/master/readme.md", "format": "table", "cat": ART},
    "books": {"name": "free-programming-books（日本語）", "url": RAW + "EbookFoundation/free-programming-books/main/books/free-programming-books-ja.md", "format": "list", "cat": STUDY},
    "courses": {"name": "free-programming-books（講座）", "url": RAW + "EbookFoundation/free-programming-books/main/courses/free-courses-en.md", "format": "list", "cat": STUDY},
    "self": {"name": "awesome-selfhosted", "url": RAW + "awesome-selfhosted/awesome-selfhosted/master/README.md", "format": "list", "cat": SELF},
    "data": {"name": "awesome-public-datasets", "url": RAW + "awesomedata/awesome-public-datasets/master/README.rst", "format": "rst", "cat": API},
}
SKIP = re.compile(r"table of contents|contents|paid|sponsor|contribut|donate|license$|how to|other free resources|"
                  r"apilayer|best.?seller|index|about|mcp servers|glossary|agent skill|anti-features|external links", re.I)
SKIP_ALL = re.compile(r"paid|sponsor|donate", re.I)  # 小見出しの中まで飛ばす節
WORKISH = re.compile(r"collaboration|cms|management|forms|email|calendar|office|accounting|crm", re.I)
ARTISH = re.compile(r"font|design|storage and media", re.I)
AIISH = re.compile(r"generative ai|machine learning|\bai\b", re.I)
LOCALISH = re.compile(r"\binference engine\b|\blocal server\b", re.I)
STUDYISH = re.compile(r"education", re.I)
FREE = re.compile(r"\bfree\b|open.?source|\bcc0\b|public domain|royalty", re.I)
LINK = re.compile(r"\[(?P<name>[^\[\]]+)\]\((?P<url>https?://(?:[^()\s]|\([^()\s]*\))+)(?:\s+\"[^\"]*\")?\)")


def plain(text):
    """Markdown の記号を落として、ふつうの文にする。"""
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\[\]]*)\]\([^)]*\)", r"\1", text)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    text = re.sub(r"\((?:Demo|Source Code|Clients|, )+\)|\[\^\d+\]|\\(?=[_*])", "", text)
    return re.sub(r"\s+", " ", re.sub(r"[*`]|:[a-z_]+:", "", text)).strip(" -–—:|")


def clean_url(url):
    """リンク元を伝える印（utm など）を落とす。"""
    p = urllib.parse.urlsplit(html.unescape(url.strip()))
    if p.scheme not in ("http", "https") or not p.netloc:
        return None
    query = [(k, v) for k, v in urllib.parse.parse_qsl(p.query, keep_blank_values=True)
             if not k.lower().startswith("utm_") and k.lower() not in ("ref", "referrer")]
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, urllib.parse.urlencode(query), p.fragment))


def key_of(url):
    """同じものを見分けるための形。http と https、www、末尾の / の違いは無視する。"""
    p = urllib.parse.urlsplit(url)
    return re.sub(r"^www\.", "", p.netloc.lower()) + p.path.rstrip("/") + ("?" + p.query if p.query else "") + (
        "#" + p.fragment if p.fragment else "")


def flags_of(text):
    flags = []
    if re.search(r"\bno (?:credit )?card|without (?:a )?credit card|credit card not required|no cc\b", text, re.I):
        flags.append("nocard")
    if re.search(r"\bno (?:sign[- ]?up|registration|account|login)|without (?:sign[- ]?up|registration|an account|login)", text, re.I):
        flags.append("noreg")
    if re.search(r"requires? (?:verifying )?a (?:payment|credit) card|(?<!no )(?:credit|payment) card (?:is )?required", text, re.I):
        flags.append("card")
    return flags


def item(source, name, url, desc="", section="", cat=None, flags=(), **more):
    url, name = clean_url(url), plain(name)
    if not url or not name:
        return None
    desc = plain(desc)[:400]
    return {"id": hashlib.sha256(key_of(url).encode()).hexdigest()[:12], "name": name[:120], "url": url, "desc": desc,
            "cat": cat or SOURCES[source]["cat"], "section": section, "src": source,
            "flags": sorted(set(flags) | set(flags_of(desc))), **more}


def category(source, section, text=""):
    if source != "dev":
        hay = section + " " + text
        if LOCALISH.search(hay):
            return AI
        return AI if source == "api" and AIISH.search(section) else None
    hay = section + " " + text
    if LOCALISH.search(hay):
        return AI
    for rule, cat in ((AIISH, AI), (STUDYISH, STUDY), (ARTISH, ART), (WORKISH, WORK)):
        if rule.search(section):
            return cat
    return None


def sections(text):
    """見出しごとに行を返す。目次や有料の節は飛ばす。"""
    title, skip, parent_skip = "", True, False
    for line in text.splitlines():
        head = re.match(r"(#{2,4})\s+(.+)", line)
        if head:
            title = plain(head[2])
            if len(head[1]) == 2:
                parent_skip = bool(SKIP_ALL.search(title))
            skip = bool(SKIP.search(title)) or parent_skip
        elif not skip:
            yield title, line


def parse_list(source, text):
    for title, line in sections(text):
        m = re.match(r"\s*[*+-]\s+(.*)", line)
        link = m and LINK.match(m[1])
        if link:
            desc = m[1][link.end():]
            yield item(source, link["name"], link["url"], desc, title, category(source, title, link["name"] + " " + desc))


def parse_table(source, text):
    for title, line in sections(text):
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.lstrip().startswith("|") else []
        link = len(cells) >= 2 and LINK.match(cells[0])
        # このリストには有料のものも混ざる。無料と書いてあるものだけを使う
        if link and FREE.search(cells[1] + " " + title):
            yield item(source, link["name"], link["url"], cells[1], title, category(source, title, link["name"] + " " + cells[1]))


def parse_apis(source, text):
    for title, line in sections(text):
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.lstrip().startswith("|") else []
        link = len(cells) >= 4 and LINK.match(cells[0])
        if link:
            yield item(source, link["name"], link["url"], cells[1], title, category(source, title, link["name"] + " " + cells[1]),
                       ["noreg"] if cells[2].strip("` ").lower() == "no" else [])


def parse_llm(source, text):
    """見出しが提供元、その次の段落が無料の条件。"""
    link, section = None, ""
    for line in text.splitlines():
        head = re.match(r"(#{2,3})\s+(.+)", line)
        if head:
            section = plain(head[2]) if len(head[1]) == 2 else section
            link = LINK.match(head[2]) if len(head[1]) == 3 and not SKIP.search(section) else None
        elif link and line.strip():
            yield item(source, link["name"], link["url"], line, section, category(source, section, link["name"] + " " + line))
            link = None


def parse_rst(source, text):
    title, lines = "", text.splitlines()
    for i, line in enumerate(lines):
        if i + 1 < len(lines) and line.strip() and re.fullmatch(r"[-=~^]{3,}", lines[i + 1].strip()):
            title = line.strip()
        m = re.match(r"\*\s+\|OK_ICON\|\s+`(.+?)\s*<(https?://[^>]+)>`_", line)
        if m:
            name, _, desc = m[1].partition(" - ")
            yield item(source, name, m[2], desc.replace("[...]", "…"), title)


def parse_giveaways(source, text):
    for g in json.loads(text):
        if g.get("status") != "Active":
            continue
        end = g.get("end_date") or ""
        worth = g.get("worth") or ""
        yield item(source, re.sub(r"(?: Key)? Giveaway$", "", g["title"]), g.get("gamerpower_url") or g["open_giveaway_url"], g.get("description", ""),
                   g.get("platforms", ""), GAME,
                   until=end[:16] if re.match(r"\d{4}-", end) else "", worth=worth if worth.startswith("$") else "")


PARSERS = {"list": parse_list, "table": parse_table, "apis": parse_apis, "llm": parse_llm, "rst": parse_rst,
           "giveaways": parse_giveaways}


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "free-catalog/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8")


def gather(read, previous, now):
    """全リストを読む。1つが壊れても、前回の分を残して続ける。"""
    today = now.strftime("%Y-%m-%d")
    old = {x["id"]: x for x in previous.get("items", [])}
    known_sources = {s["id"] for s in previous.get("sources", []) if s["count"]}
    items, report = {}, []
    for source, spec in SOURCES.items():
        before = [x for x in old.values() if x["src"] == source]
        error, fresh = "", []
        try:
            fresh = [x for x in PARSERS[spec["format"]](source, read(source, spec["url"])) if x]
            if not fresh and source != "giveaways":
                error = "1件も読み取れなかった"
            elif source != "giveaways" and len(fresh) < len(before) * 0.5:
                error = "件数が半分以下に減った（%d → %d）" % (len(before), len(fresh))
        except Exception as e:  # 通信や書式の失敗。理由を残して前回の分で続ける
            error = "%s: %s" % (type(e).__name__, str(e)[:120])
        if error:
            fresh = before
        kept = 0
        for x in fresh:
            if x.get("until") and x["until"][:10] < today:
                continue
            if x["id"] in items:
                # 別のリストにもある。条件の印だけ合わせる
                items[x["id"]]["flags"] = sorted(set(items[x["id"]]["flags"]) | set(x["flags"]))
                continue
            past = old.get(x["id"], {})
            # 初めて読むリストは全部が「新着」になってしまうので、日付を付けない
            x["first"] = past.get("first", today if source in known_sources else "")
            if past.get("ja") and past.get("desc") == x["desc"]:
                x["ja"] = past["ja"]
            items[x["id"]] = x
            kept += 1
        report.append({"id": source, "name": spec["name"], "count": kept, "error": error})
    return {"updated": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "sources": report, "items": list(items.values())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--previous")
    ap.add_argument("--from", dest="local")
    args = ap.parse_args()
    previous = json.loads(Path(args.previous).read_text("utf-8")) if args.previous and Path(args.previous).is_file() else {}
    read = (lambda s, url: (Path(args.local) / s).read_text("utf-8")) if args.local else (lambda s, url: fetch(url))
    now = datetime.datetime.now(datetime.timezone.utc)
    catalog = gather(read, previous, now)
    for s in catalog["sources"]:
        print("%-10s %5d 件 %s" % (s["id"], s["count"], s["error"]))
    if len(catalog["items"]) < 1000:
        sys.exit("集まった数が少なすぎるので、書き出さない")
    import ai  # ai.py もこのファイルを読むので、ここで読み込む
    ai.work(catalog, previous, os.environ, now)
    Path(args.out).write_text(json.dumps(catalog, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print("合計 %d 件" % len(catalog["items"]))


if __name__ == "__main__":
    main()
