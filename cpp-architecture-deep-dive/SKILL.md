---
name: cpp-architecture-deep-dive
description: 分析大型 C++ 项目里的一个模块（渲染、几何、交互、数据库、存储、事务、UI 等），产出清晰易懂的中文梳理文档，覆盖架构、设计模式、算法、数据结构、现代 C++ 五个视角，并沉淀到 docs/technical-analysis 三层知识库（通用技术知识 / 技术领域 / 模块案例）。只要用户想分析、梳理、读懂、总结或研究某个 C++ 模块、引擎、子系统是怎么设计和实现的，就用本 skill，即使没说「架构」二字，例如「分析 graphics 显示引擎」「梳理 X 引擎的实现」「看看这个模块用了什么设计模式和数据结构」。业务逻辑只作上下文。
---

# C++ 模块架构深度分析

## 目标

读一个既有 C++ 项目的模块，产出五个视角（架构、设计模式、算法、数据结构、现代 C++）的文档，整篇都要写得清楚易懂：通用原理进知识层（01–06），本项目做法进案例层（00、07），原理只存一份。

## 适用 / 不适用

适用于：读懂并梳理既有模块；把旧结构文档接入现行知识库结构。
不适用于：设计新模块、代码评审、业务功能说明。

## 输入

| 参数 | 含义 | 默认 | 缺失时 |
|---|---|---|---|
| 模块 | 模块名或目录提示 | 无，必填 | 按目录名、构建目标、类名搜关键词；唯一候选 → 直接用；多候选 → 列出路径、代码量、入口文件请用户选；无候选 → 请用户给路径 |
| 项目根 | 代码仓库根 | `git rev-parse --show-toplevel`，失败则取 cwd | — |
| 重点 | 五视角子集 | 全部五个 | — |
| 文档根 | 知识库目录 | `<项目根>/docs/technical-analysis`，不存在则创建 | — |
| 技术领域 | `domains/` 里匹配的插件 | 按下面的路由表推断 | 无匹配 → 不加载 |

领域路由：把模块名与模块根路径的各级目录名，对小写关键词做不区分大小写的子串匹配，命中几行就加载几行。

- `graphics`、`render`、`显示`、`渲染`、`gpu`、`opengl`、`directx`、`vulkan`、`d3d` → `domains/rendering-engine.md`
- `geometry`、`geometric`、`几何`、`拓扑`、`求交`、`布尔` → `domains/geometry-engine.md`
- `interaction`、`交互`、`拾取`、`pick`、`事件`、`状态机`、`ui`、`界面`、`widget`、`qml` → `domains/interaction-engine.md`
- `database`、`存储`、`事务`、`storage`、`transaction`、`sql`、`持久化`、`日志`、`恢复` → `domains/database-engine.md`

路由表是开放清单。首见清单外的领域：分析结束时按 `domains/_template.md` 补一份 `domains/<领域>-engine.md`（只写「该查什么、主流做法有哪些」），同步在上面的路由表增一行关键词映射，并在 `references/knowledge-base.md` 的词表补上领域名。

## 铁律

1. 清楚易懂：所有产出按 `references/writing-standard.md` 写——整篇都要让没接触过这个模块的工程师读得懂，而不是只在开头加一句通俗解释。
2. 证据：案例层（00、07）每条结论带 `路径:行号`（`符号`）；代码里读不出来的设计意图标 `[推断]`；查不清的写进该文档的 `## 待确认`，并写明需要什么才能确认；禁止编造。
3. 取舍：只看五个视角。业务代码最多写一句上下文并标注「业务上下文」；CAD 机制本身不展开，只在它是某项工程设计的动机时写那一句动机；模块外的代码读到协作契约为止。
4. 知识只写一份：通用原理进知识层（01–06）且只链接不贴项目代码；项目做法进案例层（00、07）；去向按 `references/knowledge-base.md` 的三问路由。
5. 进度落盘：每完成一篇文档、每新增一批发现，立即更新模块 `index.md` 的进度表和发现清单；中断后重跑从第一篇未完成的文档接着做。
6. 只读源码：不修改、不格式化、不构建项目代码；只写文档根。
7. 收口必检：交付前运行 `python <skill>/scripts/check_kb.py <文档根> --project <项目根>`，全部 PASS 才算完成；随后用 `scripts/stamp_kb.py` 把状态记为「完成」并写入验证级别（规则见 `references/knowledge-base.md` 的「分析元数据」）。没有 Python 时按 `references/checklist.md` 手工逐项核对，并声明「未经脚本检查」。

## 流程

| 步 | 做什么 | 产出 | 完成标志 |
|---|---|---|---|
| 0 加载 | 读 `references/knowledge-base.md`、`references/writing-standard.md`、命中的 `domains/*.md`；读文档根已有的 `README.md`、`00-project-architecture/module-overview.md`、`99-references/glossary.md`、`99-references/source-index.md`；发现旧结构目录时先按「旧结构接入」处理完 | — | 知道知识库里已有什么、缺什么 |
| 1 定界 | 定位模块根目录、构建目标、public 与 internal 头文件、入口符号、子目录职责与代码量、第三方与生成代码；判断该模块是否已有案例目录（有即续做：按 `references/knowledge-base.md` 的「续做前复核」检查源码变化）。文档根没有 `README.md` 时运行 `python <skill>/scripts/init_kb.py <文档根>`；再用 `python <skill>/scripts/stamp_kb.py <文档根> --module project --init --scope "<项目范围>"` 与 `--module <模块> --init --scope "<一句话范围>"` 建出 00 三篇与模块文档集的骨架（`重点` 是子集时加 `--files`） | 更新 `00-project-architecture/module-overview.md` 该模块行与 `99-references/source-index.md` 该模块节；`07-module-case-studies/<模块>/index.md` 已建出 | 模块边界唯一 |
| 2 骨架，自顶向下 | 从一个实际使用方读起：入口、初始化与销毁、主循环或核心调用链、线程模型；列核心抽象清单（判据：出现在 public 头文件，或被 ≥3 处依赖，或是执行流程的必经节点） | `architecture.md`；`execution-flow.md`（先写 1–2 条主流程）；`core-abstractions.md` 的总览表 | 三篇都有内容且带证据 |
| 3 深读，自底向上 | 对每个核心抽象或子系统，按 `重点` 读对应 `references/lens-*.md` 并找证据 | 发现逐条追加到模块 `index.md` 的发现清单 | 每个核心抽象都被所选视角过一遍，或明确记为「不涉及（已查：范围）」 |
| 4 成文 | 把发现清单按视角展开成正文，每篇套 `assets/` 里同名模板 | `core-abstractions.md` 正文、`design-patterns.md`、`algorithms.md`、`data-structures.md`、`cpp-design.md`；补全 `execution-flow.md` | 每篇符合模板 |
| 5 提炼 | 对发现清单里每个通用概念走三问路由 | 复用或新建知识层文档并回链；新术语登记 `99-references/glossary.md` | 每个概念都有去向 |
| 6 评价 | 基于 Step 2–4 的事实写评价 | `design-review.md` | 评价与事实分开写 |
| 7 收口 | 更新各分类 `index.md`、`07-module-case-studies/index.md`、文档根 `README.md` 模块总览、`00-project-architecture/` 三篇的受影响部分；铁律 7 的检查通过后运行 `python <skill>/scripts/stamp_kb.py <文档根> --module <模块> --status 完成 --verification <级别>`（00 三篇用 `--module project`） | — | 铁律 7 通过，模块 `index.md` 进度全部为「完成」 |

`重点` 只选了部分视角时，Step 3–4 只跑所选视角；未选视角对应的文档不创建，模块 `index.md` 进度表标「未要求」。

五个视角之外的关注点按「新视角的落法」处理：先试知识层（写进 01–06 对应分类的原理文档）；再试现有文档的固定节（例如并发进 `cpp-design.md` 的「并发」节）；两处都装不下，才在模块文档集新增固定文档，并同时补 `assets/` 模板、更新 `references/knowledge-base.md` 的文档集清单。

## 并行策略

运行环境支持子代理时，Step 2 得到核心抽象清单后，按子系统或核心抽象分组，每组派一个只读子代理做 Step 3，全部在同一次派发里发出。任务书必含五样：范围路径；要套用的 lens 文件路径；发现清单的记录格式；证据规则与取舍规则原文；返回格式（只回发现清单和待确认项，不写文档）。不支持子代理则按同一顺序串行。文档一律由主代理写，保证口吻一致。

## 边界情况

| 情况 | 处理 |
|---|---|
| 生成代码、第三方代码、外部 SDK 头文件 | 不分析；在 `99-references/source-index.md` 的「第三方与生成代码」节登记一行 |
| 同一抽象有多套平台后端 | 作为 Bridge 或 Strategy 候选；各后端的差异各记一行，公共部分记在抽象本身 |
| 纯头文件库 | 架构视角看包含关系与模板实例化，C++ 视角看模板设计 |
| 宏用得多 | C++ 视角记「宏代替了哪个语言机制、代价是什么」 |
| 单个核心抽象超过 5000 行 | 抽样：入口函数加被调用最多的若干函数（有 LSP 用引用计数，没有用 grep 数符号出现处）；在 `architecture.md` 的 `## 覆盖范围` 写明抽了什么、没读什么 |
| 知识层已有同义文档 | 不新建；在 `glossary.md` 登记别名并链接过去 |
| 中断后重跑 | 读模块 `index.md` 进度表，从第一篇非「完成」的文档接着做；不重写已完成的文档，除非新证据推翻了其中结论——在原处标 `[已修正]` 并写明 |
| 没有 LSP | 用 grep 查 include 与符号出现处；证据旁注明「调用关系由 grep 得出」 |
| 没有 Python | 铁律 7 的手工替代 |
| Windows 路径或中文路径 | 证据里的路径用正斜杠、相对项目根 |

## 交付核对

`scripts/check_kb.py` 的六项检查：链接可达（相对链接都要指向存在的文件）、已入索引（每篇文档都被上级索引链接）、类型标注（类型行存在且与目录相符）、元数据（案例层文档六键齐全、取值合法）、实现有证据（项目实现文档至少一处 `路径:行号`）、双向关联（案例与知识层的链接成对）；带 `--project` 时加第七项证据有效（每条 `路径:行号` 指向存在的文件、行号不越界）。

人工两项：随机抽 2 个小节做「换人测试」——运行环境支持子代理时，派一个没读过源码的新代理来读并指出读不懂的句子，主代理据此重写（做法见 `references/writing-standard.md`）；随机抽 10 条发现读源码核对证据。

本次运行若新增或修改了 skill 自身的文件（领域插件、路由行、词表行、模板），在交付说明里逐项列出，提醒带回源仓库。

## 按需加载

| 情况 | 读什么 |
|---|---|
| Step 0 | `references/knowledge-base.md`；发现旧结构目录 → 再读其中「旧结构接入」 |
| 写任何文档前 | `references/writing-standard.md`、`assets/` 里同名模板、`examples/smoke-output/` 里同名那篇 |
| Step 3 | 按视角读 `references/lens-*.md` |
| 没有 Python | `references/checklist.md` |

## 调用示例

- `分析当前项目的 graphics 显示引擎（图形渲染模块）。重点：架构、设计模式、算法、数据结构、现代 C++。业务逻辑只作上下文，不以 CAD 机制为核心。`
- `分析当前项目的 Interaction 模块。重点：事件系统、状态机、拾取算法、设计模式、数据结构和现代 C++。`
- `分析当前项目的 Geometry 模块。重点：计算几何算法、空间数据结构、数值计算、模板设计和性能优化。`
- `把文档根里的旧结构文档接入现行结构，只做接入，不做新分析。`
