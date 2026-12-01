# SPSC 环形缓冲
> 类型：通用原理 ｜ 分类：03-data-structures/fundamental

## 一句话概括

一条圆环传送带：生产者在头端放箱子，消费者从尾端取箱子；头尾各有一根只有一方动的指针，所以谁都不用锁——慢的一方追不上时，带子满了就告诉生产者「放不下了」。

## 解决什么问题

两个线程一生产一消费，要交接数据。互斥锁队列正确但阻塞：消费慢时生产者挂着等。SPSC 环形缓冲利用「每个下标只有一个写者」这一事实，用两个原子下标做到无锁、无阻塞、O(1) 交接。

## 基本做法

通用写法（示意，非项目代码）：

```cpp
bool tryPush(const T& v) {              // 生产者线程
    size_t h = head_.load(relaxed);
    size_t t = tail_.load(acquire);     // 读到对方最新进度
    if ((h + 1) % cap == t) return false;   // 留一格区分满/空
    slots_[h] = v;
    head_.store((h + 1) % cap, release);    // 发布新元素
    return true;
}
bool tryPop(T& out) { /* 对称：读 head(acquire)、写 tail(release) */ }
```

贴前：满与空的判定都靠「留一格」——下标相等是空、追上一格是满。贴后：写槽在发布下标之前完成，配合 acquire/release 保证消费者读到的槽一定写完整；双方永不阻塞，满了返回 false 由调用方定策略。

## 代价与适用边界

- 有效容量是容量减一；容量固定，超载只能丢、等或换大缓冲。
- 只有一个生产者、一个消费者时才无锁；多对一要在外面合并。
- 空/满都靠忙查（配合 yield 或事件通知），CPU 空转是常态开销。
- 下标若不分缓存行隔离，两根指针可能伪共享（互相把对方刷出缓存）。

不该用：多生产者或多消费者（换有锁队列或 MPSC 结构）、必须不丢不等的交接（换阻塞队列）。

## 变体

- 计数器版（另用一个原子计数）：容量用满一格不浪费，多一次原子操作。
- 缓存行对齐的下标（`alignas(64)`）：消除伪共享。
- 批量接口：一次推/取多条，摊薄原子操作成本。

## 本项目中的应用

- graphics（smoke_renderer）：`FrameRingBuffer<DrawCommand>`，容量 1024、满则 `tryPush` 失败且调用方不重试（丢帧换延迟上界）；空转消费用 `yield`。内存序的逐处分析见 [spsc-memory-ordering.md](../../05-modern-cpp/concurrency/spsc-memory-ordering.md)，结构与丢帧策略见 [data-structures.md](../../07-module-case-studies/graphics/data-structures.md) 与 [core-abstractions.md](../../07-module-case-studies/graphics/core-abstractions.md) 的对应节。
- 模块总览：[graphics/index.md](../../07-module-case-studies/graphics/index.md)。

## 延伸阅读

<!-- 暂无外部链接 -->
