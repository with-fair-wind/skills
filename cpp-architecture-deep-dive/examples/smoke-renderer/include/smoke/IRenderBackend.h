#pragma once
#include <memory>

#include "smoke/RenderObject.h"

namespace smoke {

// 提交给渲染线程的一条命令。endFrame 为 true 时表示本帧提交结束（哨兵命令）。
struct DrawCommand {
    std::uint64_t frame = 0;
    RenderObject::Handle object{};
    bool endFrame = false;
};

// 渲染后端抽象：GPU 相关工作只通过这个接口进出渲染模块。
// 换一个图形 API 就是换一个 IRenderBackend 实现，CPU 侧代码不变。
class IRenderBackend {
public:
    virtual ~IRenderBackend() = default;
    virtual void beginFrame(std::uint64_t frame) = 0;
    virtual void draw(const DrawCommand& command) = 0;
    virtual void endFrame() = 0;
};

// 目前唯一的后端实现在 OpenGLBackend.cpp，注释写明每处代替的是哪些 GL 调用。
std::unique_ptr<IRenderBackend> createOpenGLBackend();

}  // namespace smoke
