"""手绘学习指南静态自检脚本（双层体检闭环：硬错误 errors + 体验软告警 warnings）。

用法：
  python validate_guide.py <lesson_dir>
  python validate_guide.py <lesson_dir> --json
  python validate_guide.py <lesson_dir> --strict

检查分级：
  - errors（退出码 1，必须全部修掉）：
      1. 核心文件缺失、未替换的 {{...}} 占位符、未改掉的默认 storageKey
      2. 隐形教学法违禁词（“第一性原理”“费曼学习法”“费曼”）
      3. 章节 id / .done-btn[data-ch] / .jump-back 锚点断裂或重复
      4. .code-reader 行号越界、缺失源码或 data-notes 键
      5. .seq / .logbox 数据键缺失；.quiz 重复 ID 或 data-ans 越界
      6. 清单 data-k、试讲草稿 data-talk / data-tchk / data-saved 重复或失配
      7. SVG 水平 <line y1==y2> 被单独包在 filter="url(#rough)" 里的 Chromium 消失陷阱
      8. style.css 回归检查：禁止 ul.checklist label / .talk-checks label 使用 flex 导致混排 <code> 单字竖排
      9. 字体切换组件回归检查：禁止残留旧版 id="fontToggle" / id="font-warn"，新版 engine.js 指南必须包含 id="bodyFontToggle"
  - warnings（退出码 0，--strict 时退出码 1；交付前请逐条消空）：
      1. 精选核心清单超过 6 条（避免膨胀流于形式）
      2. 章节缺少「这一章我吃透了」打卡按钮
      3. 终点站小测占比过高（> 50%），导致学到最后一站前掌握度偏低
      4. 自定义 SVG 内 <text> 估算手写体宽度可能贴边/超出所属 <rect>
      5. 时序图角色名过长（可能超出 190px 角色框）
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

FORBIDDEN_META_TERMS = ("第一性原理", "费曼学习法", "费曼")
DEFAULT_STORAGE_KEYS = {"lesson-00-template-v1", "handdrawn-lesson-guide-v1"}
MAX_CHECKLIST_ITEMS = 6


class GuideHTMLInspector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.all_ids: set[str] = set()
        self.chapters: list[str] = []
        self.done_btns: list[str] = []
        self.jump_backs: list[str] = []
        self.readers: list[dict[str, str]] = []
        self.seqs: list[str] = []
        self.logs: list[str] = []
        self.quizzes: list[dict] = []
        self.checklist_keys: list[str] = []
        self.talks: list[str] = []
        self.talk_checks: list[str] = []
        self.talk_saved: list[str] = []
        self._cur_chapter: str = ""
        self._cur_quiz: dict | None = None
        self._in_opts = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = {k: (v or "") for k, v in attrs}
        cls = set(attr.get("class", "").split())
        if attr.get("id"):
            self.all_ids.add(attr["id"])

        if tag == "section" and "chapter" in cls:
            cid = attr.get("id", "")
            self.chapters.append(cid)
            self._cur_chapter = cid
        if "done-btn" in cls and "data-ch" in attr:
            self.done_btns.append(attr["data-ch"])
        if tag == "a" and "jump-back" in cls:
            href = attr.get("href", "")
            if href.startswith("#"):
                self.jump_backs.append(href[1:])
        if "code-reader" in cls:
            self.readers.append(attr)
        if "seq" in cls and "data-seq" in attr:
            self.seqs.append(attr["data-seq"])
        if "logbox" in cls and "data-logs" in attr:
            self.logs.append(attr["data-logs"])
        if tag == "input" and "data-k" in attr:
            self.checklist_keys.append(attr["data-k"])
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
                "chapter": self._cur_chapter,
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
        if tag == "section":
            self._cur_chapter = ""


def load_window_source(code_data_path: Path) -> dict[str, list[str]]:
    text = code_data_path.read_text(encoding="utf-8")
    match = re.search(r"window\.SOURCE\s*=\s*(\{.*\})\s*;?\s*$", text, re.S)
    if not match:
        raise ValueError("code-data.js 中未找到有效的 window.SOURCE = {...}")
    raw = json.loads(match.group(1))
    return {k: v.replace("\r\n", "\n").splitlines() for k, v in raw.items()}


def extract_js_keys(js_text: str, section_name: str) -> set[str]:
    """提取 guide-data.js 或 app.js 中指定对象块的直接键名。"""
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
    raw = re.findall(r"(?:^|[,;\n])\s*(?:\"([^\"]+)\"|'([^']+)'|([A-Za-z_]\w*))\s*:", top_level)
    out: set[str] = set()
    for tup in raw:
        for item in tup:
            if item:
                out.add(item)
    return out


def measure_hand_width(text: str, font_size: float) -> float:
    """估算 AaManYuShouXieTi-2 手写体渲染宽度（手写体比常规字体宽 ~20%）。"""
    total = 0.0
    for ch in text:
        if ord(ch) > 0x2E80:
            total += font_size * 1.08
        elif ch.isspace():
            total += font_size * 0.35
        else:
            total += font_size * 0.62
    return total


def check_svg_text_fit(html_text: str) -> list[str]:
    """静态检查自定义 <svg> 中落在 <rect> 内部的 <text> 是否可能贴边/溢框。"""
    warns: list[str] = []
    svg_blocks = re.findall(r"<svg\b[^>]*>.*?</svg>", html_text, flags=re.S)
    for idx, block in enumerate(svg_blocks, 1):
        # 跳过隐藏的 0x0 滤镜定义 SVG
        if 'width="0"' in block and 'height="0"' in block:
            continue
        # 去掉可能的 HTML 实体以避免 XML 解析失败
        cleaned = re.sub(r"&(?!amp;|lt;|gt;|quot;|apos;|#)", "&amp;", block)
        try:
            root = ET.fromstring(cleaned)
        except ET.ParseError:
            continue

        rects: list[tuple[float, float, float, float]] = []
        texts: list[tuple[float, float, float, str, str]] = []
        for elem in root.iter():
            tag = elem.tag.split("}")[-1]
            if tag == "rect":
                try:
                    x = float(elem.attrib.get("x", "0"))
                    y = float(elem.attrib.get("y", "0"))
                    w = float(elem.attrib.get("width", "0"))
                    h = float(elem.attrib.get("height", "0"))
                    if w > 0 and h > 0:
                        rects.append((x, y, w, h))
                except ValueError:
                    pass
            elif tag == "text":
                txt = "".join(elem.itertext()).strip()
                if not txt:
                    continue
                try:
                    x = float(elem.attrib.get("x", "0"))
                    y = float(elem.attrib.get("y", "0"))
                    fs = float(re.sub(r"[^0-9.]", "", elem.attrib.get("font-size", "16")) or "16")
                    anchor = elem.attrib.get("text-anchor", "start")
                    texts.append((x, y, fs, anchor, txt))
                except ValueError:
                    pass

        for tx, ty, fs, anchor, txt in texts:
            # 找包含该文字锚点的最小外框 rect
            candidates = [r for r in rects if r[0] <= tx <= r[0] + r[2] and r[1] <= ty <= r[1] + r[3]]
            if not candidates:
                continue
            rx, ry, rw, rh = min(candidates, key=lambda r: r[2] * r[3])
            est_w = measure_hand_width(txt, fs)
            # 按对齐方式检查有效可用宽度
            if anchor == "middle":
                avail = 2 * min(tx - rx, (rx + rw) - tx)
            elif anchor == "end":
                avail = tx - rx
            else:
                avail = (rx + rw) - tx
            if avail > 0 and est_w > avail * 0.96:
                short = txt if len(txt) <= 24 else txt[:22] + "…"
                warns.append(
                    f"第 {idx} 个自定义 SVG 中文字“{short}”(font-size={int(fs)}) "
                    f"估算宽 {int(est_w)}px，接近或超出框内可用宽 {int(avail)}px；建议加宽对应 <rect> 或精简文案。"
                )
    return warns


def check_seq_actor_names(js_text: str) -> list[str]:
    """检查 guide-data.js 中 seqActors / defaultActors 角色名是否可能超出 190px 框。"""
    warns: list[str] = []
    block_m = re.search(r"seqActors\s*:\s*\{(.*?)\}", js_text, flags=re.S)
    candidates: list[str] = []
    if block_m:
        candidates.extend(re.findall(r'["\']([^"\']+)["\']', block_m.group(1)))
    def_m = re.search(r"defaultActors\s*:\s*\[(.*?)\]", js_text, flags=re.S)
    if def_m:
        candidates.extend(re.findall(r'["\']([^"\']+)["\']', def_m.group(1)))
    for name in dict.fromkeys(candidates):
        # 排除明显是对象 key 的纯英文标识符
        if re.fullmatch(r"[A-Za-z0-9_-]+", name):
            continue
        est = measure_hand_width(name, 20.0)
        if est > 180:
            warns.append(
                f"时序图角色名“{name}”估算宽 {int(est)}px，可能贴近 190px 角色框边缘；建议控制在 7~8 个汉字内。"
            )
    return warns


def emit_result(
    as_json: bool,
    stats: dict[str, int],
    errors: list[str],
    warnings: list[str],
    strict: bool,
) -> None:
    ok = len(errors) == 0 and (not strict or len(warnings) == 0)
    if as_json:
        print(
            json.dumps(
                {"ok": ok, "stats": stats, "errors": errors, "warnings": warnings},
                ensure_ascii=False,
            )
        )
    else:
        print(
            f"[SUMMARY] 章节 {stats['chapters']} 站 | 源码 {stats['sources']} 个 | "
            f"点读器 {stats['readers']} 个 | 时序图 {stats['seqs']} 个 | "
            f"日志侦探 {stats['logs']} 个 | 小测 {stats['quizzes']} 道 | "
            f"核心清单 {stats['checklist']} 条 | 试讲草稿 {stats['talks']} 个"
        )
        for w in warnings:
            print(f"[WARN] {w}")
        for e in errors:
            print(f"[ERR]  {e}")
        if not errors and not warnings:
            print("[PASS] 所有硬检查与体验体检全部通过！")
        elif not errors:
            print(f"[PASS-WITH-WARN] 无硬错误，但有 {len(warnings)} 条体验告警——请先消空 warnings 再进入浏览器验收。")
    if not ok:
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(description="手绘学习指南静态自检（errors 硬阻断 + warnings 体验告警）")
    parser.add_argument("lesson_dir", help="当前小节样例目录路径")
    parser.add_argument("--json", action="store_true", help="输出单行 JSON 体检报告")
    parser.add_argument("--strict", action="store_true", help="将 warnings 也视为失败（exit=1）")
    args = parser.parse_args()

    lesson_dir = Path(args.lesson_dir).resolve()
    guide_dir = lesson_dir / "guide"
    errors: list[str] = []
    warnings: list[str] = []
    stats = {
        "chapters": 0,
        "sources": 0,
        "readers": 0,
        "seqs": 0,
        "logs": 0,
        "quizzes": 0,
        "checklist": 0,
        "talks": 0,
    }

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
        warnings.append("guide/fonts/ 下未找到 AaManYuShouXieTi-2.ttf（仅依赖本机系统字体，换机器将静默回退楷体）")

    if errors:
        emit_result(args.json, stats, errors, warnings, args.strict)
        return

    html_text = html_path.read_text(encoding="utf-8")
    js_text = data_js_path.read_text(encoding="utf-8")
    css_text = style_path.read_text(encoding="utf-8")

    # 1. 模板占位符与默认 storageKey
    placeholders = re.findall(r"\{\{[A-Z0-9_]+\}\}", html_text)
    if placeholders:
        errors.append(f"学习指南.html 仍有未替换的模板占位符: {sorted(set(placeholders))}")

    sk_m = re.search(r'storageKey\s*:\s*["\']([^"\']+)["\']', js_text)
    if data_js_path.name == "guide-data.js":
        if not sk_m:
            errors.append("guide-data.js 缺少 storageKey 字段，请为本小节配置唯一标识（如 'lesson-ch3-01-xxx-v1'）。")
        elif sk_m.group(1) in DEFAULT_STORAGE_KEYS:
            errors.append(
                f"guide-data.js 的 storageKey='{sk_m.group(1)}' 仍是模板默认值，请改为本节唯一 ID 避免进度串台。"
            )

    # 2. 隐形教学法铁律
    for term in FORBIDDEN_META_TERMS:
        if term in html_text or term in js_text:
            errors.append(f"检测到应隐藏的方法论标签 '{term}'，请改为自然大白话表达，不要直接点破学习法称呼。")

    # 3. style.css 回归保护：禁止 checklist / talk-checks 的 label 用 flex
    if re.search(r"(?:ul\.checklist|\.talk-checks)\s+label\s*\{[^}]*display\s*:\s*(?:inline-)?flex", css_text):
        errors.append(
            "assets/style.css 中 ul.checklist label 或 .talk-checks label 使用了 flex 布局，"
            "混排 <code> 时会挤压成单字竖排！请使用最新 style.css（display: block/inline-block + absolute input）。"
        )

    # 4. 解析 HTML 组件
    inspector = GuideHTMLInspector()
    inspector.feed(html_text)

    # 4.5 字体切换组件回归检查（硬拦截）
    if "fontToggle" in inspector.all_ids:
        errors.append(
            "检测到已废弃的旧版按钮 id='fontToggle'，新版 engine.js 不再监听它；请改为 id='bodyFontToggle'（正文字体）。"
        )
    if "font-warn" in inspector.all_ids:
        errors.append(
            "检测到已废弃的 id='font-warn' 提示框（新版 engine.js 缺失手写体时静默回退楷体），请直接删除该元素。"
        )
    if (guide_dir / "assets" / "engine.js").is_file() and "bodyFontToggle" not in inspector.all_ids:
        errors.append(
            "缺少整页正文字体切换按钮 id='bodyFontToggle'，请按 assets/guide.template.html 补齐侧边栏按钮。"
        )

    # 5. 章节 ID、打卡按钮与回跳锚点检查
    valid_chapters: list[str] = []
    seen_ch: set[str] = set()
    for cid in inspector.chapters:
        if not cid:
            errors.append("存在缺少 id 属性的 <section class='chapter'>")
        elif cid in seen_ch:
            errors.append(f"重复的章节 id='{cid}'")
        else:
            seen_ch.add(cid)
            valid_chapters.append(cid)

    done_set = set(inspector.done_btns)
    for dch in inspector.done_btns:
        if dch not in seen_ch:
            errors.append(f".done-btn 的 data-ch='{dch}' 未匹配任何章节 id（可用: {valid_chapters}）")
    for cid in valid_chapters:
        if cid not in done_set:
            warnings.append(f"章节 id='{cid}' 缺少「这一章我吃透了」按钮（.done-btn[data-ch='{cid}']）")

    for target_id in inspector.jump_backs:
        if target_id not in inspector.all_ids:
            errors.append(f"回跳链接 .jump-back href='#{target_id}' 指向不存在的 id（可用章节: {valid_chapters}）")

    # 6. 解析 window.SOURCE
    source_lines: dict[str, list[str]] = {}
    if code_data_path.is_file():
        try:
            source_lines = load_window_source(code_data_path)
        except Exception as exc:
            errors.append(f"解析 code-data.js 失败: {exc}")
    elif inspector.readers:
        errors.append(f"页面包含 {len(inspector.readers)} 个 .code-reader，但缺少 assets/code-data.js")

    note_keys = extract_js_keys(js_text, "notes")
    seq_keys = extract_js_keys(js_text, "seq")
    log_keys = extract_js_keys(js_text, "logs")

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
            errors.append(f"第 {idx} 个 .code-reader 引用了不存在的 data-file='{fkey}'（可用: {sorted(source_lines)}）")
        else:
            total = len(source_lines[fkey])
            if not (1 <= ln_from <= ln_to <= total):
                errors.append(
                    f"第 {idx} 个 .code-reader ({fkey}) 行号越界: {ln_from}..{ln_to}，源码实际共 {total} 行"
                )
        if nkey and nkey not in note_keys:
            errors.append(
                f"第 {idx} 个 .code-reader 的 data-notes='{nkey}' 在 {data_js_path.name} 中未定义（可用: {sorted(note_keys)}）"
            )

    for skey in inspector.seqs:
        if skey not in seq_keys:
            errors.append(f".seq 的 data-seq='{skey}' 在 {data_js_path.name} 中未定义（可用: {sorted(seq_keys)}）")

    for lkey in inspector.logs:
        if lkey not in log_keys:
            errors.append(f".logbox 的 data-logs='{lkey}' 在 {data_js_path.name} 中未定义（可用: {sorted(log_keys)}）")

    # 7. 小测检查 + 终点站题量均衡告警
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
                errors.append(f"测验 data-q='{qid}' 的 data-ans={ans} 超出选项范围（共 {q['opts']} 项，合法索引 0..{max(q['opts'] - 1, 0)}）")
        except ValueError:
            errors.append(f"测验 data-q='{qid}' 的 data-ans='{q['ans']}' 不是整数")

    if valid_chapters and len(inspector.quizzes) >= 6:
        last_ch = valid_chapters[-1]
        final_q = sum(1 for q in inspector.quizzes if q["chapter"] == last_ch)
        if final_q / len(inspector.quizzes) > 0.5:
            warnings.append(
                f"终点站({last_ch})小测占比过高（{final_q}/{len(inspector.quizzes)} 道，超过 50%），"
                "建议把部分基础题分散到前面各站，让读者进终点站前掌握度自然达到 70%~75%。"
            )

    # 8. 精选核心清单检查（ID 唯一 + ≤6 条红线）
    seen_k: set[str] = set()
    for kid in inspector.checklist_keys:
        if not kid:
            errors.append("存在空的清单勾选 input[data-k]")
        elif kid in seen_k:
            errors.append(f"重复的清单 ID: data-k='{kid}'")
        seen_k.add(kid)

    if len(inspector.checklist_keys) > MAX_CHECKLIST_ITEMS:
        warnings.append(
            f"核心清单当前有 {len(inspector.checklist_keys)} 条（超过上限 {MAX_CHECKLIST_ITEMS} 条）；"
            "请精简为 4~6 条最硬核的通关要点，不要把细碎知识点全列成打勾表。"
        )

    # 9. 试讲草稿 ID 唯一性与匹配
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
            errors.append(f"自动保存提示 data-saved='{sid}' 未匹配任何 textarea[data-talk]（可用: {sorted(seen_talk)}）")

    # 10. SVG 水平线陷阱 + 文本宽度估算 + 时序图角色名检查
    bad_svg = re.findall(
        r'<g[^>]*filter="url\(#rough\)"[^>]*>\s*<line[^>]*y1="([^"]+)"[^>]*y2="\1"[^>]*/>\s*</g>',
        html_text + "\n" + js_text,
    )
    if bad_svg:
        errors.append("检测到水平 <line> 被单独包在 filter='url(#rough)' 中，Chromium 会将其裁剪为不可见！请改用微弧 <path>。")

    warnings.extend(check_svg_text_fit(html_text))
    warnings.extend(check_seq_actor_names(js_text))

    stats.update(
        {
            "chapters": len(valid_chapters),
            "sources": len(source_lines),
            "readers": len(inspector.readers),
            "seqs": len(inspector.seqs),
            "logs": len(inspector.logs),
            "quizzes": len(inspector.quizzes),
            "checklist": len(inspector.checklist_keys),
            "talks": len(inspector.talks),
        }
    )
    emit_result(args.json, stats, errors, warnings, args.strict)


if __name__ == "__main__":
    main()
