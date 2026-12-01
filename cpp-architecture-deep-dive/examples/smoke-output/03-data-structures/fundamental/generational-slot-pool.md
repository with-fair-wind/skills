# 代际槽位池：稳定地址加过期检测
> 类型：通用原理 ｜ 分类：03-data-structures/fundamental

## 一句话概括

数组当停车场，车位号加版本号当钥匙：车开走时版本号加一，旧钥匙再插就开不了新车主的车——悬空引用的检测从「碰运气」变成「一次比较」。

## 解决什么问题

「按下标存对象」给了稳定地址和 O(1) 寻址，但删除再插入后，同一下标指向了另一个对象：旧下标的持有者毫无察觉地读到错数据。裸指针给了对象身份，却扛不住容器扩容和复用。代际句柄同时要住两者。

## 基本做法

通用写法（示意，非项目代码）：

```cpp
struct Handle { uint32_t index; uint32_t gen; };
Handle acquire() {                  // 复用空槽或追加
    uint32_t i = freeList_.empty() ? newSlot() : popFree();
    return {i, gens_[i]};
}
T* lookup(Handle h) {
    return (h.index < slots_.size() && gens_[h.index] == h.gen)
         ? &slots_[h.index] : nullptr;   // 代际不符 = 已过期
}
void release(Handle h) { ++gens_[h.index]; freeList_.push_back(h.index); }
```

贴前：句柄是「下标 + 出生时的版本号」。贴后：删除只把版本号加一并回收下标，旧句柄在 `lookup` 处必然对不上号，调用方拿到 nullptr 而不是别人的数据。

## 代价与适用边界

- 句柄比裸下标大 4 字节；每次访问多一次比较（通常可忽略）。
- 死槽占着内存直到被复用；遍历存活元素要扫全部槽位或另维护活跃表。
- 32 位代际理论回绕（约 43 亿次复用），绝大多数场景不可达，但要知道这笔账。
- 对 `T` 有隐式要求：释放通常用赋值复位，`T` 须可默认构造、可赋值。

不该用：对象生命周期与容器一致（直接存值即可）、或需要把成员指针交给不可控外部代码（对方可能长期持有 `T*`，句柄救不了）。

## 变体

- 槽内联代际（`{data, gen}` 同槽存放）与并行代际数组：前者缓存友好，后者省 `T` 的填充。
- 空闲位图代替空闲链：遍历快，回收稍慢。
- 外部句柄表（Handle-Body）：句柄指向共享的表中转，适合跨模块传递。

## 本项目中的应用

- graphics（smoke_renderer）：`ObjectPool<T>` 的槽位 + LIFO 空闲链 + 代际计数，`Handle{index, generation}` 是对外唯一引用形态；删除后再插入、扩容失效、借用期限三个坑的处理见 [data-structures.md](../../07-module-case-studies/graphics/data-structures.md) 的 ObjectPool 与 Handle 节、[core-abstractions.md](../../07-module-case-studies/graphics/core-abstractions.md) 的对应节。
- 模块总览：[graphics/index.md](../../07-module-case-studies/graphics/index.md)。

## 延伸阅读

<!-- 暂无外部链接 -->
