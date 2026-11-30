#!/usr/bin/env python3
"""簡報檢查：python3 tools/check_slides.py slides/draft.json [--out runs/xxx.txt]
逐張檢查：引用的 Wiki 頁面存在、數字能在被引用頁面找到、口語化數量詞需有出處、
名詞先定義再使用、每張字數與條數上限。輸出每一張的問題，供「只重生成有問題的那幾張」。"""
import json, re, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
slides = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))["slides"]
jargon = json.loads((ROOT/"slides/jargon.json").read_text(encoding="utf-8"))

pages = {}
for p in (ROOT/"wiki").rglob("*.md"):
    if p.name in ("index.md","log.md"): continue
    t = p.read_text(encoding="utf-8")
    pages[p.stem] = t.replace(",", "")
NUM = re.compile(r"\d+(?:\.\d+)?")
LOOSE = re.compile(r"數[十百千萬]*[十百千萬億兆]|[一二三四五六七八九十兩]成|[一二三四五六七八九十百千萬億兆]+(?:億|萬|兆)")
MAX_CLAIMS, MAX_LEN = 5, 60

problems = {}   # slide id -> [messages]
def add(sid, msg): problems.setdefault(sid, []).append(msg)

defined = set()
for sl in slides:
    sid = sl["id"]
    text_parts = [sl.get("title","")] + [c["t"] for c in sl.get("claims", [])]
    for q in sl.get("quiz", []): text_parts += [q["q"]] + q["options"]
    # 1. 名詞先定義再使用
    here_defs = set(sl.get("defines", []))
    for term in jargon:
        longer = [j for j in jargon if j != term and term in j]   # 例如「晶圓代工」含「晶圓」，先把較長的名詞移除再比對
        def strip(t):
            for j in sorted(longer, key=len, reverse=True): t = t.replace(j, "")
            return t
        used = any(re.search(re.escape(term), strip(t)) for t in text_parts)
        if used and term not in defined and term not in here_defs and sl.get("layout") not in ("glossary","sources"):
            add(sid, f"名詞「{term}」在被定義之前就用了")
    for term in here_defs:
        if not any(term in c["t"] and re.search(r"：|（|是|叫", c["t"]) for c in sl.get("claims", [])):
            add(sid, f"defines 了「{term}」但這張沒有一條『名詞：說明』的定義句")
    defined |= here_defs
    # 2. 每個 claim 的來源與數字
    for c in sl.get("claims", []):
        refs = c.get("refs", [])
        if not refs:
            add(sid, f"沒有 refs：「{c['t'][:20]}…」"); continue
        miss = [r for r in refs if r not in pages]
        if miss: add(sid, f"引用了不存在的 Wiki 頁面 {miss}"); continue
        body = "\n".join(pages[r] for r in refs)
        for n in NUM.findall(c["t"].replace(",", "")):
            if n not in body:
                add(sid, f"數字 {n} 沒有出現在引用的頁面 {refs}：「{c['t'][:24]}…」")
        for m in LOOSE.findall(c["t"]):
            if not any(m in pages[r] for r in refs):
                add(sid, f"口語數量詞「{m}」沒有出現在引用的頁面 {refs}：「{c['t'][:24]}…」")
        if len(c["t"]) > MAX_LEN: add(sid, f"一條超過 {MAX_LEN} 字（{len(c['t'])}）：「{c['t'][:16]}…」")
    vis = sl.get("visual", {})
    for r in vis.get("rows", []):
        for key in ("value", "n"):
            if key in r:
                for n in NUM.findall(str(r[key])):
                    body = "\n".join(pages.get(x, "") for x in r.get("refs", []))
                    if not r.get("refs") or n not in body:
                        add(sid, f"圖表數字 {n} 沒有出現在引用的頁面 {r.get('refs')}")
    # 3. 測驗題的答案要有來源
    for q in sl.get("quiz", []):
        if not q.get("refs") or any(r not in pages for r in q["refs"]):
            add(sid, f"測驗題「{q['q'][:12]}…」缺少或引用了不存在的 refs")
    if len(sl.get("claims", [])) > MAX_CLAIMS: add(sid, f"條目超過 {MAX_CLAIMS} 條")
    if sl.get("layout") not in ("cover","quiz","glossary","sources") and not sl.get("notes"):
        add(sid, "缺少講稿 notes")

report = []
for sl in slides:
    for m in problems.get(sl["id"], []): report.append(f"[{sl['id']}] {m}")
out = "\n".join(report) if report else "通過"
print(f"共 {len(slides)} 張，有問題的 {len(problems)} 張：{', '.join(problems) or '無'}")
print(out)
if "--out" in sys.argv:
    pathlib.Path(sys.argv[sys.argv.index("--out")+1]).write_text(f"共 {len(slides)} 張，有問題的 {len(problems)} 張：{', '.join(problems) or '無'}\n"+out+"\n", encoding="utf-8")
sys.exit(1 if problems else 0)
