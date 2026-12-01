#pragma once
#include <cstddef>
#include <cstdint>
#include <list>
#include <unordered_map>
#include <utility>

namespace smoke {

// LRU 缓存：list 维护"最近用过"的顺序，unordered_map 存 list 迭代器提供 O(1) 查找。
// 命中把节点 O(1) 挪到队头；超容量从队尾淘汰最久未使用项。
// 价值：shader 编译昂贵，这份缓存决定哪些 program 保留在 GPU 侧。
class ShaderCache {
public:
    using Key = std::uint64_t;
    using Order = std::list<std::pair<Key, std::uint64_t>>;

    explicit ShaderCache(std::size_t capacity) : capacity_(capacity) {}

    // 命中返回 true 并把该项提为最新；未命中返回 false（调用方加载后 put）。
    bool get(Key key) {
        const auto it = items_.find(key);
        if (it == items_.end()) {
            return false;
        }
        order_.splice(order_.begin(), order_, it->second);
        return true;
    }

    void put(Key key, std::uint64_t programId) {
        const auto it = items_.find(key);
        if (it != items_.end()) {
            it->second->second = programId;
            order_.splice(order_.begin(), order_, it->second);
            return;
        }
        if (order_.size() >= capacity_) {
            items_.erase(order_.back().first);   // 淘汰最久未使用
            order_.pop_back();
        }
        order_.emplace_front(key, programId);
        items_[key] = order_.begin();
    }

    std::size_t size() const { return order_.size(); }

private:
    std::size_t capacity_;
    Order order_;
    std::unordered_map<Key, Order::iterator> items_;
};

}  // namespace smoke
