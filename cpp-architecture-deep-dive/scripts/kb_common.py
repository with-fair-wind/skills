"""知识库脚本共用：常量、文件遍历、链接与元数据解析。

被 check_kb.py / init_kb.py / stamp_kb.py 导入，不单独运行。
"""
import re
from pathlib import Path
from urllib.parse import unquote

CATEGORIES = (
    "00-project-architecture",
    "01-architecture-design",
    "02-design-patterns",
    "03-data-structures",
    "04-algorithms",
    "05-modern-cpp",
    "06-technical-domains",
    "07-module-case-studies",
    "99-references",
)
MODULE_DOC_QUESTIONS = {
    "architecture.md": "模块怎么分层、依赖朝哪流、边界在哪",
    "core-abstractions.md": "核心抽象各自是谁、谁创建谁销毁",
    "execution-flow.md": "关键流程怎么走",
    "design-patterns.md": "用了哪些协作方式、代价是什么",
    "algorithms.md": "哪些算法决定结果或成本",
    "data-structures.md": "数据为什么这样组织",
    "cpp-design.md": "哪些 C++ 选择影响设计",
    "design-review.md": "设计好不好、替代方案是什么",
}
PROJECT_DOCS = ("overall-architecture.md", "module-overview.md", "dependency-graph.md")
MODULE_DOCS = (
    "index.md", "architecture.md", "core-abstractions.md", "execution-flow.md",
    "design-patterns.md", "algorithms.md", "data-structures.md", "cpp-design.md",
    "design-review.md",
)
META_KEYS = ("module", "analysis_status", "analysis_date", "source_revision",
             "analysis_scope", "verification_status")
STATUS_WORDS = ("未开始", "进行中", "完成", "未要求")
VERIFICATION_WORDS = ("verified", "partial", "unverified")

MARKDOWN_LINK = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
TYPE_LINE = re.compile(r"^> 类型：(通用原理|项目实现|分析评价)")
# 实现有证据（下限检查）：任何带扩展名且不是 .md 的路径样子的 token
EVIDENCE = re.compile(r"(?<![\w.])[A-Za-z_][\w./\\-]*\.(?!md\b)[A-Za-z0-9]{1,8}(?::L?\d+)?")
# 证据有效（带 --project）：白名单扩展名的源码/构建文件，可带 :行号 或 :起-止
SOURCE_EXT = ("h|hpp|hxx|hh|c|cc|cpp|cxx|inl|ixx|cppm|glsl|vert|frag|geom|comp|txt|cmake|"
              "json|xml|vcxproj|props|pro|pri|qml|ui|rc|idl|proto|py|lua|s|asm")
EVIDENCE_PATH = re.compile(
    r"(?<![\w.])([A-Za-z_][\w./\\-]*\.(?:" + SOURCE_EXT + r"))(?::L?(\d+)(?:-(\d+))?)?(?![A-Za-z0-9_])")
EXTERNAL = ("http://", "https://", "mailto:")
SKIP_DIR_SUFFIX = (".migrated", ".bak")


def skill_dir():
    return Path(__file__).resolve().parent.parent


def write_text_lf(path, text):
    """以 UTF-8、LF 换行写入。Windows 上 Path.write_text 默认会把换行写成 CRLF，这里显式关掉转换。"""
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text.replace("\r\n", "\n"))


def collect_markdown_files(root):
    files = []
    for path in sorted(root.rglob("*.md")):
        rel = path.relative_to(root)
        if any(part.startswith(".") or part.endswith(SKIP_DIR_SUFFIX) for part in rel.parts):
            continue
        files.append(path)
    return files


def link_targets(text):
    """产出文档里每个相对链接的目标（已去锚点、已解码）；跳过外部链接与纯锚点。"""
    for raw in MARKDOWN_LINK.findall(text):
        target = raw.strip()
        if target.startswith("<") and target.endswith(">"):
            target = target[1:-1].strip()
        target = target.split("#", 1)[0].strip()
        if not target or target.startswith("#") or target.startswith(EXTERNAL):
            continue
        yield unquote(target)


def strip_fences(text):
    """去掉围栏代码块：代码示例里的链接与路径样子的文本不参与链接类、证据类检查。"""
    out = []
    fenced = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
            out.append("")
            continue
        out.append("" if fenced else line)
    return "\n".join(out)


def split_frontmatter(text):
    """返回 (frontmatter 行列表或 None, 其后的正文)。frontmatter 必须从第 1 行的 --- 开始。"""
    lines = text.splitlines(keepends=True)
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                return [l.rstrip("\r\n") for l in lines[1:i]], "".join(lines[i + 1:])
        return [l.rstrip("\r\n") for l in lines[1:]], ""
    return None, text


def parse_meta(lines):
    meta = {}
    for line in lines:
        m = re.match(r"^([A-Za-z_]+):\s*(.*)$", line)
        if m:
            meta[m.group(1)] = m.group(2).strip().strip('"').strip("'")
    return meta


def needs_meta(parts):
    """需要分析元数据的文件：00 下的三篇（不含 index.md），以及 07/<模块>/ 下的全部文件（含 index.md）。"""
    if parts[0].startswith("00-"):
        return len(parts) == 2 and parts[1] != "index.md"
    if parts[0].startswith("07-"):
        return len(parts) == 3
    return False


def is_case_layer(parts):
    return parts[0].startswith(("00-", "07-"))
