# 知识库结构与路由

本文定义文档根 `docs/technical-analysis/` 的目录、命名、标注与路由规则。分析任何模块前先读完本文。

## 三层与目录词表

| 目录 | 类型标注 | 放什么 | 子分类词表 |
|---|---|---|---|
| `00-project-architecture/` | 项目实现 | 固定三篇：`overall-architecture.md`、`module-overview.md`、`dependency-graph.md` | 无 |
| `01-architecture-design/` | 通用原理 | 架构原则与风格：分层、依赖方向、模块化、抽象与接口设计、扩展点 | 无，平铺 |
| `02-design-patterns/` | 通用原理 | 每个模式一篇 | `creational/`、`structural/`、`behavioral/`、`cpp-specific/` |
| `03-data-structures/` | 通用原理 | 每个结构一篇 | `fundamental/`、`spatial/`、`graph/`、`cache/`、`memory-layout/` |
| `04-algorithms/` | 通用原理 | 每个算法一篇 | `geometry/`、`spatial/`、`graph/`、`rendering/`、`optimization/` |
| `05-modern-cpp/` | 通用原理 | 每个语言技巧或惯用法一篇 | `templates/`、`generic-programming/`、`memory-management/`、`concurrency/`、`language-features/` |
| `06-technical-domains/` | 通用原理 | 领域原理，按领域分子目录 | `graphics/`、`geometry/`、`interaction/`、`database/`，领域内不再分子目录；开放清单，首见领域在此增补一行 |
| `07-module-case-studies/` | 项目实现 | 每模块一个目录，固定文档集 | 模块短名：`graphics`、`geometry`、`interaction`、`database`、`storage`、`transaction`、`ui`、`core`；开放清单，首见模块在此增补一行 |
| `99-references/` | 免标注 | `source-index.md`、`glossary.md` | 无 |

不建 `08-engineering-practices`：五个视角不含工程实践。

## 骨架与索引

- 文档根没有 `README.md` 时，运行 `python <skill>/scripts/init_kb.py <文档根>`：一次建齐 README、九个编号目录的 `index.md`、`99-references/` 两篇。它只补缺失文件，从不覆盖。
- 九个编号目录根各一个 `index.md`，子分类不放索引。00 三篇、模块文档集、99 两篇的固定小节见 `assets/` 里对应的模板。
- 目录与文件名用小写 kebab-case 英文；文档标题用中文；模块目录名取词表里的短名。
- 词表是开放清单：遇到清单外的模块或领域，首见时按 kebab-case 起一个英文短名，当场在上表增补一行（模块短名进 07 行；领域名进 06 行，并在 `SKILL.md` 的领域路由增一行关键词映射），之后的运行沿用。
- 子分类目录只在第一篇文档落地时才建，不预建空目录。
- 文档一律用 LF 换行：`stamp_kb.py` 写回时会自动统一，`check_kb.py` 结束时会提示仍是 CRLF 的文件。
- 索引收录文档必须用 markdown 链接形式（如 `[architecture.md](architecture.md)`）：一致性检查的「已入索引」只认链接，裸文件名会判失败；「进度」表用裸文件名即可。

## 分析元数据

案例层文档（00 三篇，以及每个模块的 9 篇、含模块 `index.md`）开头必须有一段 YAML frontmatter，六个键齐全：

- `module`：模块短名；00 三篇写 `project`。
- `analysis_status`：进度状态词（见下文）。
- `analysis_date`：`YYYY-MM-DD`。
- `source_revision`：分析时的源码版本——git 短 SHA，工作区有未提交改动时加 `-dirty`，不是 git 仓库写 `none`。
- `analysis_scope`：一句话说明这次分析覆盖了什么。
- `verification_status`：`verified`＝`check_kb.py --project` 全部通过；`partial`＝只跑了不带 `--project` 的检查，或只做了人工抽查；`unverified`＝没检查。

frontmatter 只由 `python <skill>/scripts/stamp_kb.py` 写入和更新，不手改：

- `stamp_kb.py <文档根> --module <模块> --init --scope "<一句话范围>"` 按模板建出模块文档集并写入元数据；`重点` 是子集时加 `--files architecture,algorithms` 只建所选。00 三篇用 `--module project --init --scope "<项目范围>"`。建出之后可随时用 `--module <模块> --scope "<范围>"` 单独更新范围；`analysis_scope` 不能为空。
- 收口时用 `--module <模块> --status 完成 --verification <级别>` 更新；没给的项保留原值。

知识层文档、索引、README、99 两篇不带分析元数据：原理与索引不属于某一次分析。

## 类型标注行

除 `README.md`、`index.md` 和 `99-references/` 外，每篇文档标题下第一行必须是下面之一，其后可接 `｜ 模块：<模块>` 或 `｜ 分类：<目录>`（案例层文档的 frontmatter 在标题之前）：

- `> 类型：通用原理`——01–06 目录的文档
- `> 类型：项目实现`——00、07 目录的文档（`design-review.md` 用下一条）
- `> 类型：分析评价`——07 目录里的 `design-review.md`

文档根下除 `README.md` 外不放别的 `.md`。

## 模块文档集

`07-module-case-studies/<模块>/` 固定 9 个文件，一个模块一套，默认不增不减：`index.md`、`architecture.md`、`core-abstractions.md`、`execution-flow.md`、`design-patterns.md`、`algorithms.md`、`data-structures.md`、`cpp-design.md`、`design-review.md`。内容多时把细节沉到知识层，不在案例层加文件。确需为五个视角之外的关注点新增固定文档时，按 `SKILL.md` 的「新视角的落法」执行，并同步更新本清单、`assets/` 模板与 `scripts/kb_common.py` 的 `MODULE_DOCS`。

## 证据格式

- 结论的证据写成 `` `路径:行号`（`符号`）``，路径相对项目根，用正斜杠；连续多行可写成 `路径:起-止`。
- `python <skill>/scripts/check_kb.py <文档根> --project <项目根>` 会核对案例层文档里每个带源码或构建文件扩展名的 `路径:行号`：文件必须存在，行号不能越界。
- 代码里读不出来的设计意图标 `[推断]`；查不清的列在该文档文末的 `## 待确认`，写明需要什么才能确认。

## 三问路由（一条知识写在哪）

1. 换一个项目这句话还成立吗？成立 → 知识层（01–06）；不成立 → 案例层（07）或 00。
2. 它回答的是「是什么、为什么」，还是「这个项目怎么做」，还是「好不好、有没有更好」？依次 → 知识层 / 案例层 / `design-review.md`。
3. 知识层已有这篇吗（按名称和 `glossary.md` 里的别名查各分类 `index.md`）？有 → 只在它的 `## 本项目中的应用` 追加一段并链接；没有 → 按 `assets/theory-template.md` 新建。

两条禁令：知识层文档不准贴项目代码，只准链接；案例层文档不准大段讲通用原理，只准一句话加链接。

## 双向关联

案例层（00、07）每链接一篇知识层（01–06）文档，被链接的那篇必须在 `## 本项目中的应用` 里有指向该案例文档的链接。判定按链接目标解析后的路径相等逐对进行：回链的相对路径写错会被报成「回链目标不可达」，完全没写会被报成「没有指回本文的链接」。缺一边即为不一致。

## 发现清单记录格式

模块 `index.md` 里的发现清单表头固定，深读阶段逐条追加：

`| # | 发现（一句话说明） | 视角 | 证据 | 解决什么问题 | 代价/注意 | 确定性 | 详见 |`

视角取值：架构 / 设计模式 / 算法 / 数据结构 / C++。确定性取值：实证 / [推断]。「详见」写本文档集内展开该发现的文档的文件级链接（如 `[algorithms.md](algorithms.md)`，不写 `#锚点`）；正常分析里 9 篇在第 1 步就已建出，所以总是写链接。只有目标文档尚未创建的运行（旧结构接入）才先写裸文件名，等正式分析建出该文档后改成链接。单元格里的竖线写成 `\|`。

## 进度状态词

未开始 / 进行中 / 完成 / 未要求。

## 续做前复核

模块已有案例目录时：读模块 `index.md` frontmatter 里的 `source_revision`，与当前 `git rev-parse --short HEAD` 比较。不同就运行 `git diff --name-only <旧版本> HEAD -- <模块路径>` 列出变化的文件，复核发现清单里证据指向这些文件的结论，再从第一篇未完成的文档接着做。不是 git 仓库时，按文件修改时间与 `analysis_date` 比较。

## 旧结构接入

1. 判定：文档根顶层的目录名形如「两位数字加连字符加名字」，且不等于词表里的名字（如 `06-opengl`、`07-graphics-case-study`）→ 是旧结构。
2. 文档根没有 `README.md` 时先运行 `init_kb.py`。
3. 旧目录里讲本项目做法的文档：
   1. 先定模块短名，运行 `stamp_kb.py <文档根> --module <模块> --files index --init --status 未开始 --scope "<范围>"` 只建模块 `index.md`（其余 8 篇留给正式分析），并在 `07-module-case-studies/index.md` 登记该模块。
   2. 把旧文档的每条结论登进发现清单，按三种情况处理：
      - 带 `路径:行号` 且在源码里核对得上（行号落在该符号所在的函数或声明的行范围内，且结论与该处代码一致）→ 「实证」入清单。
      - 带了位置但核对不上 → `[推断]` 入清单，并在 `## 待确认` 以「原位置已失效」为开头登记一条。
      - 没带位置 → 用结论里的符号名在项目里检索一次：唯一命中就补上位置、以「实证」入清单并注明「位置为接入时补查」；否则 `[推断]` 入清单，并在 `## 待确认` 以「需补出处」为开头登记一条。结论与现存代码相抵触时同样走这一支，在证据列写明检索了什么、没找到什么。
   3. 「10 分钟读懂」只用旧文档已有的结论填写（旧文档已提到的组成部件算已有结论）。发现清单与「10 分钟读懂」里，旧文档没写的列或栏一律写「旧文档未记载」，不自造占位符，也不补写内容——接入不产生旧文档没有的结论。
4. 旧目录里讲通用原理的文档：按三问路由定分类（子分类在词表里选最贴近的一个，两个都说得通时任选其一），移到现行目录（文件名改 kebab-case），套 `assets/theory-template.md`，补类型行；旧文档没覆盖的小节写「旧文档未记载」，不补写新内容。「本项目中的应用」回链指向第 3 步的模块 `index.md`。
5. 处理完的旧目录整体改名为 `<原名>.migrated`；`check_kb.py` 跳过这类目录。删除旧目录必须等用户确认。
6. 接入过程不新增分析、不改写结论。收口：运行 `check_kb.py <文档根> --project <项目根>`，通过后运行 `stamp_kb.py <文档根> --module <模块> --verification verified`（状态保持「未开始」）。

## 维护约定

改了 `assets/*-template.md`、本文、`references/writing-standard.md`、`scripts/` 或流程之后，必须重跑 `evals/evals.json` 里的用例并刷新 `examples/smoke-output/`。
