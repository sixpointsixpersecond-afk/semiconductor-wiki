#!/usr/bin/env python3
"""Wiki lint：python3 tools/lint_wiki.py
檢查：front matter、來源引用、數字是否出現在被引用的原始資料、wikilink、孤立頁面、index／log 完整性。
結束碼 1 代表有錯誤，0 代表通過（可能仍有提醒）。"""
import re, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW, WIKI = ROOT/"raw", ROOT/"wiki"
TYPES = {"concept","entity","synthesis","discussion","overview"}
errors, warns = [], []

def front(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m: return None, text
    d = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1); d[k.strip()] = v.strip()
    return d, text[m.end():]

def norm(s): return s.replace(",", "").replace("，", "")
NUM = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")

raw = {}
for p in sorted(RAW.glob("s*.md")):
    t = p.read_text(encoding="utf-8")
    raw[p.stem] = norm(t)

pages = {}
for p in WIKI.rglob("*.md"):
    if p.name in ("index.md", "log.md"): continue
    pages[p.stem] = p

index_text = (WIKI/"index.md").read_text(encoding="utf-8") if (WIKI/"index.md").exists() else ""
log_text = (WIKI/"log.md").read_text(encoding="utf-8") if (WIKI/"log.md").exists() else ""
linked = set(re.findall(r"\[\[([^\]|]+)", index_text))

for slug, p in pages.items():
    rel = p.relative_to(ROOT)
    fm, body = front(p.read_text(encoding="utf-8"))
    if fm is None:
        errors.append(f"{rel}: 缺少 front matter"); continue
    for k in ("title","type","sources","updated","confidence"):
        if k not in fm: errors.append(f"{rel}: front matter 缺少 {k}")
    if fm.get("type") not in TYPES: errors.append(f"{rel}: type 不合法：{fm.get('type')}")
    declared = set(re.findall(r"s\d+", fm.get("sources","")))
    if fm.get("type") != "discussion" and not declared:
        errors.append(f"{rel}: sources 不可為空")
    for s in declared:
        if s not in raw: errors.append(f"{rel}: front matter 引用了不存在的來源 {s}")
    if fm.get("confidence") == "low": warns.append(f"{rel}: confidence=low，請確認是否需要更多來源")
    if slug not in linked and fm.get("type") != "discussion":
        errors.append(f"{rel}: 孤立頁面（index.md 沒有連到它）")
    for line_no, line in enumerate(body.splitlines(), 1):
        if line.startswith("#") or not line.strip(): continue
        cited = re.findall(r"\[(s\d+)\]", line)
        for c in cited:
            if c not in raw: errors.append(f"{rel}:{line_no}: 引用了不存在的來源 {c}")
            elif c not in declared: errors.append(f"{rel}:{line_no}: {c} 沒有列在 front matter 的 sources")
        for target in re.findall(r"\[\[([^\]|]+)", line):
            if target not in pages: errors.append(f"{rel}:{line_no}: 連結失效 [[{target}]]")
        if fm.get("type") in ("concept","entity","synthesis","overview"):
            clean = re.sub(r"\[\[[^\]]*\]\]|\[s\d+\]", "", line)
            nums = [norm(n) for n in NUM.findall(clean)]
            if nums and not cited and not line.lstrip().startswith(">"):
                errors.append(f"{rel}:{line_no}: 有數字但沒有來源標註：{nums}")
            for n in nums:
                if cited and not any(n in raw.get(c, "") for c in cited):
                    errors.append(f"{rel}:{line_no}: 數字 {n} 沒有出現在被引用的來源 {cited} 中")

STRICT = "--strict" in sys.argv   # 全部 ingest 完成後用 --strict，要求每份 raw 都有 log 紀錄
for s in raw:
    if not re.search(rf"ingest.*\b{s}\b", log_text):
        (errors if STRICT else warns).append(f"log.md: 找不到來源 {s} 的 ingest 紀錄")
for slug in pages:
    if pages[slug].parent.name != "discussions" and slug not in linked and f"[[{slug}]]" not in index_text:
        pass

print(f"檢查 {len(pages)} 個頁面、{len(raw)} 份原始資料")
for w in warns: print("提醒:", w)
if errors:
    print(f"失敗：{len(errors)} 個問題")
    for e in errors: print(" -", e)
    sys.exit(1)
print("通過")
