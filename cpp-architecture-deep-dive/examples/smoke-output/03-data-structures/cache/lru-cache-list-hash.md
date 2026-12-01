# LRU 缓存的 list + 哈希表实现
> 类型：通用原理 ｜ 分类：03-data-structures/cache

## 一句话概括

一条排队队伍加一本点名册：刚用过的人站到队头，队伍太长时队尾（最久没用过的）出列；点名册记着每个人现在站在队伍哪个位置，一喊名字就能直接找到人。

## 解决什么问题

贵资源（GPU 编译好的 program、磁盘页、连接）装不下所有候补，必须决定「留谁」。LRU 用「最近用过的大概率还会用」这一局部性做淘汰策略；难点在于命中、插入、淘汰都要 O(1)——单靠数组或链表都做不到。

## 基本做法

通用写法（示意，非项目代码）：

```cpp
class Lru {
    std::list<std::pair<Key, Val>> order_;                  // 队头=最新
    std::unordered_map<Key, decltype(order_)::iterator> ix_; // 键→队伍位置
    bool get(Key k) { auto it = ix_.find(k);
        if (it == ix_.end()) return false;
        order_.splice(order_.begin(), order_, it->second);  // O(1) 提到队头
        return true; }
    void put(Key k, Val v) { /* 满则 erase(ix_.at(order_.back().first)) 淘汰队尾 */ }
};
```

贴前：链表管顺序，哈希表管查找。贴后：命中的「提到队头」是 `splice`——只改几个指针，链表迭代器不失效，所以哈希表里存的迭代器始终有效，这是整个设计成立的前提。

## 代价与适用边界

- 每项两份开销（链表节点 + 哈希项）；写操作比读操作贵得多（每次 get 也要搬节点）。
- 双容器不变量靠纪律：任何增删都要同步更新两处，漏一处就是悬空迭代器。
- 纯扫描型访问模式（谁都会被碰到）下 LRU 退化为随机淘汰；需要频率信息时换 LFU。

不该用：容量大到装得下一切（缓存无意义）、淘汰顺序不敏感的场景。

## 变体

- LRU-K / LFU：按次数或最近 K 次历史淘汰，抗偶发扫描污染。
- 分段 LRU：按冷热分段，减少整体搬动。
- 时钟/近似 LRU：用一位引用位近似，省链表。

## 本项目中的应用

- graphics（smoke_renderer）：`ShaderCache` 容量 64，list + `unordered_map` 双容器，提交循环顺手 `get` 触碰（本帧用过的 shader 保持最新）；淘汰是单次 `if` 不是循环的边界见案例文档的待确认。见 [algorithms.md](../../07-module-case-studies/graphics/algorithms.md) 的 LRU 节、[data-structures.md](../../07-module-case-studies/graphics/data-structures.md) 的双容器节、[core-abstractions.md](../../07-module-case-studies/graphics/core-abstractions.md) 的 `ShaderCache` 节。
- 模块总览：[graphics/index.md](../../07-module-case-studies/graphics/index.md)。

## 延伸阅读

<!-- 暂无外部链接 -->
