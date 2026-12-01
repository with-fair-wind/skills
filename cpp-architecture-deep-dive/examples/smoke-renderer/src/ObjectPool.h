#pragma once
#include <cstdint>
#include <vector>

#include "smoke/RenderObject.h"

namespace smoke {

// 模板对象池：连续存储 + 空闲链 + 代际计数。
// 槽位永不搬移，所以其它线程可以放心按 index 寻址；
// release 把 generation 加一，旧句柄再用时 get 返回空指针，等于免费得到"对象已删除"检测。
template <typename T>
class ObjectPool {
public:
    using Handle = RenderObject::Handle;

    Handle acquire() {
        if (!freeList_.empty()) {
            const std::uint32_t index = freeList_.back();
            freeList_.pop_back();
            slots_[index].alive = true;
            return Handle{index, slots_[index].generation};
        }
        slots_.push_back(Slot{T{}, 1u, true});   // 全新槽位从代际 1 开始，0 表示从未使用
        return Handle{static_cast<std::uint32_t>(slots_.size() - 1), 1u};
    }

    T* get(Handle h) {
        Slot* slot = lookup(h);
        return slot ? &slot->data : nullptr;
    }

    const T* get(Handle h) const {
        const Slot* slot = lookup(h);
        return slot ? &slot->data : nullptr;
    }

    void release(Handle h) {
        Slot* slot = lookup(h);
        if (!slot) {
            return;
        }
        slot->data = T{};
        slot->alive = false;
        ++slot->generation;
        freeList_.push_back(h.index);
    }

    template <typename Fn>
    void forEachAlive(Fn&& fn) {
        for (std::uint32_t i = 0; i < slots_.size(); ++i) {
            if (slots_[i].alive) {
                fn(Handle{i, slots_[i].generation}, slots_[i].data);
            }
        }
    }

    std::size_t aliveCount() const {
        std::size_t n = 0;
        for (const Slot& slot : slots_) {
            n += slot.alive ? 1 : 0;
        }
        return n;
    }

private:
    struct Slot {
        T data{};
        std::uint32_t generation = 0;
        bool alive = false;
    };

    Slot* lookup(Handle h) {
        if (h.index >= slots_.size()) {
            return nullptr;
        }
        Slot& slot = slots_[h.index];
        if (!slot.alive || slot.generation != h.generation) {
            return nullptr;   // 代际不符 = 句柄已过期
        }
        return &slot;
    }

    const Slot* lookup(Handle h) const {
        if (h.index >= slots_.size()) {
            return nullptr;
        }
        const Slot& slot = slots_[h.index];
        if (!slot.alive || slot.generation != h.generation) {
            return nullptr;
        }
        return &slot;
    }

    std::vector<Slot> slots_;
    std::vector<std::uint32_t> freeList_;
};

}  // namespace smoke
