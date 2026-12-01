# 内网操作清单

把 `cpp-architecture-deep-dive` 装到内网机，并对 CAD 项目跑起来。按顺序做，每步做完打勾。源仓库：`github.com/with-fair-wind/skills`，skill 在其中的 `cpp-architecture-deep-dive/`。

## 出发前（本机）

- [ ] 确认本机仓库已推送到 GitHub。
- [ ] 把整个 `cpp-architecture-deep-dive/` 目录拷到 U 盘或内网能读到的地方，要包含 `scripts/`、`assets/`、`examples/`。目录里共 89 个文件，`SKILL.md` 在最外层。

## 1. 安装

- [ ] 把 `cpp-architecture-deep-dive/` 整个复制到内网 agent 的用户级 skills 目录：
  - Codex：`~/.codex/skills/`
  - omp：`~/.agents/skills/`
  - Claude Code：`~/.claude/skills/`
- [ ] 目标处已经有同名目录时，先把它改名为 `cpp-architecture-deep-dive.bak`，不要直接覆盖。
- [ ] 新开一个会话，确认 agent 能看到这个 skill（问它「你有哪些 skill」）。

## 2. 环境自检（约 1 分钟）

- [ ] 确认 Python 可用：`python --version`。需要 3.7 及以上，脚本只用标准库（目前只在 3.14 上测过）。
- [ ] 跑一遍自带的范本，应输出七行 `[PASS]`、退出码 0：

  `python <skill>/scripts/check_kb.py <skill>/examples/smoke-output --project <skill>/examples/smoke-renderer`

没有 Python 也能用：skill 会退回手工核对（清单在 `references/checklist.md`），交付说明里会写明「未经脚本检查」。

## 3. 备份旧文档

- [ ] CAD 项目的 `docs/technical-analysis/` 如果已经存在，先复制一份，或确认它在 git 里。

## 4. 接入旧文档（仅当存在 `06-opengl`、`07-graphics-case-study` 这类旧目录）

- [ ] 在 CAD 项目根启动 agent，说：`把文档根里的旧结构文档接入现行结构，只做接入，不做新分析。`
- [ ] 验收：
  - 旧目录已改名为 `*.migrated`，内容还在，没有被删；
  - `python <skill>/scripts/check_kb.py <CAD 项目>/docs/technical-analysis --project <CAD 项目>` 七项 PASS；
  - `07-module-case-studies/graphics/index.md` 存在，发现清单里有旧文档的结论，找不到出处的在「待确认」里。
- [ ] 人工看一眼 `.migrated` 里的内容都登记进去了，再自己删除 `.migrated` 目录。skill 不会替你删。

## 5. graphics 首跑

- [ ] 在 CAD 项目根说：`分析当前项目的 graphics 显示引擎（图形渲染模块）。重点：架构、设计模式、算法、数据结构、现代 C++。业务逻辑只作上下文，不以 CAD 机制为核心。`
- [ ] 它唯一可能问你的问题：找到多个候选目录时选哪一个。其余它自己查。
- [ ] 中断了就再说一遍同一句话，它会从没完成的文档接着做。
- [ ] 验收：
  - 检查器七项 PASS；
  - `07-module-case-studies/graphics/index.md` 的进度表里 8 篇都是「完成」；
  - 随机抽 10 条发现，对照源码看行号和符号对得上；
  - 只读 `index.md` 的「10 分钟读懂」，你能回答四个问题：这个模块干什么、分几块、最核心的 3 个设计是什么、为什么这么设计；
  - 随机读 2 个小节，看有没有要读第二遍才懂的句子。有就让它重写。

## 6. 首跑之后

- [ ] 把这次证实好用的检索关键词补进 `domains/rendering-engine.md` 的「必查项」，删掉没用到的。
- [ ] 看交付说明里列出的「本次修改的 skill 文件」，把这些改动带回本机仓库，再推送。
- [ ] 之后每分析一个模块，一句话调用即可，例如「分析当前项目的 X 模块。重点：……」。词表里没有的模块会自动登记，不需要改 skill。

## 常见情况

| 情况 | 处理 |
|---|---|
| 文档不想写进 CAD 仓库 | 调用时指定文档根，例如「文档根写到 D:/notes/cad-analysis」 |
| 候选目录选错了 | 删掉 `07-module-case-studies/<模块>/`，重新调用 |
| 检查器报「行号超出范围」或「证据文件不存在」 | 多半是分析期间源码变了。按提示改证据，再跑一次检查器 |
| 内网机的 agent 不支持子代理 | 照常运行。深读改为串行，换人测试由写文档的代理自己做，效果会打折 |
