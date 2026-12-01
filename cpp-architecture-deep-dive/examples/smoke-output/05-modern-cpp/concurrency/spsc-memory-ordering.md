# SPSC 环形缓冲的内存序
> 类型：通用原理 ｜ 分类：05-modern-cpp/concurrency

## 一句话概括

把写数据想成「把信放进信箱再举旗」，读数据想成「看见旗再开信箱」：举旗（release）保证信已放好，看旗（acquire）保证开箱时信一定在里面。两侧各有一根只属于一方的旗杆，就永远不用锁。

## 解决什么问题

多核 CPU 各有缓存，普通读写不保证「另一线程看得见、且看得见之前的全部写入」。SPSC 队列的消费者要读到「写完整的槽位」，靠的不是锁，而是生产者 `release` 发布下标、消费者 `acquire` 读取下标这一对操作构成的同步关系。

## 基本做法

通用规则（示意，非项目代码）：

```cpp
// 生产者：先写数据，后 release 发布下标
slots_[h] = v;
head_.store(next, std::memory_order_release);
// 消费者：先 acquire 读下标，后读数据
size_t h = head_.load(std::memory_order_acquire);
auto v = slots_[h];   // 保证读到的是写完整的 v
```

贴前：release 之前的写入不允许被重排到它之后；acquire 之后的读取不允许被提前到它之前。贴后：两者在同一个原子变量上配对，构成 happens-before：消费者读到的槽位内容必然完整。

## 代价与适用边界

- `memory_order_relaxed` 只保证该变量自身的原子性，不建立任何顺序——适合「只求最终可见」的旗标，不适合「看见旗就该看见信」的场景；用错不报错，只在特定 CPU/编译器下偶发出鬼。
- acquire/release 在弱内存序平台（ARM）上有真实成本，x86 上接近免费——性能结论不能跨平台照抄。
- 推导成本：每处原子都要能说清「它和谁配对、保护哪些数据」，比锁难审。

不该用：不确定配对关系时宁可用锁（先对后快）；同一变量多写者时这套「单写者 + release」的论证直接失效。

## 本项目中的应用

- graphics（smoke_renderer）：`FrameRingBuffer` 的 push/pop 各用一对 acquire/release（写槽后 release 发布 head、pop 前 acquire 读 head，对称于 tail），退出旗标 `running` 用 relaxed。逐处证据见 [execution-flow.md](../../07-module-case-studies/graphics/execution-flow.md) 的「一帧的旅程」、[cpp-design.md](../../07-module-case-studies/graphics/cpp-design.md) 的「一个线程、两个原子、三级内存序」、[data-structures.md](../../07-module-case-studies/graphics/data-structures.md) 的 FrameRingBuffer 节。
- 模块总览：[graphics/index.md](../../07-module-case-studies/graphics/index.md)。

## 延伸阅读

<!-- 暂无外部链接 -->
