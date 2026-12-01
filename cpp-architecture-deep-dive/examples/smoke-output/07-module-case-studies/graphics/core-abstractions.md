---
module: graphics
analysis_status: 完成
analysis_date: 2026-11-30
source_revision: "none"
analysis_scope: "渲染模块 smoke_renderer：架构、设计模式、算法、数据结构、现代 C++ 五个视角全覆盖"
verification_status: verified
---
# graphics·核心抽象
> 类型：项目实现 ｜ 模块：graphics

## 总览

| 抽象 | 一句话角色 | 证据 |
|---|---|---|
| `Renderer`（含 `Impl`） | 对外门面：四个动作背后藏着全部状态与线程 | `include/smoke/Renderer.h:18-39`（`Renderer`） |
| `RenderObject::Handle` | 稳定句柄：槽位号加代际，能识别「对象已删」 | `include/smoke/RenderObject.h:15-22`（`RenderObject::Handle`） |
| `ObjectPool<T>` | 代际槽位池：对象连续存储、槽位永不搬移 | `src/ObjectPool.h:12-13`（`ObjectPool`） |
| `Frustum` | 视锥：从矩阵提 6 个平面，剔掉看不见的盒子 | `src/Frustum.h:13`（`Frustum`） |
| `RenderQueue` | 绘制队列：打包排序键，稳定排序 | `src/RenderQueue.h:20`（`RenderQueue`） |
| `ShaderCache` | LRU 缓存：决定哪些 shader program 留在 GPU 侧 | `src/ShaderCache.h:13`（`ShaderCache`） |
| `FrameRingBuffer<T>` | SPSC 环形缓冲：CPU 与渲染线程的唯一通道 | `src/FrameRingBuffer.h:12`（`FrameRingBuffer`） |
| `renderThreadMain` | 渲染线程主体：唯一的命令消费者 | `src/RenderThread.cpp:12`（`renderThreadMain`） |
| `IRenderBackend` / `OpenGLBackend` | 后端抽象与空桩实现：GPU 调用的唯一出口 | `include/smoke/IRenderBackend.h:17`（`IRenderBackend`） |
| `RenderSignal` | 帧结束广播：极简观察者 | `include/smoke/RenderSignal.h:10`（`RenderSignal`） |

「核心抽象」的判据（出现在 public 头、或被多处依赖、或为流程必经节点）十条全中：它们都在 `frame()` 或渲染线程的必经之路上（`src/Renderer.cpp:91-122`（`Renderer::frame`）、`src/RenderThread.cpp:12-37`（`renderThreadMain`））。

## Renderer——对外门面，把模块收成四个动作

它是谁：调用方唯一能看见的类，头文件自称 Facade + PIMPL（`include/smoke/Renderer.h:16-17`）——「Facade」「PIMPL」是模式名，用意（编译隔离）标 `[推断]`。
接口要点：构造即启动一切（`src/Renderer.cpp:66`（`Renderer::Renderer`））；`addObject`/`removeObject` 管对象（`src/Renderer.cpp:73-89`）；`frame` 每帧一次（`src/Renderer.cpp:91-122`）；`shutdown` 停线程并释放，析构函数自动调用它（`src/Renderer.cpp:67-69`、`src/Renderer.cpp:124-133`）。
持有什么与生命周期：一个 `unique_ptr<Impl>`；`Impl` 持后端、池、队列、信号、shader 缓存、视锥、环形缓冲、帧号、运行旗标、线程共十项（`src/Renderer.cpp:52-64`（`Renderer::Impl`））。`Renderer` 随调用方生死，`Impl` 随 `unique_ptr` 生死。
谁创建谁销毁：调用方创建与销毁 `Renderer`；线程在 `shutdown` 里 join。
线程归属：对象方法跑在调用方线程；它拥有的线程是唯一消费者。
与谁协作：

```mermaid
classDiagram
    class Renderer
    class Impl
    class ObjectPool
    class RenderQueue
    class ShaderCache
    class FrameRingBuffer
    class IRenderBackend
    class RenderSignal
    Renderer *-- Impl : unique_ptr 拥有
    Impl *-- ObjectPool
    Impl *-- RenderQueue
    Impl *-- ShaderCache
    Impl *-- FrameRingBuffer
    Impl *-- RenderSignal
    Impl --> IRenderBackend : unique_ptr 拥有
    FrameRingBuffer ..> renderThreadMain : 供给命令
```

图上 `*--` 是拥有关系。`Renderer` 自己一行状态都不存，全部转发给 `Impl`；渲染线程只与 `FrameRingBuffer` 和后端打交道。线程安全靠分工而不是锁：`addObject`、`frame` 同在调用方线程串行执行，渲染线程不碰池与队列（grep 证据：`ObjectPool`、`RenderQueue` 只被 `Renderer.cpp` include 与调用，调用关系由 grep 得出）。

## RenderObject::Handle——8 字节稳定句柄

它是谁：值类型 `{index, generation}`，`index` 指向池槽位，`generation` 是该槽位的版本号（`include/smoke/RenderObject.h:15-22`）。
接口要点：创建于 `ObjectPool::acquire`（`src/ObjectPool.h:22`、`src/ObjectPool.h:25`）；使用时经 `ObjectPool::get` 校验；对象删除后同一句柄再 `get` 返回空指针——这就是「失效」。`valid()` 只排除从未使用过的零代际句柄（`include/smoke/RenderObject.h:20`）。
生命周期：与对象解耦——对象删了句柄还在，只是校验不过。
创建销毁：纯值类型，随栈帧。
线程归属：可自由跨线程按值传递（`DrawCommand` 里就装着它，`include/smoke/IRenderBackend.h:11`）。
与谁协作：`ObjectPool` 是它唯一的解释者；调用方持有它。

## ObjectPool——带代际的槽位池

它是谁：模板类，本项目实例化为 `ObjectPool<ObjectData>`，槽里存描述与预计算包围盒（`src/Renderer.cpp:25-28`（`ObjectData`）、`src/Renderer.cpp:54`（`Impl::pool`））。
接口要点（创建 → 使用 → 释放）：`acquire` 优先从空闲链尾弹出槽位，否则追加新槽，新槽代际从 1 起（`src/ObjectPool.h:17-26`（`ObjectPool::acquire`））；`get` 按句柄校验代际后返回指针（`src/ObjectPool.h:73-82`（`ObjectPool::lookup`））；`release` 清数据、代际加一、槽位入空闲链（`src/ObjectPool.h:38-47`（`ObjectPool::release`））。
持有什么：连续的 `vector<Slot>` 加 `vector<uint32_t>` 空闲链（`src/ObjectPool.h:95-96`）。
谁创建谁销毁：`Impl` 持有，随模块生死。
线程归属：只被调用方线程读写（grep 证据：仅 `Renderer.cpp` 调用，调用关系由 grep 得出）。注释声称其它线程可按 index 寻址（`src/ObjectPool.h:10`），本仓库的渲染线程实际没访问过它——那句能力说明未被用到，标 `[推断]`。
与谁协作：`Renderer::frame` 用 `forEachAlive` 遍历存活对象做剔除（`src/Renderer.cpp:97-107`）。

## Frustum——视锥剔除的几何部分

它是谁：6 个平面的集合，从视图投影矩阵按 Gribb-Hartmann 方法行列组合提取（`src/Frustum.h:12`、`src/Frustum.h:21-26`（`Frustum::setFromViewProjection`））。
接口要点：每帧开头 `setFromViewProjection` 重提平面（`src/Renderer.cpp:93`）；随后对每个对象调 `intersects(Aabb)`，取盒子在平面法线方向最靠外的「正顶点」，它落到平面背面就整盒剔除并提前返回（`src/Frustum.h:31-41`（`Frustum::intersects`））。
持有什么：`array<Plane,6>`（`src/Frustum.h:68`）。
线程归属：只在调用方线程使用。
与谁协作：输入是调用方给的矩阵，输出是「可见/不可见」判断给 `frame` 的剔除步。

## RenderQueue——排定绘制顺序

它是谁：一帧内待画条目的缓冲，条目 `DrawItem` 带句柄、打包排序键、深度（`src/RenderQueue.h:12-18`（`DrawItem`））。
接口要点：`submit` 收条目 → `sort` 先算键再稳定排序 → `items()` 供提交遍历 → `clear` 清场（`src/RenderQueue.h:22-30`、`src/RenderQueue.cpp:7-24`（`RenderQueue::sort`））。生命周期是「每帧一批」：`frame` 开头清空、结尾消费完。
谁创建谁销毁：`Impl` 持有；内容每帧重建。
线程归属：只被调用方线程读写；渲染线程拿到的是已拷贝进环形缓冲的命令值。
与谁协作：上游是剔除后的可见对象，下游是 `FrameRingBuffer` 与 `ShaderCache`。

## ShaderCache——shader program 的 LRU 缓存

它是谁：容量 64 的 LRU 缓存（`src/Renderer.cpp:57`（`Impl::shaderCache`）），键是 64 位 shaderId，值是 GPU program 名（`src/ShaderCache.h:15-16`）。
接口要点：`get` 命中则把节点挪到队头（`src/ShaderCache.h:21-28`（`ShaderCache::get`））；`put` 满容量时从队尾淘汰最久未用项（`src/ShaderCache.h:37-40`（`ShaderCache::put`））。注释写明动机：shader 编译昂贵，缓存决定哪些 program 留在 GPU 侧（`src/ShaderCache.h:12`）。
线程归属：只在调用方线程（`frame` 的提交循环里触碰，`src/Renderer.cpp:114-116`）。
与谁协作：`Renderer::frame` 每帧按提交顺序「摸」一遍键；真实 program 编译调用在空桩后端里不可见（见待确认）。

## FrameRingBuffer——SPSC 环形缓冲

它是谁：容量 1024 的单生产者单消费者环形缓冲（`src/Renderer.cpp:59`（`Impl::ring`）、`src/FrameRingBuffer.h:12`（`FrameRingBuffer`））。「SPSC」即 single-producer single-consumer：一个线程只写，另一个线程只读。
接口要点：`tryPush` 满则失败不等待（`src/FrameRingBuffer.h:16-26`）；`tryPop` 空则失败（`src/FrameRingBuffer.h:28-37`）；同步只靠两个原子下标的 acquire/release 读写。
持有什么：槽位数组加两个原子下标（`src/FrameRingBuffer.h:42-44`）。
线程归属：`head_` 只有调用方线程写，`tail_` 只有渲染线程写（`src/FrameRingBuffer.h:43-44`）。
与谁协作：

```mermaid
classDiagram
    class FrameRingBuffer
    class DrawCommand
    FrameRingBuffer o-- DrawCommand : 槽位数组
    note for FrameRingBuffer "head_ 生产者写 / tail_ 消费者写<br/>满则 tryPush 失败，空则 tryPop 失败"
```

生产者（调用方线程）填 `DrawCommand`，消费者（渲染线程）按序取走；两头互不阻塞，靠「满/空即失败」传达节奏。

## renderThreadMain——渲染线程主体

它是谁：自由函数，唯一的命令消费者（`src/RenderThread.cpp:12`（`renderThreadMain`））。
接口要点：循环里 `tryPop`，空则让出 CPU（`src/RenderThread.cpp:17-19`）；取到帧尾哨兵就 `endFrame` 收尾（`src/RenderThread.cpp:21-27`）；取到普通命令且帧还没开就先 `beginFrame`，随后 `draw`（`src/RenderThread.cpp:28-32`）；退出循环时若帧还开着补一次 `endFrame`（`src/RenderThread.cpp:34-36`）。
生命周期：`Impl` 构造时启动，`shutdown` 置 `running = false` 后 join（`src/Renderer.cpp:128-131`）。
线程归属：渲染线程。
与谁协作：上游 `FrameRingBuffer`，下游 `IRenderBackend`。

## IRenderBackend / OpenGLBackend——后端抽象与空桩

它是谁：纯虚接口 beginFrame / draw / endFrame（`include/smoke/IRenderBackend.h:17-23`（`IRenderBackend`））；仓库内唯一实现是注释驱动的空桩（`src/OpenGLBackend.cpp:12-30`（`OpenGLBackend`））。
接口要点：每帧一次 `beginFrame`、每命令一次 `draw`、每帧一次 `endFrame`；命令结构 `DrawCommand` 就定义在同一个头里（`include/smoke/IRenderBackend.h:9-13`）。
生命周期：`Impl` 用 `unique_ptr` 独占，构造时由工厂创建（`src/Renderer.cpp:53`（`Impl::backend`）、`src/OpenGLBackend.cpp:34-36`（`createOpenGLBackend`））。
线程归属：只在渲染线程被调用（`src/RenderThread.cpp:23,29,32`）。
与谁协作：渲染线程是唯一调用者；换图形 API 时它是唯一需要换掉的点。

## RenderSignal——帧结束广播

它是谁：`std::function<void()>` 回调列表加 connect / emit 两个动作（`include/smoke/RenderSignal.h:10-24`（`RenderSignal`））。
接口要点：`connect` 追加回调（`include/smoke/RenderSignal.h:14`）；`emit` 按序调用（`include/smoke/RenderSignal.h:16-20`）；没有注销接口，注释声明回调寿命由连接方自己保证（`include/smoke/RenderSignal.h:8-9`）。
线程归属：`emit` 在调用方线程（`src/Renderer.cpp:120`），连接方如果想在回调里碰渲染线程的东西，得自己做同步——本仓库无示例，标 `[推断]`。
与谁协作：`Renderer::frame` 是唯一触发者；观察者是谁仓库里没有。

## 待确认

- 渲染线程按句柄取真实几何与资源的管道：空桩 `draw` 忽略命令内容（`src/OpenGLBackend.cpp:20-25`），真实后端如何解析句柄需要真实实现代码。
- `ShaderCache` 与真实 program 编译的对接点：谁调用 `put`、programId 从哪来，仓库内没有调用点（grep 证据：`put` 无调用处），需要真实后端代码确认。
- `RenderSignal` 的实际订阅者与回调内容：仓库内没有 `connect` 调用点（grep 证据），需要真实使用方代码确认。

## 关联知识

- [代际槽位池：稳定地址加过期检测](../../03-data-structures/fundamental/generational-slot-pool.md)
- [LRU 缓存的 list + 哈希表实现](../../03-data-structures/cache/lru-cache-list-hash.md)
- [SPSC 环形缓冲](../../03-data-structures/fundamental/spsc-ring-buffer.md)
- [观察者模式与无注销变体](../../02-design-patterns/behavioral/observer-pattern.md)
- [后端抽象：Bridge 与 Strategy 的取舍](../../02-design-patterns/structural/backend-abstraction.md)
- [PIMPL 惯用法](../../02-design-patterns/cpp-specific/pimpl-idiom.md)
