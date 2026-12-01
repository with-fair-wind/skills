---
module: project
analysis_status: 完成
analysis_date: 2026-11-30
source_revision: "none"
analysis_scope: "渲染样例工程 smoke_renderer 整体：单模块装配、线程边界与跨模块契约（由 graphics 模块分析连带产出）"
verification_status: verified
---
# 模块依赖图
> 类型：项目实现

## 依赖图

本项目只有一个模块（graphics），对外依赖只有标准库与 Threads（`CMakeLists.txt:4`（`CMAKE_CXX_STANDARD`）、`CMakeLists.txt:17-18`）。

```mermaid
flowchart LR
    App[调用方应用<br/>仓库外] -->|调用/传值| G[graphics]
    G -->|标准库/Threads| STD[C++17 标准库]
    G -->|绘制提交| GPU[图形 API<br/>空桩]
```

箭头含义：调用方依赖 graphics 的 public 头；graphics 依赖标准库；后端实现「依赖」的是空桩注释里的 GL。模块内部依赖方向见 [graphics/architecture.md](../07-module-case-studies/graphics/architecture.md) 的「模块边界与依赖规则」。

## 跨模块契约

- **调用方 ↔ graphics**：数据由谁定义——`RenderObjectDesc` 与 `Handle` 定义在 public 头（`include/smoke/Renderer.h:9-14`（`RenderObjectDesc`）、`include/smoke/RenderObject.h:15-22`（`RenderObject::Handle`））；谁持有——调用方持句柄，模块持对象与 GPU 抽象；谁能修改——对象描述仅创建时写入，模块不外泄可变引用；失败如何传回——句柄失效返回空指针、队列满返回 false（`src/ObjectPool.h:28-31`（`ObjectPool::get`）、`src/FrameRingBuffer.h:20-22`）。
- **graphics ↔ 渲染线程**：唯一通道是 `FrameRingBuffer<DrawCommand>`；契约是「单生产者单消费者、满则丢」（`src/FrameRingBuffer.h:8-10`）。
- **graphics ↔ 图形 API**：契约是 `IRenderBackend` 三方法按时序被调用（beginFrame 一次、draw 若干、endFrame 一次，`src/RenderThread.cpp:21-32`（`renderThreadMain`））。

## 待确认

- 调用方与 graphics 的线程契约：调用方在几个线程上调 `addObject/frame`（当前实现假设单线程调用方），需要真实应用确认。
