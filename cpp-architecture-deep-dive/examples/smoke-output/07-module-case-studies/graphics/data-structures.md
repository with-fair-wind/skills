---
module: graphics
analysis_status: 完成
analysis_date: 2026-11-30
source_revision: "none"
analysis_scope: "渲染模块 smoke_renderer：架构、设计模式、算法、数据结构、现代 C++ 五个视角全覆盖"
verification_status: verified
---
# graphics·数据结构
> 类型：项目实现 ｜ 模块：graphics

## 总览

| 结构 | 存什么 | 所属类型 | 证据 |
|---|---|---|---|
| `ObjectPool::slots_` + `freeList_` | 场景对象（描述 + 包围盒），槽位加空闲链 | 自定义（容器骨架用 std） | `src/ObjectPool.h:95-96`（`ObjectPool`） |
| `RenderObject::Handle` | 对象引用（槽位号 + 代际） | 自定义值类型 | `include/smoke/RenderObject.h:15-22`（`RenderObject::Handle`） |
| `DrawItem` / `RenderQueue::items_` | 一帧的待画条目 | 自定义条目 + std `vector` | `src/RenderQueue.h:12-18`（`DrawItem`） |
| `ShaderCache`（`order_` + `items_`） | shader program 的 LRU 顺序与索引 | 自定义组合（std `list` + `unordered_map`） | `src/ShaderCache.h:47-50`（`ShaderCache`） |
| `FrameRingBuffer::slots_` + 原子下标 | 跨线程命令的槽位数组 | 自定义组合（std `vector` + `atomic`） | `src/FrameRingBuffer.h:42-44`（`FrameRingBuffer`） |
| `DrawCommand` / `Aabb` / `Plane` | 命令与几何的纯值类型 | 自定义 | `include/smoke/IRenderBackend.h:9-13`（`DrawCommand`） |

## ObjectPool 的槽位与空闲链——连续存储、永不搬移

存什么：`vector<Slot>`，每个 `Slot` 是 `{T data; uint32 generation; bool alive}`（`src/ObjectPool.h:67-71`（`Slot`）；本项目 `T = ObjectData`，即描述加预计算包围盒，`src/Renderer.cpp:25-28`（`ObjectData`））；`freeList_` 存死槽的下标。
内存布局：槽位数组连续（AoS）；`Slot` 预计 40 字节上下（`ObjectData` 约 32 + 代际 4 + 布尔 1 + 填充，sizeof 估计，[推断]）；空闲链是另一个 `vector<uint32_t>`（`src/ObjectPool.h:95-96`）。
不变量：每个槽位下标要么在 `freeList_` 里恰好出现一次（死槽），要么不在（活槽）。维护它的代码是 `release` 的查表——已死的句柄 `lookup` 返回空、不会重复入链（`src/ObjectPool.h:38-41`（`ObjectPool::release`））。
操作与复杂度：`acquire` O(1)（链尾弹出或尾插新槽）；`get` O(1)（下标直取 + 校验）；`release` O(1)；`forEachAlive` O(全部槽位)——含死槽，这是布局的税（`src/ObjectPool.h:49-56`（`forEachAlive`））。
一次插入或删除要同步更新什么：插入不动别的槽位；删除要同时更新 `generation`、`alive`、`freeList_` 三处（`src/ObjectPool.h:43-46`）。
走一遍最容易出错的变化（推演）：加 A（槽0，gen1）→ 删 A（gen2，入链）→ 加 B（复用槽0，句柄 {0,2}）→ 旧句柄 {0,1} 访问 → 代际不符返回空。对象、地址、句柄三者分开看：槽地址没变，对象换成了 B，旧句柄失效——正是设计目标。
借用期限警告：`acquire` 里 `push_back` 可能令 `slots_` 重新分配，此前 `get` 拿到的 `T*` 全部失效（`src/ObjectPool.h:24`（`slots_.push_back`）、`src/ObjectPool.h:30`（`get` 返回 `&slot->data`））。句柄不受影响（只是下标），指针受影响。本仓库所有 `get` 结果都在当条语句用完（`src/Renderer.cpp:75-83`），没有长期借用。
为什么不用 std 或朴素结构：`std::vector<std::unique_ptr<T>>` 能给稳定地址但访问散、分配多；`unordered_map<Handle,T>` 能给稳定 id 但失去连续遍历。池的注释写明动机——槽位不搬移所以其它线程可放心按 index 寻址、代际免费送「已删除」检测（`src/ObjectPool.h:9-11`），意图出自注释，标 `[推断]`；连续遍历的收益可从 `forEachAlive` 的缓存友好扫描证实。
并发与生命周期：只在调用方线程读写（grep 证据：仅 `Renderer.cpp` 调用，调用关系由 grep 得出）；`T` 的析构只随 `Impl` 整体发生，`release` 只做赋值复位（`src/ObjectPool.h:43`）——对 `T` 的隐式要求是可默认构造、可赋值。
证据：`src/ObjectPool.h:12-97`（`ObjectPool`）。

## Handle——8 字节值句柄

存什么：`{uint32 index; uint32 generation}`，`valid()` 排除从未使用的零代际（`include/smoke/RenderObject.h:15-22`（`RenderObject::Handle`））。
内存布局：8 字节、标准布局、可安全 memcpy 与跨线程按值传（`DrawCommand` 里就装着它）。
不变量：generation 恒等于该 index 当前槽位的代际，句柄才有效；失效判定完全在 `ObjectPool::lookup`，句柄自己不携带状态。
操作与复杂度：复制 O(1)、比较需自写（本仓库未提供比较运算符，句柄不做键）。
为什么不用裸指针或纯 index：纯 index 无法识别复用（上面走查的序列就是反例）；指针会随扩容失效。句柄是两者缺点的交集规避——一次校验买回安全。
并发与生命周期：值类型无生命周期；32 位代际理论回绕需每槽约 43 亿次复用，实际不可达（[推断]）。
证据：`include/smoke/RenderObject.h:13-21`（`RenderObject`）、`src/ObjectPool.h:73-82`（`lookup`）。

## DrawItem 与 items_——每帧重建的扁平数组

存什么：一帧的待画条目：句柄、64 位排序键、深度、层、shaderId（`src/RenderQueue.h:12-18`（`DrawItem`））。
内存布局：AoS 扁平 `vector`；`DrawItem` 预计 32 字节（8+8+4+4+4，含填充，sizeof 估计，[推断]）。排序键重复存了 layer/shaderId 的打包值，原字段保留以便打包时读、调试时看。
不变量：`sortKey` 对 `layer/shaderId/clipDepth` 的编码关系只在 `sort()` 里建立一次；提交阶段（`frame` 的提交循环）不再改它。
操作与复杂度：`submit` 均摊 O(1)；`sort` O(n log n)；`clear` O(n) 置 size 为 0、容量保留（标准行为）——所以每帧重建不重新分配内存，排序复用同一块缓冲（`src/RenderQueue.h:30`（`clear`））。
一次插入要同步更新什么：无额外索引，单容器自洽。
走一遍扩容变化（推演）：连续两帧对象数从 100 涨到 10000——第一帧分配，第二帧 `clear` 后复用已扩大的容量，不再分配。迭代器跨帧无效是显然的，条目本身就是每帧重算的。
为什么不用 std：`priority_queue` 不稳定、不支持逐帧清空重建的用法；裸 `vector` + `stable_sort` 十五行讲清全部语义（`src/RenderQueue.cpp:7-24`）。
并发与生命周期：调用方线程专用；渲染线程拿到的是拷进环形缓冲的命令值，不共享此容器。
证据：`src/RenderQueue.h:12-34`（`DrawItem` / `RenderQueue`）、`src/RenderQueue.cpp:7-24`。

## ShaderCache 的双容器——链表管顺序、哈希表管查找

这个结构实现的是一个 LRU 缓存（最近最少使用：刚用过的挪到队头，装不下时淘汰队尾的「最久未用」项），目的是让编译昂贵的 shader program 尽量留在 GPU 侧。淘汰策略能成立，靠的是「队尾永远是最久没被用过的那个」这条队规。

存什么：`std::list<pair<Key,programId>>` 按最近使用顺序排队，`unordered_map<Key, list::iterator>` 提供按键直查（`src/ShaderCache.h:47-50`（`ShaderCache`））。`Key` 是 64 位 shaderId，`programId` 是 GPU 侧 program 的名字（`src/ShaderCache.h:15-16`）。
内存布局：链式（节点堆分配）加哈希桶；每项两份开销。
前提先说：`std::list` 的节点被 `splice` 搬动时，指向该节点的迭代器不失效；只有节点被删除，迭代器才失效。这套设计全押在这条性质上——所以哈希表里存「迭代器」而不是指针或下标。
不变量：哈希表里每个键的迭代器必须指向链表中该键的节点——一一对应。维护点是三处同步更新：get 命中的 splice（`src/ShaderCache.h:26`）、put 已存在的更新加 splice（`src/ShaderCache.h:34`）、put 新项的插入与登记（`src/ShaderCache.h:41-42`）。漏了 splice 只是「最近使用」顺序记错（淘汰对象会选错）；漏了删除路径的清理才会产生悬空迭代器——两种错的后果不同。
操作与复杂度：get/put 均摊 O(1)——「均摊」指偶发的哈希扩容成本摊到多次操作上，单次仍是常数（依据：一次哈希查找加常数工作量的 splice）。
走一遍淘汰（推演；容量 2，链表 `[k2, k1]`，k2 在队尾）：

| 步骤 | 数据怎样变化 | 为什么还能得到正确结果 |
|---|---|---|
| put(k3)，已满 | 先 `items_.erase(k2)` 删哈希项，再 `order_.pop_back()` 删链表节点（`src/ShaderCache.h:38-39`） | 先删索引再删节点：顺序反了节点先亡，哈希表里留下悬空迭代器 |
| 插入 k3 | `emplace_front` 进队头，`items_[k3] = begin()` 登记（`src/ShaderCache.h:41-42`） | 「队头=最新、队尾=最久未用」的对应关系保持 |

为什么不用 std：标准库没有现成 LRU 容器。只用一个 `unordered_map`：查得快，但不知道「最久未用」是谁，淘汰要扫全表 O(n)（n 为缓存条目数；「map 加时间戳找最旧」就是这个思路——每项存最后使用时间，淘汰时线性扫描取最小）；只用一个 `list`：淘汰快，但 get 要从头扫到尾 O(n)。两个容器各补对方的短板。
并发与生命周期：只被调用 `Renderer::frame` 的调用方线程读写，渲染线程不碰它；链表节点随缓存对象一起生灭。
证据：`src/ShaderCache.h:13-51`（`ShaderCache`）。

## FrameRingBuffer 的槽位与双下标——一格留空换无锁

存什么：`vector<T>` 槽位（T = `DrawCommand`，平凡可拷贝），加两个 `atomic<size_t>` 下标（`src/FrameRingBuffer.h:42-44`（`FrameRingBuffer`））。
内存布局：连续数组，容量构造时定死 1024（`src/Renderer.cpp:59`）；两个 8 字节原子下标分属两缓存行，无填充隔离（同缓存行伪共享的可能，sizeof 与布局估计，[推断]）。
不变量：未消费元素恰好占据 `(tail, head)` 模区间；head 只有生产者写、tail 只有消费者写（`src/FrameRingBuffer.h:43-44` 注释明示）；满判定留一格（next==tail），故有效容量是 1023。
操作与复杂度：tryPush/tryPop O(1)、零分配；满/空各返回 false，不等待。
一次入队要同步更新什么：写槽后必须 release 发布 head（`src/FrameRingBuffer.h:24`）——顺序错了消费者会读到半写槽位；内存序详见 [SPSC 环形缓冲的内存序](../../05-modern-cpp/concurrency/spsc-memory-ordering.md)。
走一遍扩容变化：不存在——容量固定是设计决定（不扩容才能无锁），代价是 1024 上界写死在 `Impl` 构造。
为什么不用 std：标准库（C++17）没有固定容量无锁 SPSC 队列；互斥锁队列阻塞生产者，违背「满则丢、不等待」的既定策略（`src/FrameRingBuffer.h:10` 注释）。
并发与生命周期：两线程各写一头；缓冲随 `Impl` 生死，`shutdown` 不清空缓冲——未消费命令直接随对象销毁（`src/Renderer.cpp:124-133`（`shutdown`））。
证据：`src/FrameRingBuffer.h:12-45`（`FrameRingBuffer`）。

## 待确认

- 伪共享：head 与 tail 两个原子是否落在同一缓存行，需要真实平台测量或汇编确认；1024 规模下是否可感知同样需要测量。
- `ObjectData` 与 `DrawItem` 的实际 `sizeof` 与填充：需要目标平台编译期断言或测量。
- 渲染线程若将来按句柄取数，池的「只读也需同步」问题会出现——当前架构没有这个访问，无法评估，需要真实后端设计确认。

## 关联知识

- [代际槽位池：稳定地址加过期检测](../../03-data-structures/fundamental/generational-slot-pool.md)
- [SPSC 环形缓冲](../../03-data-structures/fundamental/spsc-ring-buffer.md)
- [LRU 缓存的 list + 哈希表实现](../../03-data-structures/cache/lru-cache-list-hash.md)
