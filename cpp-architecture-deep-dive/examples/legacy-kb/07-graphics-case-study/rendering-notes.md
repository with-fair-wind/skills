# 渲染流程与排序笔记

- 一帧的流程是：剔除 → 排序 → 提交 → 发帧结束信号（`src/Renderer.cpp:91`（`Renderer::frame`））。
- 排序键是 64 位：layer 高 16 位、shader 中 16 位、depth 低 32 位，用稳定排序（`src/RenderQueue.cpp:7`（`RenderQueue::sort`））。
- 视锥剔除用 Gribb-Hartmann 从视图投影矩阵提平面，再用正顶点测试判 AABB（`src/Frustum.h:16`（`Frustum::setFromViewProjection`）；`src/Frustum.h:31`（`Frustum::intersects`））。
- 对象池带代际计数，删除后旧句柄失效（`src/ObjectPool.h:38`（`ObjectPool::release`））。
- 帧结束时向环形缓冲压入一条 endFrame 哨兵命令（`src/Renderer.cpp:118`（`Renderer::frame`））。
