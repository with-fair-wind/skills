---
module: graphics
analysis_status: 完成
analysis_date: 2026-11-30
source_revision: "none"
analysis_scope: "渲染模块 smoke_renderer：架构、设计模式、算法、数据结构、现代 C++ 五个视角全覆盖"
verification_status: verified
---
# graphics（smoke_renderer 渲染模块：剔除、排序、跨线程提交、后端抽象）

## 10 分钟读懂

- 它干什么：调用方拿句柄增删对象、每帧给一个视图投影矩阵；模块剔掉看不见的对象，按「层 → shader → 深度」排序，把绘制命令交给独立渲染线程去调后端接口。
- 分几块：门面（Renderer/Impl）、CPU 决策（对象池、视锥、绘制队列、shader 缓存）、跨线程通道（SPSC 环形缓冲）、渲染线程与后端（renderThreadMain、IRenderBackend）。
- 最值得学的 3 个设计：句柄加代际代替指针（悬空访问免费变空指针）、一次整数比较完成三级排序（64 位排序键）、固定容量满则丢弃的命令队列（延迟上界确定）。
- 为什么这么设计：GPU 比 CPU 慢且异步，决策与执行必须隔开；句柄加代际让跨线程/跨帧引用的安全检查变成一次整数比较；排序键打包让昂贵的三级排序退化成一次整数比较。

## 进度

| 文档 | 状态 |
|---|---|
| architecture.md | 完成 |
| core-abstractions.md | 完成 |
| execution-flow.md | 完成 |
| design-patterns.md | 完成 |
| algorithms.md | 完成 |
| data-structures.md | 完成 |
| cpp-design.md | 完成 |
| design-review.md | 完成 |

## 发现清单

| # | 发现（一句话说明） | 视角 | 证据 | 解决什么问题 | 代价/注意 | 确定性 | 详见 |
|---|---|---|---|---|---|---|---|
| 1 | 对外只有 4 个 public 头，实现头全在 src/，物理隔离由 CMake include 路径保证 | 架构 | `CMakeLists.txt:14-15`（`target_include_directories`） | 调用方看不见实现细节，实现改动不传染编译 | 调试时要进 src/ 才能看到全貌 | 实证 | [architecture.md](architecture.md) |
| 2 | CPU 决策与 GPU 执行分属两个线程，中间只有一张 1024 容量的命令环形缓冲 | 架构 | `src/Renderer.cpp:59`（`Impl::ring`）、`src/Renderer.cpp:62-63`（`Impl::thread`） | 后端慢不拖调用方 | 队满丢命令；需要原子同步与显式 join | 实证 | [architecture.md](architecture.md) |
| 3 | Renderer 用 PIMPL 把十项状态全藏进 Impl，头文件只留一个 unique_ptr | 架构 | `include/smoke/Renderer.h:37-38`（`Renderer`） | 头文件稳定，编译隔离 | 每次调用多一次指针间接 | 实证 | [architecture.md](architecture.md) |
| 4 | 后端可替换点收敛到一个接口头加工厂函数 | 架构 | `include/smoke/IRenderBackend.h:26`（`createOpenGLBackend`） | 换图形 API 不动 CPU 侧 | 每次绘制一次虚调用 | 实证 | [architecture.md](architecture.md) |
| 5 | 帧时序由数据驱动：帧尾哨兵命令标记一帧的边界 | 架构 | `src/RenderThread.cpp:21-31`（`renderThreadMain`） | 渲染线程与调用方解耦帧节奏 | 每帧占一个队列槽位 | 实证 | [execution-flow.md](execution-flow.md) |
| 6 | 关停直接停线程，未消费的命令随 Impl 一起丢弃 | 架构 | `src/Renderer.cpp:124-133`（`Renderer::shutdown`）、`src/RenderThread.cpp:34-36`（`renderThreadMain`） | 关停路径简单不悬空 | 关停时丢未画完的帧；作者假设发生在应用结束，[推断] | 实证 | [execution-flow.md](execution-flow.md) |
| 7 | 对象数据只在调用方线程读写，渲染线程只拿句柄值 | 架构 | `src/Renderer.cpp:73-89`（`addObject`/`removeObject`）、`src/RenderThread.cpp:12-13`（`renderThreadMain` 参数） | 无锁正确性靠分工不靠锁 | 真实后端按句柄取数的管道仓库内不存在（见待确认） | 实证 | [core-abstractions.md](core-abstractions.md) |
| 8 | 门面 Facade：Renderer 把池/视锥/队列/缓存/线程收成四个动作 | 设计模式 | `include/smoke/Renderer.h:16-34`（`Renderer`） | 调用方无需知道内部阶段 | 内部阶段无法单独替换 | 实证 | [design-patterns.md](design-patterns.md) |
| 9 | PIMPL 惯用法（编译隔离门面），配默认移动、显式收线程 | 设计模式 | `src/Renderer.cpp:52-64`（`Renderer::Impl`） | 头文件稳定 | 一次间接；析构必须显式收线程 | 实证 | [design-patterns.md](design-patterns.md) |
| 10 | 后端抽象：接口 + 工厂，Bridge/Strategy 家族的单实现退化形 | 设计模式 | `include/smoke/IRenderBackend.h:17-26`（`IRenderBackend`） | 换后端不改调用方 | 虚调用间接 | 实证 | [design-patterns.md](design-patterns.md) |
| 11 | DrawCommand 是进队列延迟执行的值命令（Command 的数据变体），帧边界用哨兵表达 | 设计模式 | `include/smoke/IRenderBackend.h:9-13`（`DrawCommand`）、`src/Renderer.cpp:116-118`（`Renderer::frame`） | 决策与执行跨线程解耦、可排队可丢弃 | 命令纯数据无行为，语义靠哨兵字段 | 实证 | [design-patterns.md](design-patterns.md) |
| 12 | 观察者 RenderSignal：无注销、寿命由连接方保证的极简变体 | 设计模式 | `include/smoke/RenderSignal.h:8-20`（`RenderSignal`） | 帧结束事件解耦通知 | 悬空回调风险转移给连接方 | 实证 | [design-patterns.md](design-patterns.md) |
| 13 | 句柄 + 注册表：ObjectPool 即注册表，代替裸指针暴露 | 设计模式 | `src/ObjectPool.h:73-82`（`ObjectPool::lookup`） | 悬空访问可检测（返回空指针） | 句柄 8 字节 + 每次访问一次校验 | 实证 | [design-patterns.md](design-patterns.md) |
| 14 | RenderQueue/Frustum/ShaderCache 直接组合不用模式：无可替换维度 | 设计模式 | `src/RenderQueue.h:20`（`RenderQueue`）、`src/Frustum.h:13`（`Frustum`）、`src/ShaderCache.h:13`（`ShaderCache`） | 不为隔离不存在的变化添间接 | 无 | 实证 | [design-patterns.md](design-patterns.md) |
| 15 | 排序键位打包：layer<<48 \| shader<<32 \| depth32，一次整数比较等于三级排序 | 算法 | `src/RenderQueue.cpp:16-20`（`RenderQueue::sort`） | 排序比较便宜，同 shader 相邻减少状态切换 | 每级位宽有限（16/16/32），深度量化到整数 | 实证 | [algorithms.md](algorithms.md) |
| 16 | stable_sort 保持同 key 条目的提交顺序，兜底量化误差、避免抖动 | 算法 | `src/RenderQueue.cpp:22-23`（`RenderQueue::sort`） | 绘制顺序可复现 | 需要 O(n) 额外内存（标准行为） | 实证 | [algorithms.md](algorithms.md) |
| 17 | 视锥剔除：Gribb-Hartmann 平面提取 + 正顶点 AABB 测试，逐平面提前返回 | 算法 | `src/Frustum.h:21-26`（`setFromViewProjection`）、`src/Frustum.h:31-41`（`intersects`） | 不可见对象不进队列、不耗 GPU | 每对象最多 6 次平面测试 | 实证 | [algorithms.md](algorithms.md) |
| 18 | 深度投影带 w<=0 后方防护并量化到 0~1 | 算法 | `src/Renderer.cpp:31-47`（`clipDepthOf`） | 相机后方对象不产生无意义深度键 | 近处深度被 32 位量化截断 | 实证 | [algorithms.md](algorithms.md) |
| 19 | LRU 淘汰：list + 哈希表 O(1) 命中提升与队尾淘汰，提交循环顺手触碰 | 算法 | `src/ShaderCache.h:21-43`（`ShaderCache::get`/`put`）、`src/Renderer.cpp:114-116`（`Renderer::frame`） | 昂贵的 shader program 留给常用者 | 每条目一次哈希查找 + 可能一次节点搬移 | 实证 | [algorithms.md](algorithms.md) |
| 20 | SPSC 环形缓冲：满则 tryPush 失败，背压策略就是丢弃且无统计 | 算法 | `src/FrameRingBuffer.h:16-26`（`FrameRingBuffer::tryPush`）、`src/Renderer.cpp:116`（`Renderer::frame`） | 延迟上界确定，不无限堆积 | 极端时丢命令静默发生 | 实证 | [algorithms.md](algorithms.md) |
| 21 | 代际槽位池：vector 连续槽位 + LIFO 空闲链 + 代际计数 | 数据结构 | `src/ObjectPool.h:95-96`（`ObjectPool`）、`src/ObjectPool.h:17-26`（`acquire`） | 稳定地址、槽位复用、过期句柄检测 | 存活遍历要扫全部槽位（含死槽） | 实证 | [data-structures.md](data-structures.md) |
| 22 | Handle 是 8 字节值类型（index + generation），valid() 排除零代际 | 数据结构 | `include/smoke/RenderObject.h:15-22`（`RenderObject::Handle`） | 跨线程跨帧传引用安全 | 32 位代际理论回绕实际不可达，[推断] | 实证 | [data-structures.md](data-structures.md) |
| 23 | 池的 T* 借用只在取得当条语句内安全：acquire 扩容可能使先前指针失效 | 数据结构 | `src/ObjectPool.h:24`（`slots_.push_back`）、`src/ObjectPool.h:30`（`ObjectPool::get` 返回 `&slot->data`） | 借用期限必须短；本仓库均在取得后立刻使用 | 长期持有 get 返回指针是潜在悬空 | 实证 | [data-structures.md](data-structures.md) |
| 24 | DrawItem 冗余保存 layer/shaderId/clipDepth；items_ 每帧 clear 保容量复用内存 | 数据结构 | `src/RenderQueue.h:12-18`（`DrawItem`）、`src/RenderQueue.h:30`（`clear`） | 打包排序键不用回查对象；每帧重建不重新分配 | 每条约 32 字节（sizeof 估计，[推断]） | 实证 | [data-structures.md](data-structures.md) |
| 25 | ShaderCache 双容器不变量：map 的值是 list 迭代器，三处同步更新 | 数据结构 | `src/ShaderCache.h:26`、`src/ShaderCache.h:34`、`src/ShaderCache.h:41-42`（`ShaderCache`） | O(1) 查找 + O(1) 重排兼得 | 漏更新一处即悬空迭代器 | 实证 | [data-structures.md](data-structures.md) |
| 26 | 环形缓冲槽位数组 + 两原子下标，容量固定不扩容，有效容量 1023 | 数据结构 | `src/FrameRingBuffer.h:42-44`（`FrameRingBuffer`） | 无锁、运行期零分配 | 容量 1024 写死；留一格判满 | 实证 | [data-structures.md](data-structures.md) |
| 27 | 成员线程在 Impl 构造时即启动，收尾 join 在 shutdown | C++ | `src/Renderer.cpp:62-63`（`Impl::thread`）、`src/Renderer.cpp:128-131`（`shutdown`） | 对象可用即线程在跑 | 构造顺序敏感；忘 join 即 terminate | 实证 | [cpp-design.md](cpp-design.md) |
| 28 | SPSC 同步只用 acquire/release，退出旗标用 relaxed | C++ | `src/FrameRingBuffer.h:18`、`src/FrameRingBuffer.h:24`、`src/FrameRingBuffer.h:30`、`src/FrameRingBuffer.h:35`（`tryPush`/`tryPop`） | 最小必要的跨线程同步 | relaxed 只求最终可见，不建立顺序 | 实证 | [cpp-design.md](cpp-design.md) |
| 29 | move-only 门面：声明移动即隐式删拷贝，移动后旧对象 shutdown 为 no-op | C++ | `include/smoke/Renderer.h:24-25`（`Renderer`）、`src/Renderer.cpp:70-71`、`src/Renderer.cpp:125-127`（`shutdown` 空判断） | 线程与队列不随拷贝复制 | 移动后旧对象「无害但无效」 | 实证 | [cpp-design.md](cpp-design.md) |
| 30 | 线程入口参数按值拷贝，引用必须 std::ref 显式包裹 | C++ | `src/Renderer.cpp:62-63`（`std::ref(ring)` 等） | 避免 thread 构造复制整个缓冲 | 漏包 std::ref 复制一份缓冲，编译不报错 | 实证 | [cpp-design.md](cpp-design.md) |
| 31 | enum class Layer 与定宽整型贯穿句柄与排序键，位布局确定 | C++ | `include/smoke/RenderObject.h:7-11`（`Layer`）、`include/smoke/RenderObject.h:16-18`（`Handle` 字段） | 跨编译器位布局可预期 | 无运行期代价 | 实证 | [cpp-design.md](cpp-design.md) |
| 32 | 空桩后端类用 final 加匿名命名空间：内部链接，便于去虚化 | C++ | `src/OpenGLBackend.cpp:8-12`（`OpenGLBackend`） | 桩不进符号表，不依赖 GL 环境 | 去虚化是否发生需汇编确认（待确认） | 实证 | [cpp-design.md](cpp-design.md) |
| 33 | 错误处理全程静默降级：布尔、空指针、no-op，无异常无断言 | C++ | `src/FrameRingBuffer.h:21`（`tryPush` 返回 false）、`src/ObjectPool.h:38-41`（`release` 忽略无效句柄）、`src/Renderer.cpp:116`（`tryPush` 返回值被丢弃） | 高频路径零开销 | 失败无记录，排查无抓手 | 实证 | [cpp-design.md](cpp-design.md) |
| 34 | RenderObject 是空结构体，Handle 做成嵌套类型（namespace 的替代写法） | C++ | `include/smoke/RenderObject.h:15-22`（`RenderObject`） | 句柄与层定义收拢在一处 | 无数据成员，仅组织用途 | 实证 | [cpp-design.md](cpp-design.md) |

## 待确认

- 渲染线程按句柄取真实几何与 GPU 资源的管道：空桩 `draw` 忽略命令内容（`src/OpenGLBackend.cpp:20-25`），需要真实 OpenGL 实现代码。
- `ShaderCache::put` 的调用方（谁触发 program 编译并入缓存）：仓库内 `put` 无调用点（grep 证据），需要真实后端代码。
- `RenderSignal::connect` 的实际订阅者：仓库内 `connect` 无调用点（grep 证据），需要真实使用方代码。
- 丢命令是否可接受：1024 容量在真实对象规模与渲染速度下会不会满，需要性能测量。
- 32 位 generation 回绕：需要每槽位约 43 亿次复用才发生，实际不可达，此判断为推断，需要使用时长数据佐证。
- 层 / shaderId 超 16 位串位污染：`src/RenderQueue.cpp:18-19` 无范围检查，需要真实调用方的取值范围数据。
- `final` + 匿名命名空间的去虚化是否真实发生：需要目标编译器的汇编或基准证据。

## 本模块文档

| 文档 | 回答的问题 | 状态 |
|---|---|---|
| [architecture.md](architecture.md) | 模块怎么分层、依赖朝哪流、边界在哪 | 完成 |
| [core-abstractions.md](core-abstractions.md) | 核心抽象各自是谁、谁创建谁销毁 | 完成 |
| [execution-flow.md](execution-flow.md) | 关键流程怎么走 | 完成 |
| [design-patterns.md](design-patterns.md) | 用了哪些协作方式、代价是什么 | 完成 |
| [algorithms.md](algorithms.md) | 哪些算法决定结果或成本 | 完成 |
| [data-structures.md](data-structures.md) | 数据为什么这样组织 | 完成 |
| [cpp-design.md](cpp-design.md) | 哪些 C++ 选择影响设计 | 完成 |
| [design-review.md](design-review.md) | 设计好不好、替代方案是什么 | 完成 |

## 关联知识

- [命令队列解耦：把决策与执行隔开](../../01-architecture-design/command-queue-decoupling.md)
- [PIMPL 惯用法](../../02-design-patterns/cpp-specific/pimpl-idiom.md)
- [后端抽象：Bridge 与 Strategy 的取舍](../../02-design-patterns/structural/backend-abstraction.md)
- [观察者模式与无注销变体](../../02-design-patterns/behavioral/observer-pattern.md)
- [代际槽位池：稳定地址加过期检测](../../03-data-structures/fundamental/generational-slot-pool.md)
- [SPSC 环形缓冲](../../03-data-structures/fundamental/spsc-ring-buffer.md)
- [LRU 缓存的 list + 哈希表实现](../../03-data-structures/cache/lru-cache-list-hash.md)
- [位打包排序键](../../04-algorithms/rendering/packed-sort-key.md)
- [视锥剔除：平面提取与正顶点测试](../../04-algorithms/rendering/frustum-culling.md)
- [SPSC 环形缓冲的内存序](../../05-modern-cpp/concurrency/spsc-memory-ordering.md)
- [绘制顺序为什么是层、shader、深度](../../06-technical-domains/graphics/draw-order-sorting.md)
