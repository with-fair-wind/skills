#include "smoke/Renderer.h"

#include <atomic>
#include <cmath>
#include <functional>
#include <thread>

#include "FrameRingBuffer.h"
#include "Frustum.h"
#include "ObjectPool.h"
#include "RenderQueue.h"
#include "ShaderCache.h"
#include "smoke/IRenderBackend.h"
#include "smoke/RenderSignal.h"

namespace smoke {

// 渲染线程主体（定义在 RenderThread.cpp）：CPU 侧只生产命令，消费全在渲染线程。
void renderThreadMain(FrameRingBuffer<DrawCommand>& ring, IRenderBackend& backend,
                      std::atomic<bool>& running);

namespace {

// 对象池里实际存的数据：描述 + 预计算的包围盒（剔除用）。
struct ObjectData {
    RenderObjectDesc desc{};
    Aabb bounds{};
};

// 物体中心投影到归一化深度（0 近 1 远）；w<=0 说明在相机后方，推到最远。
float clipDepthOf(const float* m, const float center[3]) {
    const float x = m[0] * center[0] + m[4] * center[1] + m[8] * center[2] + m[12];
    const float y = m[1] * center[0] + m[5] * center[1] + m[9] * center[2] + m[13];
    const float z = m[2] * center[0] + m[6] * center[1] + m[10] * center[2] + m[14];
    const float w = m[3] * center[0] + m[7] * center[1] + m[11] * center[2] + m[15];
    if (w <= 0.f) {
        return 1.f;
    }
    float depth = (z / w) * 0.5f + 0.5f;
    if (depth < 0.f) {
        depth = 0.f;
    }
    if (depth > 1.f) {
        depth = 1.f;
    }
    return depth;
}

}  // namespace

// 全部状态与线程都藏在这里；公共头文件只暴露句柄和四个动作。
struct Renderer::Impl {
    std::unique_ptr<IRenderBackend> backend = createOpenGLBackend();
    ObjectPool<ObjectData> pool;
    RenderQueue queue;
    RenderSignal frameEnd;
    ShaderCache shaderCache{64};
    Frustum frustum;
    FrameRingBuffer<DrawCommand> ring{1024};
    std::uint64_t frameId = 0;
    std::atomic<bool> running{true};
    std::thread thread{std::thread(renderThreadMain, std::ref(ring), std::ref(*backend),
                                   std::ref(running))};
};

Renderer::Renderer() : impl_(std::make_unique<Impl>()) {}
Renderer::~Renderer() {
    shutdown();
}
Renderer::Renderer(Renderer&&) noexcept = default;
Renderer& Renderer::operator=(Renderer&&) noexcept = default;

Renderer::Handle Renderer::addObject(const RenderObjectDesc& desc) {
    const Handle handle = impl_->pool.acquire();
    if (ObjectData* data = impl_->pool.get(handle)) {
        data->desc = desc;
        data->bounds = Aabb{desc.center[0] - desc.halfExtent[0],
                            desc.center[1] - desc.halfExtent[1],
                            desc.center[2] - desc.halfExtent[2],
                            desc.center[0] + desc.halfExtent[0],
                            desc.center[1] + desc.halfExtent[1],
                            desc.center[2] + desc.halfExtent[2]};
    }
    return handle;
}

void Renderer::removeObject(Handle handle) {
    impl_->pool.release(handle);
}

void Renderer::frame(const float viewProjection[16]) {
    Impl& s = *impl_;
    s.frustum.setFromViewProjection(viewProjection);
    s.queue.clear();

    // 剔除：视锥外的对象根本进队列（省掉排序、提交和 GPU 的全部工作量）。
    s.pool.forEachAlive([&](Handle handle, const ObjectData& data) {
        if (!s.frustum.intersects(data.bounds)) {
            return;
        }
        DrawItem item;
        item.handle = handle;
        item.clipDepth = clipDepthOf(viewProjection, data.desc.center);
        item.layer = static_cast<std::uint32_t>(data.desc.layer);
        item.shaderId = data.desc.shaderId;
        s.queue.submit(item);
    });

    // 排序：一次整数比较完成 层 -> shader -> 深度 三级排序，同 key 保持稳定顺序。
    s.queue.sort();

    // 提交：排序后的条目压进 SPSC 环形缓冲，渲染线程按序消费；
    // 顺手触碰 LRU，让常用 shader 留在缓存里。
    for (const DrawItem& item : s.queue.items()) {
        s.shaderCache.get(item.shaderId);
        s.ring.tryPush(DrawCommand{s.frameId, item.handle, false});
    }
    s.ring.tryPush(DrawCommand{s.frameId, Handle{}, true});   // 帧结束哨兵

    s.frameEnd.emit();   // 通知观察者：本帧已提交
    ++s.frameId;
}

void Renderer::shutdown() {
    if (!impl_) {
        return;
    }
    impl_->running.store(false, std::memory_order_relaxed);
    if (impl_->thread.joinable()) {
        impl_->thread.join();
    }
    impl_.reset();
}

}  // namespace smoke
