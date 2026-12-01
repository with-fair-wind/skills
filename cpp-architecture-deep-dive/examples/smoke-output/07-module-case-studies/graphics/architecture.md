---
module: graphics
analysis_status: 完成
analysis_date: 2026-11-30
source_revision: "none"
analysis_scope: "渲染模块 smoke_renderer：架构、设计模式、算法、数据结构、现代 C++ 五个视角全覆盖"
verification_status: verified
---
# graphics·架构
> 类型：项目实现 ｜ 模块：graphics

## 一句话总结

smoke_renderer 是一个最小但完整的渲染模块：调用方拿句柄增删对象、每帧给一个视图投影矩阵，模块负责剔除看不见的对象、按「层 → shader → 深度」排好顺序，把绘制命令交给独立渲染线程去调后端接口。对整体结构影响最大的决策是「CPU 侧只做决策，渲染线程做执行」，两者之间用一张固定容量的命令环形缓冲隔开。工程：样例工程 smoke_renderer（无版本号），CMake ≥ 3.16、C++17 静态库（`CMakeLists.txt:4`（`CMAKE_CXX_STANDARD`）、`CMakeLists.txt:7`（`add_library`））；研究范围：五视角全覆盖。

## 在项目中的位置

本模块就是整个项目：`CMakeLists.txt` 只声明了一个构建目标 `smoke_renderer`（`CMakeLists.txt:7-12`）。上游是调用方应用（本仓库未包含，调用契约见「对外接口」）；下游是 GPU——仓库里只有一个空桩后端 `OpenGLBackend`，真实的 GL 调用只写在注释里。

```mermaid
flowchart LR
    App[调用方应用] -->|传值: 句柄与矩阵| R[Renderer 门面]
    R -->|调用| Core[CPU 决策: 池/视锥/队列/缓存]
    Core -->|tryPush 命令| Ring[FrameRingBuffer]
    Ring -->|tryPop 命令| RT[renderThreadMain]
    RT -->|调用| B[IRenderBackend]
    B -->|绘制提交| GPU[GPU / OpenGL 空桩]
    R -.->|帧结束通知 RenderSignal| App
```

图上实线是调用与数据传递，虚线是通知。调用方只与 `Renderer` 说话；CPU 侧把「画什么、按什么顺序」定下来装进环形缓冲；渲染线程按序消费并调后端。一帧提交完毕后，`Renderer` 通过 `RenderSignal` 向观察者广播（`src/Renderer.cpp:120`（`Renderer::frame`））。

## 内部分层

| 层 | 文件 | 一句职责 | 跑在哪个线程 |
|---|---|---|---|
| 门面层 | `include/smoke/Renderer.h`、`src/Renderer.cpp` | 对外四个动作，状态全藏进 `Impl` | 调用方线程 |
| CPU 决策层 | `src/ObjectPool.h`、`src/Frustum.h`、`src/RenderQueue.h/.cpp`、`src/ShaderCache.h` | 存对象、剔掉看不见的、排定顺序、维护 shader 缓存 | 调用方线程 |
| 跨线程通道 | `src/FrameRingBuffer.h` | 固定容量 SPSC 队列，唯一的跨线程交接点 | 两线程各写一头 |
| 消费层 | `src/RenderThread.cpp` | 取命令，按时序调 beginFrame / draw / endFrame | 渲染线程 |
| 后端层 | `include/smoke/IRenderBackend.h`、`src/OpenGLBackend.cpp` | GPU 调用的唯一出口 | 渲染线程 |

读取方法：从 `Renderer::frame` 顺调用方向下读，就是上表从上到下的顺序（`src/Renderer.cpp:91-122`（`Renderer::frame`））。

## 模块边界与依赖规则

- public 头与 internal 头物理隔离：对外只有 `include/smoke/` 下 4 个头；实现头全在 `src/`。CMake 把两个目录分别设为 PUBLIC / PRIVATE include 路径（`CMakeLists.txt:14-15`（`target_include_directories`）），调用方在物理上就够不到实现头。
- 强制手段是 PIMPL：`Renderer` 的头文件里只有一个 `std::unique_ptr<Impl>`（`include/smoke/Renderer.h:37-38`（`Renderer`）），`Impl` 的定义整体在 .cpp 里，实现改动不触发调用方重编译。
- include 方向单向：4 个 public 头里，`Renderer.h` 与 `IRenderBackend.h` 依赖 `RenderObject.h`（句柄与层定义），`RenderObject.h` 自己不 include 项目内任何头（`include/smoke/RenderObject.h:2`），`RenderSignal.h` 只依赖标准库（`include/smoke/RenderSignal.h:2-4`）。依赖没有回路。
- 后端可替换点在接口头：CPU 侧只认 `IRenderBackend`，具体后端由工厂函数 `createOpenGLBackend()` 给出（`include/smoke/IRenderBackend.h:26`（`createOpenGLBackend`））。接口注释写明「换一个图形 API 就是换一个实现」（`include/smoke/IRenderBackend.h:15-16`）——这是注释里的意图，标 `[推断]`。

## 对外接口

| 符号 | 位置 | 一句话 |
|---|---|---|
| `Renderer` | `include/smoke/Renderer.h:18-39`（`Renderer`） | 门面：addObject / removeObject / frame / shutdown 四个动作 |
| `Renderer::Handle` | `include/smoke/RenderObject.h:15-22`（`RenderObject::Handle`） | 8 字节稳定句柄（槽位号 + 代际） |
| `RenderObjectDesc` | `include/smoke/Renderer.h:9-14`（`RenderObjectDesc`） | 新增对象只给语义参数，句柄与 GPU 资源模块内部管 |
| `Layer` | `include/smoke/RenderObject.h:7-11`（`Layer`） | 绘制大层：Background / World / Overlay |
| `IRenderBackend` | `include/smoke/IRenderBackend.h:17-23`（`IRenderBackend`） | 后端接口：beginFrame / draw / endFrame |
| `DrawCommand` | `include/smoke/IRenderBackend.h:9-13`（`DrawCommand`） | 跨线程命令：帧号 + 句柄 + 帧尾标记 |
| `createOpenGLBackend()` | `include/smoke/IRenderBackend.h:26`（`createOpenGLBackend`） | 后端工厂函数 |
| `RenderSignal` | `include/smoke/RenderSignal.h:10-24`（`RenderSignal`） | 帧结束广播：connect 挂回调，emit 触发 |

## 关键设计决策

1. **CPU 决策与 GPU 执行分线程。** 问题：后端慢会拖住调用方。做法：`Impl` 里放一张 1024 容量命令环形缓冲，并启动一个常驻渲染线程（`src/Renderer.cpp:59`（`Impl::ring`）、`src/Renderer.cpp:62-63`（`Impl::thread`））。代价：队列满要丢命令、需要原子同步、关停要显式 join（`src/Renderer.cpp:128-131`（`Renderer::shutdown`））。
2. **PIMPL 门面。** 问题：头文件暴露实现会把编译依赖传染给调用方。做法：`Impl` 持有全部十项状态（`src/Renderer.cpp:52-64`（`Renderer::Impl`））。代价：每次调用多一次指针间接；析构必须先收线程再放状态。
3. **句柄 + 代际代替指针。** 问题：对象删除后调用方可能还拿着旧引用。做法：`release` 时把槽位代际加一，旧句柄校验失败返回空（`src/ObjectPool.h:45`（`ObjectPool::release`）、`src/ObjectPool.h:78-80`（`ObjectPool::lookup`））。代价：句柄 8 字节、每次访问多一次比较。
4. **一次整数比较完成三级排序。** 问题：每帧对绘制项排序，比较函数自身不能贵。做法：layer、shaderId、深度打包进一个 64 位整数（`src/RenderQueue.cpp:18-20`（`RenderQueue::sort`））。代价：每级只有 16/16/32 位，深度必须量化成整数（`src/RenderQueue.cpp:16-17`）。
5. **固定容量、满则丢弃。** 问题：渲染线程来不及时不无限堆积。做法：`tryPush` 满了直接返回 false，调用方不重试（`src/FrameRingBuffer.h:20-22`（`FrameRingBuffer::tryPush`）、`src/Renderer.cpp:116`）。代价：极端情况下该帧少画对象，换来延迟上界确定。注释写明「宁可丢帧也不无限堆积」（`src/FrameRingBuffer.h:10`），是有意取舍，标 `[推断]`。
6. **剔除前置到入队之前。** 问题：视锥外的对象不该消耗排序、提交和 GPU。做法：入队前先测 AABB（`src/Renderer.cpp:97-99`（`Renderer::frame`））。代价：每个对象最多 6 次平面测试。
7. **LRU 在提交时顺手触碰。** 问题：shader 编译昂贵，常用 program 应留在 GPU 侧。做法：提交循环里对每个 `shaderId` 调 `ShaderCache::get`（`src/Renderer.cpp:114-116`）。代价：每条目一次哈希查找。
8. **帧尾哨兵命令。** 问题：渲染线程需要知道一帧从哪开始、到哪结束。做法：`endFrame = true` 的特殊命令标记帧尾，线程据此收尾并等下一帧（`src/Renderer.cpp:118`、`src/RenderThread.cpp:21-27`（`renderThreadMain`））。代价：每帧占一个队列槽位。

## 覆盖范围

读了什么：仓库全部 13 个文件（`CMakeLists.txt`、4 个 public 头、8 个实现文件），合计约 700 行，无抽样。没读的：真实 OpenGL 后端不存在（空桩），GPU 侧行为只有注释可读，见「待确认」。

## 待确认

- 真实后端的上下文创建、交换缓冲与资源释放策略：`OpenGLBackend` 是空桩（`src/OpenGLBackend.cpp:10-11`（`OpenGLBackend`）），需要真实 OpenGL 实现的代码才能确认 GL 侧行为。
- 几何数据从哪来：`DrawCommand` 只携带句柄，仓库内没有任何顶点上传路径，真实后端按句柄取数的管道需要真实实现代码才能确认。
- `RenderSignal` 回调的寿命：注释声明由连接方自己保证且没有注销接口（`include/smoke/RenderSignal.h:8-9`（`RenderSignal`）），实际连接方是谁需要真实使用方代码确认。
- 丢命令有没有补偿（重试、统计）：当前代码丢弃后不做任何记录（`src/Renderer.cpp:116`），真实负载下是否可接受需要性能数据。

## 关联知识

- [命令队列解耦：把决策与执行隔开](../../01-architecture-design/command-queue-decoupling.md)
