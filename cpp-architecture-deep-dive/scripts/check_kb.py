#!/usr/bin/env python3
"""知识库一致性检查。

用法：python check_kb.py <文档根> [--project <项目根>]

六项检查：链接可达 / 已入索引 / 类型标注 / 元数据 / 实现有证据 / 双向关联。
带 --project 时加第七项「证据有效」：案例层文档里的 路径:行号 必须指向项目里存在的文件，行号不越界。
每项通过输出一行 `[PASS] <检查名>: <数量> 项`；失败逐文件输出
`[FAIL] <检查名> <相对路径>: <原因>`。有任何 FAIL 退出码 1，否则 0。
"""
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True   # 不在 skill 目录里留 __pycache__

import kb_common as kb

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CHECKS = ("链接可达", "已入索引", "类型标注", "元数据", "实现有证据", "双向关联", "证据有效")
USAGE = "用法: python check_kb.py <文档根> [--project <项目根>]"


def nearest_index(path, root):
    start = path.parent.parent if path.name == "index.md" else path.parent
    dirs = sorted({start, *start.parents}, key=lambda d: len(d.parts), reverse=True)
    for d in dirs:
        if d != root and root not in d.parents:
            continue
        candidate = d / "index.md"
        if candidate.exists():
            return candidate
    return None


def check_meta(parts, text, fail, rel):
    """元数据：案例层文档开头六个键齐全、取值合法。"""
    front, _ = kb.split_frontmatter(text)
    if front is None:
        fail("元数据", rel, "缺少分析元数据（用 stamp_kb.py 写入）")
        return
    meta = kb.parse_meta(front)
    missing = [k for k in kb.META_KEYS if not meta.get(k)]
    if missing:
        fail("元数据", rel, "缺少键或取值为空: " + ", ".join(missing))
        return
    if meta["analysis_status"] not in kb.STATUS_WORDS:
        fail("元数据", rel, f"analysis_status 应为 {' / '.join(kb.STATUS_WORDS)}，实为 {meta['analysis_status']}")
    if not DATE_RE.match(meta["analysis_date"]):
        fail("元数据", rel, f"analysis_date 应为 YYYY-MM-DD，实为 {meta['analysis_date']}")
    if meta["verification_status"] not in kb.VERIFICATION_WORDS:
        fail("元数据", rel, f"verification_status 应为 {' / '.join(kb.VERIFICATION_WORDS)}，实为 {meta['verification_status']}")
    want = "project" if parts[0].startswith("00-") else parts[1]
    if meta["module"] != want:
        fail("元数据", rel, f"module 应为 {want}，实为 {meta['module']}")


def check_evidence(parts, text, project, line_counts, fail, rel, count):
    """证据有效：案例层文档里的 路径:行号 指向存在的文件，行号不越界。"""
    for m in kb.EVIDENCE_PATH.finditer(kb.strip_fences(text)):
        path, start, end = m.group(1), m.group(2), m.group(3)
        if not start:
            continue   # 没有行号的文件名只是提及，不是证据（证据格式是 路径:行号）
        count["证据有效"] += 1
        target = project / path
        if not target.is_file():
            fail("证据有效", rel, f"证据文件不存在: {path}")
            continue
        if path not in line_counts:
            line_counts[path] = len(target.read_text(encoding="utf-8", errors="replace").splitlines())
        total = line_counts[path]
        first, last = int(start), int(end or start)
        if not (1 <= first <= last <= total):
            shown = f"{path}:{start}" + (f"-{end}" if end else "")
            fail("证据有效", rel, f"行号超出范围（文件共 {total} 行）: {shown}")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    args = sys.argv[1:]
    project = None
    if "--project" in args:
        i = args.index("--project")
        if i + 1 >= len(args):
            print(f"[FAIL] {USAGE}")
            return 1
        project = Path(args[i + 1]).resolve()
        del args[i:i + 2]
    if len(args) != 1:
        print(f"[FAIL] {USAGE}")
        return 1
    root = Path(args[0]).resolve()   # 统一成绝对路径：rglob 的键与 resolve() 后的目标必须同源
    if not root.is_dir():
        print(f"[FAIL] 文档根不存在: {args[0]}")
        return 1
    if project is not None and not project.is_dir():
        print(f"[FAIL] 项目根不存在: {project}")
        return 1

    active = CHECKS if project is not None else CHECKS[:6]
    fails = {name: [] for name in CHECKS}
    counts = {name: 0 for name in CHECKS}

    def fail(check, rel, reason):
        fails[check].append(f"[FAIL] {check} {rel}: {reason}")

    files = kb.collect_markdown_files(root)
    texts = {p: p.read_text(encoding="utf-8", errors="replace") for p in files}
    link_texts = {p: kb.strip_fences(t) for p, t in texts.items()}
    rest = {p: kb.split_frontmatter(t)[1] for p, t in texts.items()}
    rel = {p: p.relative_to(root).as_posix() for p in files}
    parts = {p: p.relative_to(root).parts for p in files}
    readme = root / "README.md"

    # 1 链接可达：相对链接目标必须解析到存在的文件
    resolved = {}
    for p in files:
        for t in kb.link_targets(link_texts[p]):
            counts["链接可达"] += 1
            if (p, t) not in resolved:
                target = (p.parent / t).resolve()
                resolved[(p, t)] = target if target.is_file() else None
            if resolved[(p, t)] is None:
                fail("链接可达", rel[p], f"链接目标不存在: {t}")

    def links_to(src, dst):
        dst_path = dst.resolve()
        return any(resolved.get((src, t)) == dst_path for t in kb.link_targets(link_texts[src]))

    # 2 已入索引：编号目录根的 index.md 被 README 链接，其余被最近上级 index.md 链接
    for p in files:
        if p == readme:
            continue
        counts["已入索引"] += 1
        if len(parts[p]) == 2 and parts[p][1] == "index.md":
            if not (readme.exists() and links_to(readme, p)):
                fail("已入索引", rel[p], "未被文档根 README.md 链接")
            continue
        idx = nearest_index(p, root)
        if idx is None:
            fail("已入索引", rel[p], "找不到上级 index.md")
        elif not links_to(idx, p):
            fail("已入索引", rel[p], f"未被 {idx.relative_to(root).as_posix()} 链接")

    # 3 类型标注：frontmatter 之后、标题下的类型行，取值必须与目录规则一致
    for p in files:
        if p == readme or p.name == "index.md" or parts[p][0] == "99-references":
            continue
        counts["类型标注"] += 1
        if len(parts[p]) == 1:
            fail("类型标注", rel[p], "文档根下只允许 README.md")
            continue
        matched = None
        for line in rest[p].splitlines()[:6]:
            matched = kb.TYPE_LINE.match(line)
            if matched:
                break
        if not matched:
            fail("类型标注", rel[p], "标题下前 6 行没有类型标注行")
            continue
        if parts[p][0].startswith(("00-", "07-")):
            want = "分析评价" if p.name == "design-review.md" else "项目实现"
        else:
            want = "通用原理"
        if matched.group(1) != want:
            fail("类型标注", rel[p], f"类型应为 {want}，实为 {matched.group(1)}")

    # 4 元数据
    for p in files:
        if kb.needs_meta(parts[p]):
            counts["元数据"] += 1
            check_meta(parts[p], texts[p], fail, rel[p])

    # 5 实现有证据：项目实现文档至少一处 路径:行号
    for p in files:
        if p == readme or p.name == "index.md":
            continue
        if parts[p][0].startswith(("00-", "07-")) and not (parts[p][0].startswith("07-") and p.name == "design-review.md"):
            counts["实现有证据"] += 1
            if not kb.EVIDENCE.search(texts[p]):
                fail("实现有证据", rel[p], "没有任何 路径:行号 形式的证据")

    # 6 双向关联：案例层链接知识层文档时，对方必须有指回的链接
    knowledge = tuple(f"{i:02d}-" for i in range(1, 7))
    for p in files:
        if not kb.is_case_layer(parts[p]):
            continue
        for t in kb.link_targets(link_texts[p]):
            dst = resolved.get((p, t))
            if dst is None:
                continue
            try:
                dparts = dst.relative_to(root).parts
            except ValueError:
                continue
            if dparts and dparts[0].startswith(knowledge):
                counts["双向关联"] += 1
                if not links_to(dst, p):
                    attempted = any(resolved.get((dst, t)) is None and Path(t).name == p.name
                                    for t in kb.link_targets(link_texts[dst]))
                    why = "回链目标不可达（相对路径写错）" if attempted else "没有指回本文的链接"
                    fail("双向关联", rel[p], f"{dst.relative_to(root).as_posix()} {why}")

    # 7 证据有效（仅带 --project 时）：案例层全部文件，含模块 index.md 的发现清单
    if project is not None:
        line_counts = {}
        for p in files:
            if kb.is_case_layer(parts[p]):
                check_evidence(parts[p], texts[p], project, line_counts, fail, rel[p], counts)

    exit_code = 0
    for name in active:
        for line in fails[name]:
            print(line)
            exit_code = 1
        if not fails[name]:
            print(f"[PASS] {name}: {counts[name]} 项")
    crlf = sum(1 for p in files if b"\r\n" in p.read_bytes())
    if crlf:
        print(f"[INFO] 换行符: {crlf} 个文件是 CRLF，与模板的 LF 不一致，建议统一为 LF")

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
