---
module: graphics
analysis_status: 完成
analysis_date: 2026-11-30
source_revision: "none"
analysis_scope: "渲染模块 smoke_renderer：架构、设计模式、算法、数据结构、现代 C++ 五个视角全覆盖"
verification_status: verified
---
# graphics·算法
> 类型：项目实现 ｜ 模块：graphics

## 总览

| 算法 | 用在哪 | 复杂度 | 证据 |
|---|---|---|---|
| 位打包排序键 + 稳定排序 | `RenderQueue::sort`，每帧一次 | 打包 O(n)；排序 O(n log n) 比较 | `src/RenderQueue.cpp:7-24`（`RenderQueue::sort`） |
| 视锥剔除（平面提取 + 正顶点测试） | `Renderer::frame` 剔除步，每帧每对象 | 提取 O(1)；每对象 ≤6 平面、逐平面早退 | `src/Frustum.h:16-41`（`Frustum`） |
| 深度投影与量化 | `clipDepthOf`，每可见对象 | O(1)（约 28 次浮点运算，估算） | `src/Renderer.cpp:31-47`（`clipDepthOf`） |
| LRU 触摸与淘汰 | `ShaderCache`，提交循环每条目 | 命中/淘汰均摊 O(1) | `src/ShaderCache.h:21-43`（`ShaderCache`） |
| SPSC 环形缓冲的满空判定与丢弃 | `tryPush`/`tryPop`，每命令 | O(1)，零分配 | `src/FrameRingBuffer.h:16-37`（`FrameRingBuffer`） |

规模变量说明：n = 本帧可见对象数（剔除后）；m = 提交的命令数（≤ n+1）；缓存容量固定 64、队列容量固定 1024。所有复杂度均来自对循环结构与容器操作的直接推导，本文没有实测数字；涉及性能的表述只写行为，不写省了多少时间。

## 位打包排序键——一次整数比较顶三级排序

问题：每帧要按「层 → shader → 深度」给绘制对象排队。不打包的话，每次比较要依次比层、比 shader、比深度，最多三次字段比较外加分支判断，排序全程反复付这笔开销；目标是把三级裁决压成一次整数比较。
输入输出与规模变量：输入 n 个 `DrawItem`——每个可见对象一条的条目结构，装着句柄、层、shaderId 和 0~1 的投影深度（`src/RenderQueue.h:12-18`（`DrawItem`））；输出是按 `sortKey` 升序的同一数组。
步骤：

1. 深度截断到 [0,1]，乘 4294967295 取整成 32 位（`src/RenderQueue.cpp:10-17`）；
2. 按 `(layer << 48) | (shaderId << 32) | depthBits` 打包成 64 位键（`src/RenderQueue.cpp:18-20`）——位段划分是：层占最高 16 位、shaderId 占中间 16 位、深度占低 32 位，三段互不重叠；
3. `std::stable_sort` 一次排序（`src/RenderQueue.cpp:22-23`）。

小输入走一遍（推演；输入四项：A=层2/s9/深0.8，B=层2/s3/深0.3，C=层1/s5/深0.9，D=层2/s3/深0.3）：

| 步骤 | 数据怎样变化 | 为什么还能得到正确结果 |
|---|---|---|
| 量化深度 | 0.8→3435973836，0.3→1288490188，0.9→3865470566 | 线性映射保持大小关系 |
| 打包 | C 的 key < B、D、A 的 key（层在最高 16 位） | 字段位段互不重叠，整数比较等价于逐字段优先级比较 |
| 稳定排序 | 结果顺序 C, B, D, A——B 与 D 同 key，保持提交顺序 | `stable_sort` 不交换相等的元素 |

复杂度及依据：打包 O(n)；排序 O(n log n) 次比较、每次比较是一次整数比较（依据：标准比较排序的复杂度下界 + 这里的比较就是 `<`）；额外空间：常见实现为 O(n) 归并缓冲（来源：cppreference 对 `std::stable_sort` 的描述；「多遍稳定归并」指内存不够时改用分趟合并来完成稳定排序，属标准行为而非本仓库代码）。
不打包会怎样（推演）：比较函数写成「先比层、相等再比 shader、再相等比深度」，每次比较最多三次字段比较；字段分散在不同地址，分支预测也更难——排序要做的比较接近 O(n log n) 次，这笔开销被乘的次数也接近那么多。打包后每次比较只剩一次 `<`。
边界与退化：层或 shaderId 超过 16 位会串位污染高位，代码未做范围检查（`src/RenderQueue.cpp:18-19`），已列待确认；深度乘 4294967295 后最大恰好是 4294967295，等于 `uint32` 能装下的最大值（2^32−1），刚好不溢出（`src/RenderQueue.cpp:16-17`）；大量同 key 条目时，它们的相对次序保持提交顺序——这不是排序变差，而是 `stable_sort` 的语义保证，正好被用来消除同类对象的逐帧抖动。
为什么是「层 → shader → 深度」这个优先级：见 [绘制顺序为什么是层、shader、深度](../../06-technical-domains/graphics/draw-order-sorting.md)，一句话版——GPU 每换一次绘制状态（比如换一个 shader 程序）就要重新配置一段渲染管线，成本可观；把「最影响分组」的字段放高位，同 shader 的对象就自然相邻，状态切换最少。
证据：`src/RenderQueue.cpp:7-24`（`RenderQueue::sort`）。

## 视锥剔除——平面提取与正顶点测试

问题：视锥外的对象不该进队列、不该耗排序与 GPU；判断必须便宜到值得做。
输入输出与规模变量：输入 16 个 float 的列主序视图投影矩阵、每对象 AABB；输出「可见/不可见」布尔。平面数固定 6，不随 n 变。
步骤：提取——矩阵的 w 行与 x/y/z 行相加减、归一化，得左右下上近远 6 个平面（`src/Frustum.h:21-26`（`setFromViewProjection`））；测试——对每个平面取 AABB 在法线方向上最靠外的「正顶点」，代入平面方程，小于 0 即整盒在背面，立即返回剔除（`src/Frustum.h:31-41`（`intersects`））。
小输入走一遍（推演；取 left 平面 n=(-1,0,0)、d=1，可见区域 x≤1；盒子 minX=2、maxX=3）：

| 步骤 | 数据怎样变化 | 为什么还能得到正确结果 |
|---|---|---|
| 取正顶点 | nx=-1≤0 → px=minX=2 | 法线朝 -x，盒子上「最可能可见」的点是 x 最小的那个 |
| 代入方程 | -1×2 + 1 = -1 < 0 | 最靠外的点都在背面，整盒必在外 |
| 提前返回 | 剩余 5 个平面不再测 | 六个平面是「与」关系，一个否定即全盘否定 |

复杂度及依据：提取 O(1)（固定 12 次行加减 + 6 次 `sqrt`，`src/Frustum.h:48-66`）；测试每对象最多 6 次平面测试（每次 3 乘 2 加 1 比较），逐平面早退——空场景外的多数对象会在前几个平面被判出，平均工作量低于上界（依据：`src/Frustum.h:37` 遇负即 return）。额外空间 0。
边界与退化：退化平面（法线长度 ≤1e-8）跳过归一化（`src/Frustum.h:59-64`）；归一化对「正顶点 + 符号测试」其实非必需——尺度不影响符号，所以退化平面不破坏剔除正确性，只失去「距离」语义（本文档集内没有用到距离）；完全包含视锥的大盒子永远报「可见」，不会被误剔（正顶点测试的保守性）。
证据：`src/Frustum.h:12-41`（`Frustum`）、`src/Renderer.cpp:97-99`（剔除调用点）。

## 深度投影与量化——给相机后方的对象一个安全的键

问题：排序键需要 0~1 深度；相机后方（w≤0）的对象直接除会出垃圾值。
输入输出：输入列主序矩阵 + 物体中心 3 float；输出 0~1 的 `clipDepth`。
步骤：三行各 4 乘加算出 z、一行算 w（`src/Renderer.cpp:32-35`）；w≤0 直接推到最远 1.0（`src/Renderer.cpp:36-38`）；否则 depth = 0.5 + 0.5×(z/w)（`src/Renderer.cpp:39`）再截断到 [0,1]（`src/Renderer.cpp:40-45`）。
小输入走一遍（推演；单位投影下 z=-5 → z/w=-5，z=+5 → +5）：

| 步骤 | 数据怎样变化 | 为什么还能得到正确结果 |
|---|---|---|
| 中心 z=-5 | depth = 0.5-2.5 = -2 → 截为 0 | 超出近平面按「最近」排，键仍有效 |
| 中心 z=+5 | depth = 0.5+2.5 = 3 → 截为 1 | 超出远平面按「最远」排 |
| 中心在相机后（w=-1） | 直接得 1.0 | 除法会翻转大小关系，先防住 |

复杂度及依据：每对象 O(1)，约 28 次浮点运算（来源：按表达式逐项数出来的估算，非实测）。
边界与退化：量化到 32 位后，深度极近的物体可能同键——次序由稳定排序兜底（见上节）；w=0 与 w<0 同样按最远处理，不做区分。
证据：`src/Renderer.cpp:31-47`（`clipDepthOf`）、`src/Renderer.cpp:103`（调用点）。

## LRU——每帧顺手触摸，满了淘汰队尾

问题：shader 编译昂贵，64 个槽位装不下所有 program 时，必须决定留谁。
输入输出与规模变量：输入 shaderId（提交循环逐个来）；输出命中与否。容量固定 64（`src/Renderer.cpp:57`）。
步骤：`get` 命中则把该节点 `splice` 到链表头（`src/ShaderCache.h:26`）；`put` 已存在则更新值并提前；满容量则先淘汰链表尾（最久未用）再插队头（`src/ShaderCache.h:30-43`（`ShaderCache::put`））。触碰点在提交循环：本帧排进队列的 shader 逐个 `get`（`src/Renderer.cpp:114-116`）。
小输入走一遍（推演；容量 2）：

| 步骤 | 数据怎样变化 | 为什么还能得到正确结果 |
|---|---|---|
| get(k1) | 未命中，返回 false | 空缓存，调用方加载后 put |
| put(k1)、put(k2) | 链表 [k2, k1] | 新项进队头 |
| get(k1) | 命中，链表变 [k1, k2] | splice 挪节点，迭代器不失效（O(1)） |
| put(k3) | 淘汰队尾 k2，链表 [k3, k1] | 队尾恒为最久未用 |

复杂度及依据：get 平均 O(1)（哈希查找）+ O(1) splice（依据：`std::list::splice` 按迭代器搬移是常数）；put 同级，满时 O(1) 淘汰（`src/ShaderCache.h:37-40`）。额外空间每项一个链表节点加一个哈希表项。
边界与退化：淘汰是单次 `if` 不是循环（`src/ShaderCache.h:37`），容量为 0 时插入后 size 会超过容量——本模块容量固定 64，不触发，已列待确认；哈希最坏 O(n) 属标准行为，不另计。
证据：`src/ShaderCache.h:13-51`（`ShaderCache`）、`src/Renderer.cpp:114-116`（触碰点）。

## SPSC 环形缓冲——满空判定与丢弃策略

问题：两个线程交接命令，任何一方都不能阻塞（渲染线程阻塞浪费调用方时间，调用方阻塞违背「宁可丢帧」的取舍）。
输入输出与规模变量：输入 `DrawCommand`；输出成功/失败布尔。容量 1024（`src/Renderer.cpp:59`）。
步骤：push 读 tail（acquire），算 next=(head+1)%cap，next==tail 判满返回 false；否则写槽、release 发布 head（`src/FrameRingBuffer.h:16-26`）。pop 对称：读 head（acquire），相等判空，取槽后 release 前进 tail（`src/FrameRingBuffer.h:28-37`）。
小输入走一遍（推演；容量 3）：

| 步骤 | 数据怎样变化 | 为什么还能得到正确结果 |
|---|---|---|
| push A、push B | 槽0=A、槽1=B，head=2 | next≠tail，正常入队 |
| push C | next=(2+1)%3=0==tail → 满，失败 | 留一格区分满与空：实际容量 = 3-1 |
| pop A | tail=1；再 push C：槽2=C，head=0 绕回 | 下标取模环绕，槽位复用 |

复杂度及依据：push/pop O(1)、零分配、无 CAS（每个下标只有一个写者，单次 store 即可发布，依据：`src/FrameRingBuffer.h:43-44` 注释与两处 store）。额外空间：容量 ×(sizeof(T)+0) 固定。
边界与退化：满即丢、丢无统计（`src/Renderer.cpp:116` 不检查返回值——丢命令静默发生）；空转消费用 `yield` 忙等（`src/RenderThread.cpp:18`），CPU 空烧但不阻塞；容量固定不扩容，1024 是写死的上界。
证据：`src/FrameRingBuffer.h:12-45`（`FrameRingBuffer`）、`src/RenderThread.cpp:16-19`（消费循环）。

## 待确认

- 层 / shaderId 超 16 位的防护：需要真实调用方的取值范围数据（`src/RenderQueue.cpp:18-19`）。
- `ShaderCache` 容量缩到 0 或运行期改小的场景不存在于代码，行为按上面推演，需要作者意图确认。
- 1024 队列容量与 64 缓存容量在真实负载下的命中率：需要性能测量。

## 关联知识

- [位打包排序键](../../04-algorithms/rendering/packed-sort-key.md)
- [视锥剔除：平面提取与正顶点测试](../../04-algorithms/rendering/frustum-culling.md)
- [LRU 缓存的 list + 哈希表实现](../../03-data-structures/cache/lru-cache-list-hash.md)
