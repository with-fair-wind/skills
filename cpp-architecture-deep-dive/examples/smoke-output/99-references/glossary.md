# 术语表

| 术语 | 一句话解释 | 别名 | 相关链接 |
|---|---|---|---|
| PIMPL | 把类的私有成员整体搬进 .cpp 里的 Impl 结构，头文件只留一个指针，实现改动不再传染编译 | pimpl idiom、不透明指针 | [pimpl-idiom.md](../02-design-patterns/cpp-specific/pimpl-idiom.md) |
| Facade | 给一团复杂组件包一个门面类，调用方只看见少数几个动作 | 门面 | [backend-abstraction.md](../02-design-patterns/structural/backend-abstraction.md) |
| Bridge / Strategy | 把「怎么做」收进可替换的接口后面；谁决定替换、抽象侧有无子类决定叫哪个名字 | 后端抽象 | [backend-abstraction.md](../02-design-patterns/structural/backend-abstraction.md) |
| Observer | 发布者存一张回调名单，事件发生时挨个调用；发布者不认识听众 | 观察者、signal | [observer-pattern.md](../02-design-patterns/behavioral/observer-pattern.md) |
| Command（数据变体） | 把「要做什么」打包成纯数据塞进队列，执行方按序解释执行 | 命令缓冲 | [command-queue-decoupling.md](../01-architecture-design/command-queue-decoupling.md) |
| SPSC | Single-Producer Single-Consumer：一个线程只写、另一个线程只读，可无锁 | 单生产者单消费者 | [spsc-ring-buffer.md](../03-data-structures/fundamental/spsc-ring-buffer.md) |
| 环形缓冲 | 固定容量数组当下标取模环绕的队列；留一格区分满与空 | ring buffer | [spsc-ring-buffer.md](../03-data-structures/fundamental/spsc-ring-buffer.md) |
| 代际（generation） | 槽位的版本号：对象删除时加一，旧句柄因此能被识别为过期 | 世代、epoch | [generational-slot-pool.md](../03-data-structures/fundamental/generational-slot-pool.md) |
| 句柄（Handle） | 指向对象的「下标 + 代际」值类型；问一次就知道对象还在不在 | 稳定句柄 | [generational-slot-pool.md](../03-data-structures/fundamental/generational-slot-pool.md) |
| 对象池 | 预留一排槽位存对象：删除只回收槽位，地址不搬移 | slot pool | [generational-slot-pool.md](../03-data-structures/fundamental/generational-slot-pool.md) |
| LRU | 最近最少使用：刚用过的提到队头，装不下时淘汰队尾 | least recently used | [lru-cache-list-hash.md](../03-data-structures/cache/lru-cache-list-hash.md) |
| 排序键（sortKey） | 把多个排序字段压进一个整数的位段，一次比较完成多级排序 | packed sort key | [packed-sort-key.md](../04-algorithms/rendering/packed-sort-key.md) |
| 视锥剔除 | 用 6 张平面围出相机可见范围，范围外的对象不进渲染流程 | frustum culling | [frustum-culling.md](../04-algorithms/rendering/frustum-culling.md) |
| 正顶点测试 | 取包围盒在平面法线方向最靠外的角，它都在平面背面则整盒在外 | positive vertex test | [frustum-culling.md](../04-algorithms/rendering/frustum-culling.md) |
| draw call | 一次「用这套状态画这批图元」的提交；排序的主要目的之一就是少切状态 | 绘制调用 | [draw-order-sorting.md](../06-technical-domains/graphics/draw-order-sorting.md) |
| 哨兵命令 | 用一个特殊标记值（如 endFrame=true）表达边界，而不是额外协议 | sentinel | [spsc-ring-buffer.md](../03-data-structures/fundamental/spsc-ring-buffer.md) |
| acquire/release | 一对内存序：写方 release 发布（之前的写入不许后移），读方 acquire 读取（之后的读取不许前移） | 内存序 | [spsc-memory-ordering.md](../05-modern-cpp/concurrency/spsc-memory-ordering.md) |
| relaxed | 只保证变量自身原子、最终可见，不建立任何顺序的内存序 | 内存序 | [spsc-memory-ordering.md](../05-modern-cpp/concurrency/spsc-memory-ordering.md) |
| 背压（backpressure） | 消费方来不及时的应对策略：丢弃、等待或覆盖；本项目选丢弃 | 反压 | [command-queue-decoupling.md](../01-architecture-design/command-queue-decoupling.md) |
| 伪共享 | 两个线程各写各的变量却落在同一缓存行，互相把对方刷出缓存 | false sharing | [spsc-ring-buffer.md](../03-data-structures/fundamental/spsc-ring-buffer.md) |
