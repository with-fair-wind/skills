#!/usr/bin/env python3
"""写入或更新案例层文档的分析元数据（YAML frontmatter），并可按模板建出缺失的文档骨架。

用法：python stamp_kb.py <文档根> --module <模块短名|project> [选项]

  --init                  缺失的文档按 assets/ 里的模板创建
  --files a,b,...         只处理这些文档（不带 .md）；默认全部
  --status 状态           analysis_status：未开始 / 进行中 / 完成 / 未要求
  --date YYYY-MM-DD       analysis_date；默认今天
  --revision 版本         source_revision；默认取项目根的 git 短 SHA（有未提交改动加 -dirty，非 git 写 none）
  --scope "一句话范围"    analysis_scope
  --verification 级别     verified / partial / unverified
  --project 项目根        用于取版本号；默认按 文档根/../.. 推算

--module project 作用于 00-project-architecture 的三篇；否则作用于 07-module-case-studies/<模块>/ 下的 9 篇。
未给出的项保留原值；首次写入时状态为「进行中」、验证级别为 unverified。
处理模块时，模块 index.md 的「本模块文档」表会与实际存在的文档对齐：缺的补一行链接，指向不存在文件的行删掉。
"""
import argparse
import datetime
import re
import subprocess
import sys
from pathlib import Path
sys.dont_write_bytecode = True   # 不在 skill 目录里留 __pycache__

import kb_common as kb


def detect_revision(project):
    """git 短 SHA；工作区有未提交改动加 -dirty；不是 git 仓库写 none。"""
    try:
        head = subprocess.run(["git", "-C", str(project), "rev-parse", "--short", "HEAD"],
                              capture_output=True, text=True, timeout=10)
        sha = head.stdout.strip()
        if head.returncode != 0 or not sha:
            return "none"
        status = subprocess.run(["git", "-C", str(project), "status", "--porcelain"],
                                capture_output=True, text=True, timeout=10)
        return sha + ("-dirty" if status.stdout.strip() else "")
    except (OSError, subprocess.SubprocessError):
        return "none"


def frontmatter_lines(meta):
    lines = ["---"]
    for key in kb.META_KEYS:
        value = meta[key]
        if key in ("source_revision", "analysis_scope"):
            value = '"' + value.replace('"', '\\"') + '"'
        lines.append(f"{key}: {value}")
    lines.append("---")
    return lines


def sync_module_index(path, existing):
    """让模块 index.md 的「本模块文档」表与实际存在的文档一致。"""
    lines = path.read_text(encoding="utf-8").splitlines()
    start = next((i for i, line in enumerate(lines) if line.startswith("## 本模块文档")), None)
    if start is None:
        return
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    kept, listed = [], set()
    for line in lines[start + 1:end]:
        target = re.match(r"^\|\s*\[[^\]]*\]\(([^)]+)\)", line)
        if target:
            if target.group(1).strip() in existing:      # 指向不存在文件的行直接丢弃
                kept.append(line)
                listed.add(target.group(1).strip())
            continue
        kept.append(line)
    last_row = max((i for i, line in enumerate(kept) if line.startswith("|")), default=len(kept) - 1)
    for name in kb.MODULE_DOCS:
        if name != "index.md" and name in existing and name not in listed:
            last_row += 1
            kept.insert(last_row, f"| [{name}]({name}) | {kb.MODULE_DOC_QUESTIONS.get(name, '')} | 进行中 |")
    lines[start + 1:end] = kept
    kb.write_text_lf(path, "\n".join(lines) + "\n")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="写入或更新案例层文档的分析元数据")
    ap.add_argument("root", help="文档根")
    ap.add_argument("--module", required=True, help="模块短名，或 project")
    ap.add_argument("--init", action="store_true", help="缺失的文档按模板创建")
    ap.add_argument("--files", default="", help="只处理这些文档，逗号分隔，不带 .md")
    ap.add_argument("--status", choices=kb.STATUS_WORDS)
    ap.add_argument("--date")
    ap.add_argument("--revision")
    ap.add_argument("--scope")
    ap.add_argument("--verification", choices=kb.VERIFICATION_WORDS)
    ap.add_argument("--project", help="项目根（取版本号用）")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"[FAIL] 文档根不存在: {args.root}")
        return 1
    if args.date:
        try:
            datetime.date.fromisoformat(args.date)
        except ValueError:
            print(f"[FAIL] --date 应为 YYYY-MM-DD: {args.date}")
            return 1
    project = Path(args.project).resolve() if args.project else root.parent.parent
    revision = args.revision or detect_revision(project)
    assets = kb.skill_dir() / "assets"

    if args.module == "project":
        base = root / "00-project-architecture"
        names = kb.PROJECT_DOCS
    else:
        base = root / "07-module-case-studies" / args.module
        names = kb.MODULE_DOCS
    templates = {name: "module-index-template.md" if name == "index.md" else name[:-3] + "-template.md"
                 for name in names}
    wanted = {name.strip() for name in args.files.split(",") if name.strip()}
    touched = 0

    for name in names:
        if wanted and name[:-3] not in wanted:
            continue
        path = base / name
        if not path.exists():
            if not args.init:
                print(f"[SKIP] {path.relative_to(root).as_posix()} 不存在（要按模板创建请加 --init）")
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            kb.write_text_lf(path, (assets / templates[name]).read_text(encoding="utf-8"))
            print(f"[INIT] {path.relative_to(root).as_posix()}")
        _, rest = kb.split_frontmatter(path.read_text(encoding="utf-8"))
        old_text = path.read_text(encoding="utf-8")
        front, rest = kb.split_frontmatter(old_text)
        old = kb.parse_meta(front) if front is not None else {}
        meta = {
            "module": args.module,
            "analysis_status": args.status or old.get("analysis_status") or "进行中",
            "analysis_date": args.date or old.get("analysis_date") or datetime.date.today().isoformat(),
            "source_revision": args.revision or old.get("source_revision") or revision,
            "analysis_scope": args.scope if args.scope is not None else old.get("analysis_scope", ""),
            "verification_status": args.verification or old.get("verification_status") or "unverified",
        }
        # 写回时把换行统一成 LF：代理可能用 CRLF 保存，混用会让知识库的 diff 充满噪声
        kb.write_text_lf(path, "\n".join(frontmatter_lines(meta)) + "\n" + rest)
        touched += 1
        print(f"[STAMP] {path.relative_to(root).as_posix()}  {meta['analysis_status']}  {meta['verification_status']}")

    if args.module != "project" and (base / "index.md").exists():
        existing = {name for name in kb.MODULE_DOCS if (base / name).exists()}
        sync_module_index(base / "index.md", existing)

    print(f"[DONE] 处理 {touched} 个文件，source_revision={revision}")
    return 0 if touched else 1


if __name__ == "__main__":
    sys.exit(main())
