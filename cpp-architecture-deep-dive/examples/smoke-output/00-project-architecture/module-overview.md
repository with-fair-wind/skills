---
module: project
analysis_status: 完成
analysis_date: 2026-11-30
source_revision: "none"
analysis_scope: "渲染样例工程 smoke_renderer 整体：单模块装配、线程边界与跨模块契约（由 graphics 模块分析连带产出）"
verification_status: verified
---
# 模块地图
> 类型：项目实现

## 模块地图

| 模块 | 主要职责 | 源码目录 | 关键依赖 | 案例入口 | 覆盖情况 |
|---|---|---|---|---|---|
| graphics | 渲染模块 smoke_renderer：把场景对象变成屏幕像素——剔除、排序、跨线程提交、后端抽象。它就是整个项目 | `src/`、`include/smoke/`（入口 `include/smoke/Renderer.h:18`（`Renderer`）） | C++17 标准库（`std::thread`、`std::atomic`）；无第三方图形库 | [graphics](../07-module-case-studies/graphics/index.md) | 五视角全覆盖（2026-11-30） |

## 待确认

- 仓库里没有调用方代码：`Renderer` 的真实使用节奏（谁在什么时机调 `frame`、多少对象）需要真实应用才能确认。
