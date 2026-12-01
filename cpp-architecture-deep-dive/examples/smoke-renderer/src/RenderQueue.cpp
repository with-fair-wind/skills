#include "RenderQueue.h"

#include <algorithm>

namespace smoke {

void RenderQueue::sort() {
    for (DrawItem& item : items_) {
        float depth = item.clipDepth;
        if (depth < 0.f) {
            depth = 0.f;
        }
        if (depth > 1.f) {
            depth = 1.f;
        }
        const std::uint64_t depthBits =
            static_cast<std::uint64_t>(static_cast<std::uint32_t>(depth * 4294967295.f));
        item.sortKey = (static_cast<std::uint64_t>(item.layer) << 48)
                     | (static_cast<std::uint64_t>(item.shaderId) << 32)
                     | depthBits;
    }
    std::stable_sort(items_.begin(), items_.end(),
                     [](const DrawItem& a, const DrawItem& b) { return a.sortKey < b.sortKey; });
}

}  // namespace smoke
