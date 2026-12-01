#pragma once
#include <memory>

#include "smoke/RenderObject.h"

namespace smoke {

// 新增对象的描述。调用者只给"语义参数"，句柄和 GPU 资源由模块内部管理。
struct RenderObjectDesc {
    Layer layer = Layer::World;
    std::uint32_t shaderId = 0;       // ShaderCache 的键
    float center[3] = {0.f, 0.f, 0.f};
    float halfExtent[3] = {1.f, 1.f, 1.f};
};

// 对外门面（Facade）+ PIMPL：调用者只看见句柄和四个动作，
// 看不见后端、池、队列、信号和渲染线程，头文件不暴露任何实现细节。
class Renderer {
public:
    using Handle = RenderObject::Handle;

    Renderer();
    ~Renderer();
    Renderer(Renderer&&) noexcept;
    Renderer& operator=(Renderer&&) noexcept;

    Handle addObject(const RenderObjectDesc& desc);
    void removeObject(Handle handle);

    // 用给定的视图投影矩阵（列主序 4x4）画一帧：剔除 → 排序 → 提交 → 发帧结束信号。
    void frame(const float viewProjection[16]);

    // 停渲染线程并释放全部资源；析构函数会自动调用它。
    void shutdown();

private:
    struct Impl;
    std::unique_ptr<Impl> impl_;
};

}  // namespace smoke
