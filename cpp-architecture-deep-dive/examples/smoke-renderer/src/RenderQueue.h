#pragma once
#include <cstdint>
#include <vector>

#include "smoke/RenderObject.h"

namespace smoke {

// 一个待画对象在队列里的条目。
// sortKey 把 layer、shaderId、clipDepth 压进一个 64 位整数：
// 高 16 位是层，中间 16 位是 shader，低 32 位是深度——一次整数比较就是三级排序。
struct DrawItem {
    RenderObject::Handle handle{};
    std::uint64_t sortKey = 0;
    float clipDepth = 0.f;          // 归一化到 0~1 的投影深度
    std::uint32_t layer = 0;
    std::uint32_t shaderId = 0;
};

class RenderQueue {
public:
    void submit(DrawItem item) { items_.push_back(item); }

    // 计算 sortKey 并做稳定排序（近到远）：同 key 的条目保持提交顺序，避免同类对象抖动。
    void sort();

    std::vector<DrawItem>& items() { return items_; }
    const std::vector<DrawItem>& items() const { return items_; }
    std::size_t size() const { return items_.size(); }
    void clear() { items_.clear(); }

private:
    std::vector<DrawItem> items_;
};

}  // namespace smoke
