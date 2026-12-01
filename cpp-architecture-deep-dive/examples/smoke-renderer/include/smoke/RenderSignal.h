#pragma once
#include <functional>
#include <utility>
#include <vector>

namespace smoke {

// 极简观察者：帧结束时广播。只支持无参回调；
// 没有注销接口，回调对象的寿命由连接方自己保证（这是有意的取舍，不是为了简单而偷懒）。
class RenderSignal {
public:
    using Slot = std::function<void()>;

    void connect(Slot slot) { slots_.push_back(std::move(slot)); }

    void emit() {
        for (const Slot& slot : slots_) {
            slot();
        }
    }

private:
    std::vector<Slot> slots_;
};

}  // namespace smoke
