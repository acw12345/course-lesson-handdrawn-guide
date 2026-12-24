"""手绘学习指南静态自检脚本。

用法：
  python validate_guide.py <lesson_dir>

检查项：
  1. 核心文件与 AaManYuShouXieTi-2.ttf 字体是否存在（无 .code-reader 时允许省略 code-data.js）
  2. 学习指南.html 中是否残留未替换的 {{...}} 占位符
  3. 隐形教学法体检：严禁出现“第一性原理”“费曼学习法”“费曼”等生硬方法论标签
  4. 每个 .code-reader 的 data-file / data-from / data-to / data-notes 是否与真实源码和 guide-data.js 对齐
  5. 每个 .seq 与 .logbox 的数据键是否存在
  6. 每个 .quiz 的 data-q 是否唯一、data-ans 是否在合法选项索引范围内
  7. 每个试讲草稿 data-talk / 自查勾 data-tchk 是否唯一、data-saved 是否匹配
  8. 静态排查 SVG 经典坑：水平 <line y1==y2> 被单独包在 filter="url(#rough)" 里导致 Chromium 渲染消失
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

FORBIDDEN_META_TERMS = ("第一性原理", "费曼学习法", "费曼")


class GuideHTMLInspector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.readers: list[dict[str, str]] = []
        self.seqs: list[str] = []
        self.logs: list[str] = []
        self.quizzes: list[dict] = []
        self.talks: list[str] = []
        self.talk_checks: list[str] = []
        self.talk_saved: list[str] = []
        self._cur_quiz: dict | None = None
        self._in_opts = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = {k: (v or "") for k, v in attrs}
        cls = set(attr.get("class", "").split())

        if "code-reader" in cls:
            self.readers.append(attr)
        if "seq" in cls and "data-seq" in attr:
            self.seqs.append(attr["data-seq"])
        if "logbox" in cls and "data-logs" in attr:
            self.logs.append(attr["data-logs"])
        if tag == "textarea" and "data-talk" in attr:
            self.talks.append(attr["data-talk"])
        if tag == "input" and "data-tchk" in attr:
            self.talk_checks.append(attr["data-tchk"])
        if "data-saved" in attr:
            self.talk_saved.append(attr["data-saved"])
        if "quiz" in cls:
            self._cur_quiz = {
                "q": attr.get("data-q", ""),
                "ans": attr.get("data-ans", ""),
                "opts": 0,
            }
            self.quizzes.append(self._cur_quiz)
        if tag == "ul" and "opts" in cls and self._cur_quiz is not None:
            self._in_opts = True
        if tag == "li" and self._in_opts and self._cur_quiz is not None:
            self._cur_quiz["opts"] += 1

    def handle_endtag(self, tag: str) -> None:
        if tag == "ul" and self._in_opts:
            self._in_opts = False
            self._cur_quiz = None


def load_window_source(code_data_path: Path) -> dict[str, list[str]]:
    text = code_data_path.read_text(encoding="utf-8")
    match = re.search(r"window\.SOURCE\s*=\s*(\{.*\})\s*;?\s*$", text, re.S)
    if not match:
        raise ValueError("code-data.js 中未找到有效的 window.SOURCE = {...}")
    raw = json.loads(match.group(1))
    return {k: v.replace("\r\n", "\n").splitlines() for k, v in raw.items()}


def extract_js_keys(js_text: str, section_name: str) -> set[str]:
    """宽松提取 guide-data.js 或 app.js 某个对象块（如 notes / seq / logs）下的直接键名。"""
    pattern = rf"(?:const\s+{section_name.upper()}\s*=|\b{section_name}\s*:)\s*\{{"
    m = re.search(pattern, js_text)
    if not m:
        return set()
    start = m.end()
    depth = 1
    i = start
    n = len(js_text)
    body_chars: list[str] = []
    in_str: str | None = None
    while i < n and depth > 0:
        ch = js_text[i]
        if in_str:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == in_str:
                in_str = None
            i += 1
            continue
        if ch in ('"', "'", "`"):
            in_str = ch
            i += 1
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                break
        if depth == 1:
            body_chars.append(ch)
        i += 1
    top_level = "".join(body_chars)
    return set(re.findall(r"(?:^|[,;\n])\s*(?:\"([^\"]+)\"|'([^']+)'|([A-Za-z_]\w*))\s*:", top_level))


def flatten_keys(raw_matches: set[tuple[str, str, str]]) -> set[str]:
    out: set[str] = set()
    for tup in raw_matches:
        for item in tup:
            if item:
                out.add(item)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="手绘学习指南静态自检")
    parser.add_argument("lesson_dir", help="当前小节样例目录路径")
    args = parser.parse_args()

    lesson_dir = Path(args.lesson_dir).resolve()
    guide_dir = lesson_dir / "guide"
    errors: list[str] = []
    warnings: list[str] = []

    html_path = guide_dir / "学习指南.html"
    style_path = guide_dir / "assets" / "style.css"
    code_data_path = guide_dir / "assets" / "code-data.js"
    font_path = guide_dir / "fonts" / "AaManYuShouXieTi-2.ttf"
    data_js_path = guide_dir / "assets" / "guide-data.js"
    if not data_js_path.is_file():
        data_js_path = guide_dir / "assets" / "app.js"

    for p, label in [
        (html_path, "主文档 学习指南.html"),
        (style_path, "样式表 assets/style.css"),
        (data_js_path, "交互数据文件 assets/guide-data.js (或 app.js)"),
    ]:
        if not p.is_file():
            errors.append(f"缺少必备文件: {label} ({p})")

    if not font_path.is_file():
        warnings.append("guide/fonts/ 下未找到 AaManYuShouXieTi-2.ttf（仅依赖本机系统字体，换机器将回退）")

    if errors:
        for e in errors:
            print(f"[ERR] {e}")
        sys.exit(1)

    html_text = html_path.read_text(encoding="utf-8")
    js_text = data_js_path.read_text(encoding="utf-8")

    # 1. 检查未替换占位符
    placeholders = re.findall(r"\{\{[A-Z0-9_]+\}\}", html_text)
    if placeholders:
        errors.append(f"学习指南.html 仍有未替换的模板占位符: {sorted(set(placeholders))}")

    # 2. 检查隐形教学法铁律（零元方法论称呼）
    for term in FORBIDDEN_META_TERMS:
        if term in html_text or term in js_text:
            errors.append(f"检测到应隐藏的方法论标签 '{term}'，请改为自然大白话表达，不要直接点破学习法称呼。")

    # 3. 解析 HTML 组件
    inspector = GuideHTMLInspector()
    inspector.feed(html_text)

    # 4. 解析 window.SOURCE（若含 .code-reader 则必须存在）
    source_lines: dict[str, list[str]] = {}
    if code_data_path.is_file():
        try:
            source_lines = load_window_source(code_data_path)
        except Exception as exc:
            errors.append(f"解析 code-data.js 失败: {exc}")
    elif inspector.readers:
        errors.append(f"页面包含 {len(inspector.readers)} 个 .code-reader，但缺少 assets/code-data.js")

    note_keys = flatten_keys(extract_js_keys(js_text, "notes"))
    seq_keys = flatten_keys(extract_js_keys(js_text, "seq"))
    log_keys = flatten_keys(extract_js_keys(js_text, "logs"))

    for idx, r in enumerate(inspector.readers, 1):
        fkey = r.get("data-file", "")
        nkey = r.get("data-notes", "")
        try:
            ln_from = int(r.get("data-from", "0"))
            ln_to = int(r.get("data-to", "0"))
        except ValueError:
            errors.append(f"第 {idx} 个 .code-reader 的 data-from / data-to 不是整数: {r}")
            continue

        if fkey not in source_lines:
            errors.append(f"第 {idx} 个 .code-reader 引用了不存在的 data-file='{fkey}'（可用: {list(source_lines)}）")
        else:
            total = len(source_lines[fkey])
            if not (1 <= ln_from <= ln_to <= total):
                errors.append(
                    f"第 {idx} 个 .code-reader ({fkey}) 行号越界: {ln_from}..{ln_to}，源码实际共 {total} 行"
                )
        if nkey and nkey not in note_keys:
            errors.append(f"第 {idx} 个 .code-reader 引用的 data-notes='{nkey}' 在 {data_js_path.name} 中未定义")

    for skey in inspector.seqs:
        if skey not in seq_keys:
            errors.append(f".seq 引用的 data-seq='{skey}' 在 {data_js_path.name} 中未定义")

    for lkey in inspector.logs:
        if lkey not in log_keys:
            errors.append(f".logbox 引用的 data-logs='{lkey}' 在 {data_js_path.name} 中未定义")

    seen_q: set[str] = set()
    for q in inspector.quizzes:
        qid = q["q"]
        if not qid:
            errors.append("存在缺少 data-q 的 .quiz 测验块")
        elif qid in seen_q:
            errors.append(f"重复的测验 ID: data-q='{qid}'")
        seen_q.add(qid)
        try:
            ans = int(q["ans"])
            if not (0 <= ans < q["opts"]):
                errors.append(f"测验 data-q='{qid}' 的 data-ans={ans} 超出选项范围（共 {q['opts']} 项）")
        except ValueError:
            errors.append(f"测验 data-q='{qid}' 的 data-ans='{q['ans']}' 不是整数")

    # 5. 检查试讲草稿 ID 唯一性与匹配
    seen_talk: set[str] = set()
    for tid in inspector.talks:
        if not tid:
            errors.append("存在空的 textarea[data-talk]")
        elif tid in seen_talk:
            errors.append(f"重复的试讲草稿 ID: data-talk='{tid}'")
        seen_talk.add(tid)

    seen_tchk: set[str] = set()
    for cid in inspector.talk_checks:
        if not cid:
            errors.append("存在空的 input[data-tchk]")
        elif cid in seen_tchk:
            errors.append(f"重复的试讲自查勾 ID: data-tchk='{cid}'")
        seen_tchk.add(cid)

    for sid in inspector.talk_saved:
        if sid not in seen_talk:
            errors.append(f"自动保存提示 data-saved='{sid}' 未匹配任何 textarea[data-talk]")

    # 6. 检查 SVG 水平 <line> 单独包在 #rough 中的陷阱
    bad_svg = re.findall(
        r'<g[^>]*filter="url\(#rough\)"[^>]*>\s*<line[^>]*y1="([^"]+)"[^>]*y2="\1"[^>]*/>\s*</g>',
        html_text + "\n" + js_text,
    )
    if bad_svg:
        errors.append("检测到水平 <line> 被单独包在 filter='url(#rough)' 中，Chromium 会将其裁剪为不可见！请改用微弧 <path>。")

    print(
        f"[SUMMARY] 源码文件 {len(source_lines)} 个 | 点读器 {len(inspector.readers)} 个 | "
        f"时序图 {len(inspector.seqs)} 个 | 日志侦探 {len(inspector.logs)} 个 | "
        f"小测 {len(inspector.quizzes)} 道 | 试讲草稿 {len(inspector.talks)} 个"
    )
    for w in warnings:
        print(f"[WARN] {w}")
    for e in errors:
        print(f"[ERR]  {e}")

    if errors:
        sys.exit(1)
    print("[PASS] 所有静态自检项全部通过！")


if __name__ == "__main__":
    main()
