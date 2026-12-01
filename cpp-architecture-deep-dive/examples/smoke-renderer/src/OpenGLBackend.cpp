#include "smoke/IRenderBackend.h"

#include <cstdint>
#include <memory>
#include <utility>

namespace smoke {
namespace {

// 空桩后端：只说明真实 OpenGL 后端该在哪里做哪类 GL 调用，不做任何 GL 操作。
// 这样样例工程不依赖图形环境也能编译，而证据位置与真实后端一一对应。
class OpenGLBackend final : public IRenderBackend {
public:
    void beginFrame(std::uint64_t frame) override {
        // 真实实现：glViewport(...) + glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        //           + glEnable(GL_DEPTH_TEST)；frame 只用于与 CPU 侧日志对齐。
        (void)frame;
    }

    void draw(const DrawCommand& command) override {
        // 真实实现：glBindVertexArray(vao)、glUseProgram(program)、
        //           glUniformMatrix4fv(...)、glDrawElements(GL_TRIANGLES, count, type, offset)。
        // program 是否重新编译由 CPU 侧的 ShaderCache（LRU）决定。
        (void)command;
    }

    void endFrame() override {
        // 真实实现：SwapBuffers / eglSwapBuffers 交换前后缓冲，或解绑 FBO。
    }
};

}  // namespace

std::unique_ptr<IRenderBackend> createOpenGLBackend() {
    return std::make_unique<OpenGLBackend>();
}

}  // namespace smoke
