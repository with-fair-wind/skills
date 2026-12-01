#pragma once
#include <atomic>
#include <cstddef>
#include <vector>

namespace smoke {

// 单生产者单消费者环形缓冲：CPU 侧生产绘制命令，渲染线程消费。
// head 只有生产者写，tail 只有消费者写，各自用 release 发布、acquire 读取；
// 容量固定，满了 tryPush 直接失败——渲染线程来不及时宁可丢帧也不无限堆积。
template <typename T>
class FrameRingBuffer {
public:
    explicit FrameRingBuffer(std::size_t capacity) : slots_(capacity) {}

    bool tryPush(const T& value) {
        const std::size_t head = head_.load(std::memory_order_relaxed);
        const std::size_t tail = tail_.load(std::memory_order_acquire);
        const std::size_t next = (head + 1) % slots_.size();
        if (next == tail) {
            return false;   // 满
        }
        slots_[head] = value;
        head_.store(next, std::memory_order_release);
        return true;
    }

    bool tryPop(T& out) {
        const std::size_t tail = tail_.load(std::memory_order_relaxed);
        const std::size_t head = head_.load(std::memory_order_acquire);
        if (tail == head) {
            return false;   // 空
        }
        out = slots_[tail];
        tail_.store((tail + 1) % slots_.size(), std::memory_order_release);
        return true;
    }

    std::size_t capacity() const { return slots_.size(); }

private:
    std::vector<T> slots_;
    std::atomic<std::size_t> head_{0};   // 生产者写
    std::atomic<std::size_t> tail_{0};   // 消费者写
};

}  // namespace smoke
