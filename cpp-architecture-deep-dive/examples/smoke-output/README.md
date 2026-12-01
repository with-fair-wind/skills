# C++ 工程技术知识库

## 这是什么

这是 smoke_renderer（渲染样例工程）的工程技术知识库，写给会 C++ 但没读过这个项目代码的工程师。知识分三层：通用原理（01–06）、领域原理（06）、本项目做法（00、07），一条原理只写一份。按「类型标注行 + 证据格式 + 待确认」的规则维护，收口前跑 `check_kb.py`。

## 三层结构

| 目录 | 放什么 | 入口 |
|---|---|---|
| 00-project-architecture | 项目整体架构 | [index](00-project-architecture/index.md) |
| 01-architecture-design | 架构原则与风格 | [index](01-architecture-design/index.md) |
| 02-design-patterns | 设计模式 | [index](02-design-patterns/index.md) |
| 03-data-structures | 数据结构 | [index](03-data-structures/index.md) |
| 04-algorithms | 算法 | [index](04-algorithms/index.md) |
| 05-modern-cpp | 现代C++ 语言技巧 | [index](05-modern-cpp/index.md) |
| 06-technical-domains | 领域原理（graphics、geometry、interaction、database） | [index](06-technical-domains/index.md) |
| 07-module-case-studies | 模块案例（真实项目） | [index](07-module-case-studies/index.md) |
| 99-references | 源码索引与术语表 | [index](99-references/index.md) |

## 怎么读

- 按模块：从「模块总览」进某个模块的 `index.md`，10 分钟读懂它。
- 按技术：从 02–05 的分类索引进某篇通用原理，再跳到「本项目中的应用」。
- 按问题：从 `99-references/glossary.md` 查术语，顺着链接找原理与案例。

## 模块总览

| 模块 | 一句话说明 | 入口 | 状态 |
|---|---|---|---|
| graphics | smoke_renderer 渲染模块：剔除、排序键打包、跨线程命令提交、后端抽象 | [graphics](07-module-case-studies/graphics/index.md) | 完成（2026-11-30） |

## 写作约定

类型标注行（`> 类型：通用原理/项目实现/分析评价`）、证据格式（`` `路径:行号`（`符号`）``）、`[推断]` 与 `## 待确认` 的用法，见各 skill 的 `references/knowledge-base.md` 与 `references/writing-standard.md`。

## 维护

一致性检查：`python <skill>/scripts/check_kb.py <文档根> --project <项目根>`，全部 PASS 才算收口；没有 Python 按 `references/checklist.md` 手工核对。
