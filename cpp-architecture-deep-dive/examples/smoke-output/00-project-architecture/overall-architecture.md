---
module: project
analysis_status: 完成
analysis_date: 2026-11-30
source_revision: "none"
analysis_scope: "渲染样例工程 smoke_renderer 整体：单模块装配、线程边界与跨模块契约（由 graphics 模块分析连带产出）"
verification_status: verified
---
# 项目整体架构
> 类型：项目实现

## 一句话总结

本项目是渲染样例工程 smoke_renderer：一个把「场景对象 + 相机矩阵」变成绘制命令流的渲染模块，重点展示剔除、排序键打包、跨线程命令交接与后端抽象。整个项目只有这一个模块（构建目标唯一，`CMakeLists.txt:7-12`（`add_library`）），C++17、零第三方运行时依赖（`CMakeLists.txt:17-18`（`find_package(Threads)`）），真实 GPU 调用全部空桩化。

## 系统由哪些部分组成

| 部分 | 职责 | 证据 |
|---|---|---|
| 门面 `Renderer`/`Impl` | 对外四个动作，持有全部状态与线程 | `include/smoke/Renderer.h:18-39`（`Renderer`）、`src/Renderer.cpp:52-64`（`Renderer::Impl`） |
| CPU 决策 | 对象池、视锥剔除、排序队列、shader 缓存 | `src/ObjectPool.h:12-13`（`ObjectPool`）、`src/Frustum.h:13`（`Frustum`）、`src/RenderQueue.h:20`（`RenderQueue`）、`src/ShaderCache.h:13`（`ShaderCache`） |
| 跨线程通道 | SPSC 环形缓冲，命令交接 | `src/FrameRingBuffer.h:12`（`FrameRingBuffer`） |
| 消费与后端 | 渲染线程按序调后端接口 | `src/RenderThread.cpp:12`（`renderThreadMain`）、`include/smoke/IRenderBackend.h:17-23`（`IRenderBackend`） |

## 各部分怎样接起来

装配发生在 `Renderer` 构造：`Impl` 成员按声明顺序初始化，后端由工厂函数创建，线程在成员初始化时即启动（`src/Renderer.cpp:52-64`（`Renderer::Impl`））。

```mermaid
flowchart LR
    App[调用方] -->|传值: desc/矩阵| R[Renderer]
    R -->|拥有| Impl[Impl: 池/队列/缓存/信号]
    R -->|拥有| B[IRenderBackend]
    R -->|拥有启动| RT[渲染线程]
    RT -->|调用| B
    R -->|tryPush 命令| Ring[FrameRingBuffer]
    Ring -->|tryPop 命令| RT
    R -.->|RenderSignal 通知| App
```

实线是拥有或调用，虚线是通知。调用方只进 `Renderer` 的门；渲染线程只吃环形缓冲、只调后端；两边唯一的交集是那张缓冲。

## 整个项目里值得学习的设计

跨模块（本项目只有一模块，指跨子系统）的共性三笔交易：句柄加代际买「悬空可检测」、64 位排序键买「一次比较定三级」、满则丢弃买「延迟上界确定」。展开见 [graphics](../07-module-case-studies/graphics/index.md) 的「10 分钟读懂」与 `design-review.md`。

## 待确认

- 项目没有可运行的调用方与真实后端：装配入口的真实调用节奏、GL 侧行为，需要真实应用代码确认。

## 关联知识

<!-- 只放链接。本项目通用原理经模块文档的「关联知识」间接链接，此处不重复。 -->
