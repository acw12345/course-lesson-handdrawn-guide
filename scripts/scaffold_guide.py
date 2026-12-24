"""一键初始化某小节的手绘学习指南目录（guide/）。

用法：
  python scaffold_guide.py <lesson_dir> [--force]

功能：
  1. 创建 <lesson_dir>/guide/{assets,fonts}/
  2. 复制通用手绘样式 style.css 与可复用交互引擎 engine.js
  3. 仅当目标不存在（或指定 --force）时，生成 guide-data.js 与 学习指南.html 骨架
  4. 自动查找系统或工作区内的 AaManYuShouXieTi-2.ttf 并复制到 guide/fonts/
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = SKILL_ROOT / "assets"
FONT_NAME = "AaManYuShouXieTi-2.ttf"


def find_font(lesson_dir: Path) -> Path | None:
    candidates: list[Path] = []
    local_app = os.environ.get("LOCALAPPDATA")
    if local_app:
        candidates.append(Path(local_app) / "Microsoft" / "Windows" / "Fonts" / FONT_NAME)
    windir = os.environ.get("WINDIR", r"C:\Windows")
    candidates.append(Path(windir) / "Fonts" / FONT_NAME)
    candidates.append(ASSETS_DIR / FONT_NAME)

    # 也在工作区向上 3 层内搜寻已有章节复制过的字体
    search_root = lesson_dir.resolve()
    for _ in range(3):
        if search_root.parent == search_root:
            break
        search_root = search_root.parent
    for found in search_root.rglob(FONT_NAME):
        candidates.append(found)
        break

    for path in candidates:
        if path.is_file():
            return path
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description="初始化手绘风学习指南目录")
    parser.add_argument("lesson_dir", help="当前小节样例目录路径")
    parser.add_argument("--force", action="store_true", help="覆盖已有的 学习指南.html 和 guide-data.js")
    args = parser.parse_args()

    lesson_dir = Path(args.lesson_dir).resolve()
    guide_dir = lesson_dir / "guide"
    assets_out = guide_dir / "assets"
    fonts_out = guide_dir / "fonts"
    assets_out.mkdir(parents=True, exist_ok=True)
    fonts_out.mkdir(parents=True, exist_ok=True)

    # 1. 通用样式与引擎始终保持最新
    shutil.copy2(ASSETS_DIR / "style.css", assets_out / "style.css")
    shutil.copy2(ASSETS_DIR / "engine.js", assets_out / "engine.js")
    print(f"[OK] 已复制 style.css 和 engine.js -> {assets_out}")

    # 2. 模板文件按需生成，避免误覆盖已写好的内容
    guide_data_out = assets_out / "guide-data.js"
    if args.force or not guide_data_out.exists():
        shutil.copy2(ASSETS_DIR / "guide-data.template.js", guide_data_out)
        print(f"[OK] 已生成模板 {guide_data_out}")
    else:
        print(f"[SKIP] 已存在，未覆盖: {guide_data_out}")

    html_out = guide_dir / "学习指南.html"
    if args.force or not html_out.exists():
        shutil.copy2(ASSETS_DIR / "guide.template.html", html_out)
        print(f"[OK] 已生成模板 {html_out}")
    else:
        print(f"[SKIP] 已存在，未覆盖: {html_out}")

    # 3. 字体文件
    font_dst = fonts_out / FONT_NAME
    if font_dst.is_file():
        print(f"[SKIP] 字体已存在: {font_dst}")
    else:
        src_font = find_font(lesson_dir)
        if src_font:
            shutil.copy2(src_font, font_dst)
            print(f"[OK] 已复制字体 {src_font} -> {font_dst}")
        else:
            print(f"[WARN] 未自动找到 {FONT_NAME}，请手动将其放入 {fonts_out}", file=sys.stderr)


if __name__ == "__main__":
    main()
