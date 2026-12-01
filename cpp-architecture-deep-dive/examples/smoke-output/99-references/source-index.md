# 源码索引

## 模块索引

### graphics

- 关键目录：`include/smoke/`（对外 4 个 public 头）、`src/`（实现，9 个文件）
- 入口符号：`smoke::Renderer`（对外门面）、`smoke::renderThreadMain`（渲染线程主体）
- 关键文件：
  - `include/smoke/Renderer.h`：对外门面，句柄加四个动作（addObject / removeObject / frame / shutdown）
  - `include/smoke/RenderObject.h`：句柄（index + generation）与 Layer 枚举的定义处
  - `include/smoke/IRenderBackend.h`：后端接口、跨线程命令 DrawCommand、后端工厂函数
  - `include/smoke/RenderSignal.h`：帧结束观察者
  - `src/Renderer.cpp`：Impl 汇总全部状态；`frame()` = 剔除 → 排序 → 提交 → 广播
  - `src/ObjectPool.h`：代际槽位池，对象连续存储
  - `src/Frustum.h`：视锥平面提取与 AABB 相交测试
  - `src/RenderQueue.h`、`src/RenderQueue.cpp`：排序键打包与稳定排序
  - `src/ShaderCache.h`：shader program 的 LRU 缓存
  - `src/FrameRingBuffer.h`：SPSC 环形缓冲，CPU 与渲染线程的唯一通道
  - `src/RenderThread.cpp`：渲染线程主循环
  - `src/OpenGLBackend.cpp`：空桩后端，注释标明真实 GL 调用的位置

## 第三方与生成代码

- 无。构建脚本 `CMakeLists.txt` 只依赖 C++17 标准库与 Threads（`CMakeLists.txt:17-18`（`find_package(Threads)`）），仓库内没有生成代码。
