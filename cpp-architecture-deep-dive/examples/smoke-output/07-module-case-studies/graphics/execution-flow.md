---
module: graphics
analysis_status: 完成
analysis_date: 2026-11-30
source_revision: "none"
analysis_scope: "渲染模块 smoke_renderer：架构、设计模式、算法、数据结构、现代 C++ 五个视角全覆盖"
verification_status: verified
---
# graphics·关键执行流程
> 类型：项目实现 ｜ 模块：graphics

## 一帧的旅程：frame() 从剔除到广播

触发条件：调用方在「该画一帧了」时调 `Renderer::frame(viewProjection)`（`include/smoke/Renderer.h:30-31`（`Renderer::frame`））。
参与者：调用方线程上的 `Frustum`、`ObjectPool`、`RenderQueue`、`ShaderCache`、`FrameRingBuffer`；渲染线程上的 `renderThreadMain` 与后端。

```mermaid
sequenceDiagram
    participant App as 调用方线程
    participant F as Frustum
    participant Q as RenderQueue
    participant Ring as FrameRingBuffer
    participant RT as 渲染线程
    participant B as 后端
    App->>F: setFromViewProjection(矩阵)
    App->>Q: clear + 逐个 submit(可见项)
    App->>Q: sort()
    App->>Ring: tryPush(命令 × n + 帧尾哨兵)
    App->>App: frameEnd.emit() 通知观察者
    RT->>Ring: tryPop 直到取到哨兵
    RT->>B: beginFrame → draw × n → endFrame
```

前五行在调用方线程，后两行在渲染线程；两个线程只在 `Ring` 处交接。

分步解说：

1. 提视锥：从矩阵提出 6 个平面（`src/Renderer.cpp:93`（`Renderer::frame`））。
2. 清队列：上一帧的条目全部作废（`src/Renderer.cpp:94`）。
3. 剔除：遍历存活对象，AABB 测不过的直接不进队列（`src/Renderer.cpp:97-99`）——视锥外的对象从此刻起零成本。
4. 算深度、进队列：每个可见对象投影中心得 0~1 深度，连同层与 shaderId 打包成条目（`src/Renderer.cpp:101-106`、`src/Renderer.cpp:31-47`（`clipDepthOf`））。
5. 排序：一次整数比较完成「层 → shader → 深度」三级排序（`src/Renderer.cpp:110`）。
6. 提交：按排序结果逐条 `tryPush`，顺手 `ShaderCache::get` 触碰 LRU；最后压入帧尾哨兵（`src/Renderer.cpp:114-118`）。
7. 广播：`frameEnd.emit()` 通知观察者「本帧已提交」；帧号加一（`src/Renderer.cpp:120-121`）。
8. 消费（渲染线程）：循环取命令，第一条普通命令触发 `beginFrame`，取到哨兵就 `endFrame` 收尾（`src/RenderThread.cpp:16-27`（`renderThreadMain`））。

关键数据变化：`RenderQueue` 每帧清空重建；`FrameRingBuffer` 的 `head_` 每帧前进 n+1 格；渲染线程的 `frameOpen` 在一帧内从 false 变 true 再回 false；`frameId` 单调加一。
证据：`src/Renderer.cpp:91-122`（`Renderer::frame`）、`src/RenderThread.cpp:12-37`（`renderThreadMain`）。

值得注意的一处时间差：`emit` 在命令尚未被渲染线程消费时就响（`src/Renderer.cpp:120`），「已提交」与「已画完」是两件事——这与图形 API 的常见语义一致（注释也只说「本帧已提交」，`include/smoke/RenderSignal.h:8`）。

## 对象的新增与删除：句柄的一生

触发条件：调用方调 `addObject` / `removeObject`（`include/smoke/Renderer.h:27-28`）。
参与者：调用方线程上的 `ObjectPool`。

```mermaid
sequenceDiagram
    participant App as 调用方
    participant P as ObjectPool
    App->>P: acquire() → 句柄{index, generation}
    App->>P: get(句柄) 写入 desc 与包围盒
    Note over App: 使用阶段: frame 每帧按句柄遍历
    App->>P: release(句柄) → 代际加一, 槽位入空闲链
    App->>P: get(旧句柄) → 空指针(代际对不上)
```

分步解说：`acquire` 优先复用空闲链尾的槽位，没有才追加新槽，新槽代际从 1 起（`src/ObjectPool.h:17-26`（`ObjectPool::acquire`））；拿到句柄后立刻 `get` 写入描述与预计算包围盒（`src/Renderer.cpp:73-84`（`Renderer::addObject`））。`release` 清数据、代际加一、槽位回空闲链（`src/ObjectPool.h:38-47`（`ObjectPool::release`））；此后旧句柄在 `lookup` 里因代际不符返回空指针（`src/ObjectPool.h:78-80`（`ObjectPool::lookup`））——调用方不必「记得」对象死了，问一句就知道。
关键数据变化：`slots_` 只增不减；`freeList_` 在删除时变长、复用时变短；被复用槽位的 `generation` 比上次多一。
证据：`src/Renderer.cpp:73-89`（`addObject` / `removeObject`）、`src/ObjectPool.h:17-47`。

推演一个最易错的序列（标注：推演）：加 A → 删 A → 加 B → 再用 A 的句柄 `get`。A 删除时槽 0 代际变 2 并入空闲链；B 复用槽 0，句柄是 `{0, 2}`；A 的旧句柄是 `{0, 1}`，代际对不上，返回空——旧引用安全失效，这正是代际机制要买的东西（依据：`src/ObjectPool.h:45`（`generation` 自增）与 `src/ObjectPool.h:78-80`（校验））。

## 收摊：shutdown 与线程退出

触发条件：调用方显式调 `shutdown`，或 `Renderer` 析构（`src/Renderer.cpp:67-69`）。
参与者：调用方线程、渲染线程。

```mermaid
sequenceDiagram
    participant App as 调用方
    participant RT as 渲染线程
    App->>RT: running = false (relaxed)
    RT->>RT: 本轮循环条件不满足, 退出
    RT->>RT: 若帧还开着, 补 endFrame
    App->>App: thread.join() → impl_.reset()
```

分步解说：先把 `running` 置 false（`src/Renderer.cpp:128`（`Renderer::shutdown`））；渲染线程在循环条件处发现并退出（`src/RenderThread.cpp:16`），若一帧还开着就补一次 `endFrame`（`src/RenderThread.cpp:34-36`）；调用方 join 后整个 `Impl` 释放（`src/Renderer.cpp:129-132`）。
关键数据变化：环形缓冲里还没被消费的命令随 `Impl` 一起消失——**关停会丢弃未画完的帧**，这是代码可直接读出的行为；是否可接受取决于关停时机，仓库内没有关停前清空缓冲的动作，标 `[推断]`：作者假设关停发生在应用结束、丢帧无害。
证据：`src/Renderer.cpp:124-133`（`Renderer::shutdown`）、`src/RenderThread.cpp:16-36`。

## 待确认

- `frame()` 的调用节奏与丢命令的频率关系：1024 容量在多少对象规模下会满，需要真实负载数据。
- 渲染线程空转用 `yield` 让出 CPU（`src/RenderThread.cpp:18`），真实环境下的 CPU 占用与功耗需要测量。

## 关联知识

- [SPSC 环形缓冲的内存序](../../05-modern-cpp/concurrency/spsc-memory-ordering.md)
- [绘制顺序为什么是层、shader、深度](../../06-technical-domains/graphics/draw-order-sorting.md)
