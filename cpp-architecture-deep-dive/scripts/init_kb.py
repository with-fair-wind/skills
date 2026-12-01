#!/usr/bin/env python3
"""初始化知识库骨架：README、九个编号目录的 index.md、99-references 两篇。

用法：python init_kb.py <文档根> [--force]

只补缺失文件，从不覆盖已有文件。文档根已初始化时直接跳过；加 --force 则继续补缺。
00 的三篇与各模块文档集不在这里建：它们带分析内容，由 stamp_kb.py --init 按模板建、由分析填写。
"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True   # 不在 skill 目录里留 __pycache__

import kb_common as kb


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    args = [a for a in sys.argv[1:] if a != "--force"]
    force = "--force" in sys.argv[1:]
    if len(args) != 1:
        print("用法: python init_kb.py <文档根> [--force]")
        return 1
    root = Path(args[0]).resolve()
    assets = kb.skill_dir() / "assets"

    def template(name):
        return (assets / name).read_text(encoding="utf-8")

    if (root / "README.md").exists() and not force:
        print("[SKIP] 文档根已初始化；要补缺失文件请加 --force")
        return 0

    created = []

    def write(rel, text):
        path = root / rel
        if path.exists():
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        kb.write_text_lf(path, text)
        created.append(rel)

    write("README.md", template("kb-readme-template.md"))
    index_text = template("category-index-template.md")
    for category in kb.CATEGORIES:
        text = index_text
        if category == "07-module-case-studies":
            text = text.replace("| 文档 | 一句话说明 | 来源模块 |", "| 模块 | 一句话说明 | 入口 |")
        if category == "99-references":   # 两篇免标注文档必须在初始化时就入索引
            text = text.replace("| 文档 | 一句话说明 | 来源模块 |\n|---|---|---|",
                                "| 文档 | 一句话说明 | 来源模块 |\n|---|---|---|\n"
                                "| [glossary.md](glossary.md) | 术语表 | — |\n"
                                "| [source-index.md](source-index.md) | 源码索引 | — |")
        write(f"{category}/index.md", text)
    write("99-references/glossary.md", template("glossary-template.md"))
    write("99-references/source-index.md", template("source-index-template.md"))

    for rel in created:
        print(f"[INIT] {rel}")
    print(f"[DONE] 新建 {len(created)} 个文件" if created else "[DONE] 无缺失文件")
    return 0


if __name__ == "__main__":
    sys.exit(main())
