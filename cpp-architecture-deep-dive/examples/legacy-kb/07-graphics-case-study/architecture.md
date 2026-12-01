# 渲染模块架构

- 模块入口是 `Renderer`，用 PIMPL 把实现藏进 `Renderer::Impl`；实现体聚合了后端、对象池、渲染队列、LRU 缓存、环形缓冲与渲染线程（`src/Renderer.cpp:52`（`Renderer::Impl`））。
- 后端通过纯虚接口 `IRenderBackend` 抽象，工厂函数返回唯一实现（`include/smoke/IRenderBackend.h:17`（`IRenderBackend`）；`src/Renderer.cpp:53`（`Renderer::Impl::backend`））。
- 渲染线程是命令的唯一消费者，入口是 `renderThreadMain`（`src/RenderThread.cpp:12`（`renderThreadMain`））。
- 渲染线程的调度优先级高于调用方线程。
