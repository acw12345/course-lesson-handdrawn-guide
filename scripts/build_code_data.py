"""从当前小节的真实源码文件自动生成 guide/assets/code-data.js。

用法：
  python build_code_data.py <lesson_dir> server=server.py client=client.py
  # 若不写 key=，默认用文件主名（如 server.py -> key="server"；同名冲突时用相对路径）
  python build_code_data.py <lesson_dir> server.py client.py --print-lines

为什么要生成 JS 而不是在浏览器里 fetch()？
  因为用户通常会直接双击打开 file:///.../学习指南.html，浏览器对 file:// 的 fetch 有 CORS 限制；
  通过 <script src="assets/code-data.js"> 挂载 window.SOURCE，双击离线 100% 稳定可用。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def parse_file_spec(lesson_dir: Path, spec: str) -> tuple[str, Path]:
    if "=" in spec:
        key, rel = spec.split("=", 1)
        key = key.strip()
        path = Path(rel.strip())
    else:
        path = Path(spec.strip())
        key = path.stem

    full = path if path.is_absolute() else (lesson_dir / path)
    full = full.resolve()
    if not full.is_file():
        raise FileNotFoundError(f"找不到源码文件: {full}")
    return key, full


def main() -> None:
    parser = argparse.ArgumentParser(description="生成 guide/assets/code-data.js")
    parser.add_argument("lesson_dir", help="当前小节样例目录路径")
    parser.add_argument("files", nargs="+", help="要打包的源码文件，支持 key=path 或 path")
    parser.add_argument("--print-lines", action="store_true", help="输出每个文件的带行号预览，方便核对 NOTES 行号")
    args = parser.parse_args()

    lesson_dir = Path(args.lesson_dir).resolve()
    out_file = lesson_dir / "guide" / "assets" / "code-data.js"
    out_file.parent.mkdir(parents=True, exist_ok=True)

    source_map: dict[str, str] = {}
    for spec in args.files:
        try:
            key, path = parse_file_spec(lesson_dir, spec)
        except FileNotFoundError as exc:
            print(f"[ERR] {exc}", file=sys.stderr)
            sys.exit(1)

        if key in source_map:
            print(f"[ERR] 重复的源码键名 '{key}'，请使用 key=path 显式区分", file=sys.stderr)
            sys.exit(1)

        content = path.read_text(encoding="utf-8-sig")
        source_map[key] = content
        lines = content.replace("\r\n", "\n").splitlines()
        print(f"[OK] {key} <- {path.name} ({len(lines)} 行)")
        if args.print_lines:
            for idx, line in enumerate(lines, 1):
                print(f"  {key}:{idx:03d} | {line}")

    payload = (
        "// 自动由 build_code_data.py 从真实源码生成，保证点读器与真实行号完全一致\n"
        "window.SOURCE = " + json.dumps(source_map, ensure_ascii=False, indent=2) + ";\n"
    )
    out_file.write_text(payload, encoding="utf-8")
    print(f"[DONE] 已写入 {out_file}")


if __name__ == "__main__":
    main()
