#!/usr/bin/env python3
"""python3 tools/build_slides.py slides/draft.json slides/index.html
把通過檢查的 draft.json 轉成單檔 HTML 簡報。名詞表與來源頁直接從 Wiki／raw 讀取，不手寫。"""
import json, re, sys, html, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
src, dst = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
deck = json.loads(src.read_text(encoding="utf-8"))
E = lambda s: html.escape(str(s))

def fm(path):
    t = path.read_text(encoding="utf-8"); m = re.match(r"^---\n(.*?)\n---\n(.*)", t, re.S)
    d = dict(l.split(":",1) for l in m.group(1).splitlines() if ":" in l)
    return {k.strip(): v.strip() for k, v in d.items()}, m.group(2)
wiki = {p.stem: fm(p) for p in (ROOT/"wiki").rglob("*.md") if p.name not in ("index.md","log.md")}
raw = {p.stem: fm(p) for p in sorted((ROOT/"raw").glob("s*.md"))}

def provenance(sl):
    refs = []
    for c in sl.get("claims", []) + sl.get("quiz", []):
        for r in c.get("refs", []):
            if r not in refs: refs.append(r)
    for r in sl.get("visual", {}).get("rows", []):
        for x in r.get("refs", []):
            if x not in refs: refs.append(x)
    srcs = []
    for r in refs:
        for s in re.findall(r"s\d+", wiki[r][0].get("sources", "")):
            if s not in srcs: srcs.append(s)
    if not refs: return ""
    return f'<div class="prov"><b>Wiki</b> {" · ".join(E(r) for r in refs)}<span>→</span><b>原始資料</b> {" ".join(srcs)}</div>'

def visual(sl):
    v = sl.get("visual")
    if not v: return ""
    t = v["type"]
    if t == "bars":
        mx = max(r["value"] for r in v["rows"])
        rows = "".join(f'<div class="brow"><span>{E(r["label"])}</span><i><u style="width:{r["value"]/100*100:.0f}%"></u></i><b>{r["value"]}{E(v["unit"])}</b></div>' for r in v["rows"])
        return f'<figure class="vis bars"><figcaption>{E(v["caption"])}</figcaption>{rows}</figure>'
    if t == "bignums":
        return '<div class="vis bignums">' + "".join(f'<div><b>{E(r["n"])}</b><span>{E(r["label"])}</span></div>' for r in v["rows"]) + '</div>'
    if t == "chain":
        items = '<span class="arr">→</span>'.join(f'<div class="node"><i>{k+1}</i>{E(s)}</div>' for k, s in enumerate(v["steps"]))
        return f'<div class="vis chain">{items}</div>'
    if t == "flow":
        return '''<svg class="vis" viewBox="0 0 760 150" role="img" aria-label="設計、製造、封裝測試三階段">
<g class="svgbox"><rect x="10" y="30" width="200" height="90" rx="12"/><rect x="280" y="30" width="200" height="90" rx="12"/><rect x="550" y="30" width="200" height="90" rx="12"/></g>
<g class="svgtxt"><text x="110" y="70">1 設計</text><text x="380" y="70">2 製造</text><text x="650" y="70">3 封裝測試</text>
<text class="sm" x="110" y="98">電路圖與光罩</text><text class="sm" x="380" y="98">印到矽晶圓上</text><text class="sm" x="650" y="98">包起來、檢查</text></g>
<g class="svgarrow"><path d="M214 75h62M484 75h62"/><path d="M270 68l8 7-8 7M540 68l8 7-8 7"/></g></svg>'''
    if t == "loop":
        steps = ["薄膜","光阻","顯影","蝕刻","去除光阻"]
        pos = [(150,30),(280,30),(410,30),(410,110),(150,110)]
        boxes = "".join(f'<rect x="{x-55}" y="{y-20}" width="110" height="40" rx="10"/><text x="{x}" y="{y+5}">{s}</text>' for (x,y),s in zip(pos,steps))
        return f'''<svg class="vis" viewBox="0 0 560 160" role="img" aria-label="一層電路的五道工序，重複多次">
<g class="svgbox">{boxes}</g>
<g class="svgarrow"><path d="M207 30h16M337 30h16M410 52v36M353 110H207M95 110H72V30H93"/><path d="M85 22l8 8-8 8M215 102l-8 8 8 8"/></g>
<text class="sm" x="280" y="150" text-anchor="middle">一層做完，回到第一步，重複多次，疊出一顆 IC</text></svg>'''
    if t == "cowos":
        return '''<svg class="vis" viewBox="0 0 420 210" role="img" aria-label="CoWoS 結構示意：晶片與 HBM 在中介層上，下方是基板">
<g class="svgbox"><rect x="40" y="150" width="340" height="26" rx="4"/><rect x="60" y="120" width="300" height="22" rx="4" class="mid"/>
<rect x="80" y="62" width="110" height="50" rx="6" class="chip"/><rect x="215" y="72" width="38" height="40" rx="4" class="hbm"/><rect x="262" y="72" width="38" height="40" rx="4" class="hbm"/><rect x="309" y="72" width="38" height="40" rx="4" class="hbm"/></g>
<g class="svgtxt sm" style="fill:#fff;font-weight:700"><text x="135" y="92" style="fill:#fff">晶片</text><text x="234" y="96" style="fill:#fff">HBM</text><text x="281" y="96" style="fill:#fff">HBM</text><text x="328" y="96" style="fill:#fff">HBM</text></g><g class="svgtxt sm" style="fill:#142340"><text x="210" y="136">中介層（interposer）</text><text x="210" y="168">基板</text></g>
<text class="svgtxt sm" x="210" y="198" text-anchor="middle">示意圖，非實際比例</text></svg>'''
    return ""

def claims_li(sl, cls=""):
    return "".join(f"<li>{E(c['t'])}</li>" for c in sl.get("claims", []))

glossary = []
for line in (ROOT/"wiki/syntheses/glossary.md").read_text(encoding="utf-8").splitlines():
    m = re.match(r"- \*\*(.+?)\*\*：(.+?)(\[s\d+\])+$", line)
    if m: glossary.append((m.group(1), m.group(2).strip()))

def render(i, sl):
    lay, sid = sl["layout"], sl["id"]
    notes = f'<aside class="notes"><b>講稿</b>{E(sl["notes"])}</aside>' if sl.get("notes") else ""
    head = f'<header><span class="num">{i:02d}</span><h2>{E(sl["title"])}</h2></header>'
    if lay == "cover":
        return f'<section class="slide cover" id="{sid}"><div class="cover-in"><p class="kick">TAIWAN SEMICONDUCTORS 101</p><h1>{E(sl["title"])}</h1><p class="sub">{E(sl["claims"][0]["t"])}</p><p class="meta">用 LLM Wiki 整理・{len(wiki)-5} 頁 Wiki・{len(raw)} 份原始資料</p></div></section>'
    if lay == "goals":
        items = "".join(f"<li><i>{k+1}</i><span>{E(c['t'])}</span></li>" for k, c in enumerate(sl["claims"]))
        return f'<section class="slide" id="{sid}">{head}<ol class="goals">{items}</ol>{provenance(sl)}{notes}</section>'
    if lay == "myths":
        cards = ""
        for c in sl["claims"]:
            a, b = c["t"].replace("誤解：", "").split("　→　")
            cards += f'<div class="myth"><div class="bad"><small>誤解</small>{E(a)}</div><div class="good"><small>實際上</small>{E(b)}</div></div>'
        return f'<section class="slide" id="{sid}">{head}<div class="myths">{cards}</div>{provenance(sl)}{notes}</section>'
    if lay == "quiz":
        qs = ""
        for qi, q in enumerate(sl["quiz"]):
            opts = "".join(f'<button class="opt" data-q="{qi}" data-i="{k}" data-ok="{int(k==q["answer"])}">{E(o)}</button>' for k, o in enumerate(q["options"]))
            qs += f'<div class="q"><p><b>Q{qi+1}</b> {E(q["q"])}</p><div class="opts">{opts}</div><small class="fb" hidden>答案出處：Wiki「{E(q["refs"][0])}」</small></div>'
        return f'<section class="slide" id="{sid}">{head}<div class="quiz">{qs}</div>{provenance(sl)}</section>'
    if lay == "glossary":
        cells = "".join(f"<div><b>{E(t)}</b><span>{E(d)}</span></div>" for t, d in glossary)
        return f'<section class="slide" id="{sid}">{head}<div class="gloss">{cells}</div></section>'
    if lay == "sources":
        cited = {}
        for r, (f, _) in wiki.items():
            for s in re.findall(r"s\d+", f.get("sources", "")):
                if f.get("type") != "discussion": cited.setdefault(s, []).append(r)
        rows = "".join(f'<li><b>{k}</b><a href="{E(v["url"])}" target="_blank" rel="noopener">{E(v["title"])}</a><small>{E(v.get("published","")) }</small></li>' for k, (v, _) in raw.items())
        return f'<section class="slide" id="{sid}">{head}<ul class="srcs">{rows}</ul></section>'
    vis = visual(sl)
    cls = "two" if vis and sl["visual"]["type"] in ("cowos", "bars", "bignums", "chain", "loop", "flow") else ""
    return f'<section class="slide" id="{sid}">{head}<div class="body {cls}"><ul class="claims">{claims_li(sl)}</ul>{vis}</div>{provenance(sl)}{notes}</section>'

slides_html = "\n".join(render(i, s) for i, s in enumerate(deck["slides"], 1))
page = (ROOT/"slides/template.html").read_text(encoding="utf-8").replace("{{TITLE}}", E(deck["meta"]["title"])).replace("{{SLIDES}}", slides_html)
dst.write_text(page, encoding="utf-8")
print("built", dst, len(deck["slides"]), "slides")
