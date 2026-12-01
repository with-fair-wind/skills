# 渲染引擎：值得调查的设计

## 这个领域的模块通常在干什么

把场景里的可绘制数据变成屏幕上的像素：整理几何与状态、决定画什么和按什么顺序画、驱动图形 API 提交。它通常还管理 GPU 资源的寿命，并处理窗口、多视口与线程交接。本文只提供调查线索，不预判项目用了哪种做法。

## 概念清单

| 术语 | 一句话解释 | 常见误解 |
|---|---|---|
| frame | 一帧：从收到「该画了」到屏幕完成一次呈现的完整回合 | 帧不是线程，也不是定时器 |
| draw call | 一次「用这套状态画这批图元」的提交 | 次数少不一定快，次数多一定贵 |
| render context | 图形 API 的会话状态，几乎所有调用都依赖它 | 多线程共享 context 不是免费的 |
| swap chain | 前后台缓冲的轮换，呈现的单位 | 交换缓冲 ≠ GPU 画完 |
| VAO/VBO/IBO | 顶点格式说明书 / 顶点数据 / 索引数据的 GPU 侧容器 | VAO 不存顶点数据，只存「怎么解释」 |
| FBO | 离屏渲染目标，画到纹理而不是屏幕 | 完整性要检查，绑定有成本 |
| shader program | GPU 上执行的小程序，决定顶点/像素的最终颜色 | 编译链接昂贵，必须缓存 |
| uniform | 每次绘制传给 shader 的常量 | 更新有开销，能合就合 |
| GPU 状态机 | 深度、混合、剔除等开关构成的大状态机 | 状态切换是隐形成本 |
| 管线阶段 | 顶点 → 图元装配 → 光栅化 → 片元 → 输出 | 可编程的只是部分阶段 |
| 双缓冲/三缓冲 | 两/三份后台缓冲轮换，避免撕裂 | 缓冲越多延迟越大 |
| 垂直同步 | 等显示器刷新再呈现 | 关它可能撕裂，开它可能排队掉帧 |
| CPU 与 GPU 的同步 | 提交是异步的，读回或 fence 才同步 | 提交快不代表完成快 |
| 资源上传 | 把顶点/纹理从内存搬到显存 | 上传路径决定局部编辑要不要重传全部 |
| 剔除 | 不画看不见的东西（视锥、遮挡） | 剔除本身也有成本 |
| 批处理 | 把状态相同的小批次合成大批次 | 合批受纹理、状态、回调约束 |
| LOD | 按距离或重要性换简化模型 | 切换抖动要处理 |
| 场景图 | 用树组织对象并传播变换与可见性 | 场景图不是必需品，扁平列表也常见 |
| 上下文丢失 | 驱动或设备重置后 GPU 资源全部失效 | 能全量重建才算健壮 |

## 必查项

前 5 项是 OpenGL 类后端的跟读阶段；后端不是 OpenGL 时换成对应 API 再查。

| 查什么 | 怎么查 | 为什么重要 |
|---|---|---|
| 准备上下文：窗口或离屏表面在哪创建、哪里把上下文设为当前 | `makeCurrent`、`wglCreateContext`、`eglCreateContext`、`GLX`、`createContext` | 初始化、绘制、销毁各在哪个线程、哪个上下文执行，决定线程模型的正确性 |
| 准备几何数据：谁生成顶点与索引、怎么上传 | `glGenBuffers`、`glBufferData`、`glBufferSubData`、`glMapBuffer`、`VAO`、`VBO`、`GL_ARRAY_BUFFER` | 局部编辑会不会重建整个缓冲，是渲染模块最常见的性能坑 |
| 设置绘制状态：顶点属性、程序、纹理、深度与混合状态的写入点 | `glEnable`、`glDisable`、`glUseProgram`、`glBindTexture`、`glBindVertexArray` | 状态切换是隐形成本；外部代码也能调 GL 的交接处最容易出错 |
| 提交与呈现：真实 draw 与交换缓冲的位置 | `glDrawElements`、`glDrawArrays`、`glDrawArraysInstanced`、`SwapBuffers`、`present` | 区分「命令已提交」与「GPU 已完成」；FBO 之后的采样合成也要追 |
| 释放与重建：资源创建与删除是否成对、有没有延迟清理 | `glDeleteBuffers`、`glDeleteTextures`、`glDeleteProgram`、`deferred`、`pending delete`、`aboutToBeDestroyed` | 包装已析构、删除已排队、设备已完成是三件事，必须分别取证 |
| 渲染后端与 API 抽象方式 | `glDraw`、`glGen`、`glCreate`、`D3D`、`VK`、`IRenderBackend`、`RenderDevice` | 有没有后端抽象，决定 Bridge/Strategy 判定与多后端差异 |
| 一帧的流程 | `frame`、`render`、`paint`、`beginScene`、`endScene` | 一帧的时序是渲染模块的主干 |
| CPU 对象与 GPU 资源的映射及生命周期 | `buffer`、`texture`、`upload`、`createResource`、`releaseResource`、`handle` | 谁拥有 GPU 资源名、何时真正释放，决定泄漏与悬空 |
| shader 管理 | `shader`、`program`、`glUniform`、`uniform`、`compile` | 编译昂贵，缓存与淘汰策略值得学 |
| 状态管理 | `state`、`enable`、`disable`、`bind`、`dirty` | 每帧重设对状态缓存，成本差一个量级 |
| 剔除与排序 | `cull`、`frustum`、`AABB`、`octree`、`sort`、`sortKey` | 剔除与排序共同决定 draw 顺序与合批机会 |
| 批处理 | `batch`、`merge`、`instanc` | 合并条件能用具体渲染结果解释 |
| 线程模型 | `thread`、`QThread`、`std::thread`、`mutex`、`atomic` | 独立渲染线程决定命令如何跨线程交接 |
| 多视口与多窗口 | `viewport`、`widget`、`surface`、`window` | 每视口一套状态还是共享，影响状态管理设计 |
| 上下文丢失 | `contextLost`、`aboutToBeDestroyed`、`recreate`、`restore` | 能否全量重建是健壮性底线 |
| 拾取是否在本模块 | `pick`、`hitTest`、`select`、`readPixels` | 拾取常在交互引擎，跨界点要注明 |
| 性能监测与统计 | `timer`、`profile`、`stat`、`fps`、`drawCalls` | 模块自己的测量入口决定文档里数字的来路 |

## 常见设计方案对比

| 方案 | 代表做法 | 代价 |
|---|---|---|
| 立即模式对保留模式 | 直接 API 调用对维护一份场景或命令表示 | 简单直接对可重排、可剔除、可换后端 |
| 直接绘制对渲染队列 | 每对象提交对收集成命令列表排序后统一提交 | 少一层间接对可排序、可合批 |
| 每帧设置状态对状态缓存 | 每次全设对只设差异 | 无需失效管理对要防外部改动导致缓存失真 |
| 裸指针对句柄管理资源 | 直接持 GPU 名对句柄加代际或池 | 简单对能识别悬空、支持延迟释放 |
| 单线程对独立渲染线程 | 全在 UI 线程对命令队列加渲染线程 | 无同步成本对要处理帧节奏与同步点 |
| 场景图对扁平列表 | 树加变换传播对线性列表 | 层次表达力对遍历与更新成本 |

## 与其它模块的交界

- 几何引擎：顶点、网格数据的来源与格式契约。
- 交互引擎：拾取、框选的取数路径；刷新请求的入口。
- UI 框架：窗口、surface、上下文的创建与线程归属。
- 存储引擎：材质、贴图、模型等资源的持久化与加载。

## 知识层落点

领域原理写入 `06-technical-domains/graphics/`，文件名 kebab-case（如 `rendering-pipeline.md`、`gpu-resource-lifecycle.md`）。
