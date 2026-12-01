#include <atomic>
#include <thread>

#include "FrameRingBuffer.h"
#include "smoke/IRenderBackend.h"

namespace smoke {

// 渲染线程主体：唯一的消费者。
// 从 SPSC 环形缓冲取命令，在渲染线程上调用后端；
// 第一个绘制命令触发 beginFrame，收到 endFrame 哨兵就收尾并等待下一帧。
void renderThreadMain(FrameRingBuffer<DrawCommand>& ring, IRenderBackend& backend,
                      std::atomic<bool>& running) {
    bool frameOpen = false;
    DrawCommand command;
    while (running.load(std::memory_order_relaxed)) {
        if (!ring.tryPop(command)) {
            std::this_thread::yield();   // 没有命令时让出 CPU
            continue;
        }
        if (command.endFrame) {
            if (frameOpen) {
                backend.endFrame();
            }
            frameOpen = false;
            continue;
        }
        if (!frameOpen) {
            backend.beginFrame(command.frame);
            frameOpen = true;
        }
        backend.draw(command);
    }
    if (frameOpen) {
        backend.endFrame();
    }
}

}  // namespace smoke
