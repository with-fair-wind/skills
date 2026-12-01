---
module: graphics
analysis_status: 完成
analysis_date: 2026-11-30
source_revision: "none"
analysis_scope: "渲染模块 smoke_renderer：架构、设计模式、算法、数据结构、现代 C++ 五个视角全覆盖"
verification_status: verified
---
# graphics·设计模式
> 类型：项目实现 ｜ 模块：graphics

## 总览

| 模式 | 用在哪 | 解决什么 | 教科书版还是变体 | 证据 |
|---|---|---|---|---|
| Facade | `Renderer` 四个动作 | 调用方不看见内部阶段 | 标准形状，且是唯一生命周期入口 | `include/smoke/Renderer.h:27-34`（`Renderer`） |
| PIMPL | `Renderer` / `Impl` | 头文件编译隔离 | 变体：配默认移动、显式收线程 | `src/Renderer.cpp:52-64`（`Renderer::Impl`） |
| Bridge / Strategy 家族 | `IRenderBackend` + `createOpenGLBackend` | 后端可替换 | 变体：抽象侧无子类的退化形，工厂函数绑定唯一实现 | `include/smoke/IRenderBackend.h:17-26`（`IRenderBackend`） |
| Command（数据变体） | `DrawCommand` + 环形缓冲 | 决策与执行跨线程解耦 | 变体：只剩数据的命令，无 undo、队列可丢 | `include/smoke/IRenderBackend.h:9-13`（`DrawCommand`） |
| Observer | `RenderSignal` | 帧结束广播 | 变体：无注销、回调寿命外包给连接方 | `include/smoke/RenderSignal.h:10-24`（`RenderSignal`） |
| 句柄 + 注册表 | `ObjectPool` + `Handle` | 悬空引用可检测 | 变体：代际校验的 id 注册表 | `src/ObjectPool.h:73-82`（`ObjectPool::lookup`） |
| 不用模式（够用） | `Frustum`、`RenderQueue`、`ShaderCache` | — | 直接组合 | 各自文件，见末节 |

## Facade——四个动作背后的整台机器

场景：内部有池、视锥、队列、缓存、缓冲、线程六个组件，调用方只需要「加对象、删对象、画一帧、关掉」。
不这么做会怎样：调用方自己编排六个组件，模块内部分层泄漏成调用方的公共复杂度，换内部结构就是破坏性 API 变更。
本项目怎么做（对外类只声明动作，不声明组件）：

```cpp
// include/smoke/Renderer.h:27-34
Handle addObject(const RenderObjectDesc& desc);
void removeObject(Handle handle);
void frame(const float viewProjection[16]);
void shutdown();
```

贴前：对外类一共有这四个成员函数。贴后：`frame` 内部按固定顺序走完「提视锥 → 清队列 → 剔除 → 排序 → 提交 → 广播」整条链（`src/Renderer.cpp:91-122`（`Renderer::frame`）），六个组件的编排顺序从此是模块私事。
代价落在谁身上：调用方——内部阶段无法单独替换或跳过（比如想跳过剔除省 CPU 做不到）；作者——`frame` 成为唯一正确入口，绕过它就没法画。
与教科书版本的差异：教科书 Facade 只收拢接口；这里的 `Renderer` 同时独占全部生命周期（构造即启动线程、析构必关停）。
证据：`include/smoke/Renderer.h:18-39`（`Renderer`）、`src/Renderer.cpp:66-71`（构造与移动）。

## PIMPL——把实现整颗藏进 .cpp

场景：`Renderer.h` 是唯一被调用方 include 的门面头，实现改动不应触发调用方重编译。
不这么做会怎样：头文件一旦直接放成员（哪怕只是 `ObjectPool` 一个字段），池的实现改动就顺着 include 链传染给每个调用方编译单元。
本项目怎么做：

```cpp
// include/smoke/Renderer.h:36-38  头文件里只有一个指针
private:
    struct Impl;
    std::unique_ptr<Impl> impl_;
```

贴前：对外类的全部私有状态是一行前置声明加一个智能指针。贴后：`Impl` 的十项成员整体定义在 .cpp 里（`src/Renderer.cpp:52-64`（`Renderer::Impl`）），调用方编译时根本见不到它们。
代价落在谁身上：调用方每次调用多一次 `impl_->` 间接；作者必须保证析构先收线程（`src/Renderer.cpp:67-69`（`~Renderer`）），否则线程还引用着已销毁的 `Impl` 成员。
与教科书版本的差异：教科书只讲隔离；这里补了默认移动构造/赋值（`src/Renderer.cpp:70-71`），门面可搬不可拷——移动后旧对象只剩空 `unique_ptr`，其 `shutdown` 因空判断变成无害 no-op（`src/Renderer.cpp:125-127`）。
证据：`include/smoke/Renderer.h:36-38`（`Renderer`）、`src/Renderer.cpp:52-71`。

## Bridge / Strategy——后端抽象实际是哪一个

场景：GPU 调用将来要换图形 API（GL/D3D/Vulkan），CPU 决策代码不该知道用的是哪个。
判定：`IRenderBackend` 是纯虚接口，与 `Renderer` 无公共基类（排除教科书 Bridge 的双层继承）；调用方不能在运行时挑选算法（排除标准 Strategy 的多策略选择）——它同时像两者的「单实现退化形」。参与者：抽象 = `IRenderBackend`；实现 = `OpenGLBackend`；绑定位置 = 工厂函数 `createOpenGLBackend()`；保存者 = `Impl::backend`（`src/Renderer.cpp:53`）；调用者 = `renderThreadMain`。
不这么做会怎样：GL 调用散进 `frame()` 和渲染线程，CPU 决策与具体 API 绑死，换 API 就是全模块重写。
本项目怎么做：

```cpp
// include/smoke/IRenderBackend.h:20-22
virtual void beginFrame(std::uint64_t frame) = 0;
virtual void draw(const DrawCommand& command) = 0;
virtual void endFrame() = 0;
```

贴前：后端的全部职责压缩成三个按帧时序排列的虚函数。贴后：实现方只需换一个返回 `unique_ptr<IRenderBackend>` 的工厂（`src/OpenGLBackend.cpp:34-36`（`createOpenGLBackend`）），CPU 侧一行不改——这是接口注释明说的意图（`include/smoke/IRenderBackend.h:15-16`），标注 `[推断]`（意图来自注释，行为可从调用点证实）。
代价落在谁身上：每个命令一次虚调用（渲染线程内的间接）；接口一旦发布难以增删方法（所有实现同步改）。
与教科书版本的差异：Bridge 要求抽象与实现两个可独立扩展的继承树；这里抽象侧没有子类，等价于「接口 + 工厂」的最小实现。本机未装 `design-modern-cpp-architecture`，按 lens 必查清单判定。
证据：`include/smoke/IRenderBackend.h:17-26`（`IRenderBackend`）、`src/OpenGLBackend.cpp:12-36`（`OpenGLBackend` / `createOpenGLBackend`）。

## Command——进队列延迟执行的值命令（数据变体）

场景：决策在调用方线程，执行在渲染线程，「画什么」必须能排队、能跨线程。
不这么做会怎样：跨线程直接调后端方法，每处调用都要加锁，渲染节奏被调用方拖动。
本项目怎么做：命令是纯数据，生产端打包，消费端解释：

```cpp
// include/smoke/IRenderBackend.h:9-13
struct DrawCommand {
    std::uint64_t frame = 0;
    RenderObject::Handle object{};
    bool endFrame = false;   // 帧尾哨兵
};
```

贴前：一条命令只有三个字段。贴后：`Renderer::frame` 把它压进环形缓冲（`src/Renderer.cpp:116-118`），`renderThreadMain` 按序取用（`src/RenderThread.cpp:21-32`）——「做什么」随数据走，「怎么做」固定在消费者。
代价落在谁身上：命令语义要靠哨兵字段表达（`endFrame=true` 不是画东西），可读性略降；队列满时整条命令被丢弃，等于丢一次绘制（`src/Renderer.cpp:116`）。
与教科书版本的差异：GoF Command 携带 receiver 与 `execute()`，常配 undo；这里只剩数据、无 undo、允许丢。
证据：`include/smoke/IRenderBackend.h:8-13`（`DrawCommand`）、`src/Renderer.cpp:114-118`、`src/RenderThread.cpp:16-32`。

## Observer——无注销的广播

场景：一帧提交完要通知「外人」，但 `Renderer` 不该认识任何具体监听者。
不这么做会怎样：`Renderer` 持有具体对象引用并在帧尾逐个调用，通知方与被通知方焊死。
本项目怎么做：

```cpp
// include/smoke/RenderSignal.h:14-20
void connect(Slot slot) { slots_.push_back(std::move(slot)); }
void emit() {
    for (const Slot& slot : slots_) slot();
}
```

贴前：观察者就是一个回调列表加两个动作。贴后：`frame` 末尾 `emit` 一次（`src/Renderer.cpp:120`（`Renderer::frame`）），监听者是谁、干什么，模块一概不知。
代价落在谁身上：连接方——没有注销接口，回调寿命必须自己保证；emit 过程中回调被销毁照样会被调用（悬空风险）。注释明说这是有意取舍（`include/smoke/RenderSignal.h:8-9`）。
与教科书版本的差异：教科书 Observer 有 attach/detach 与状态同步语义；这里只有挂与发，且回调无参数——事件语义只有一种：「帧提交完了」。
证据：`include/smoke/RenderSignal.h:8-24`（`RenderSignal`）、`src/Renderer.cpp:120`。

## 句柄 + 注册表——ObjectPool 就是注册表

场景：调用方要长期持有对场景对象的引用，但不能给他们裸指针（对象会删、槽位会复用）。
不这么做会怎样：返回 `ObjectData*`，对象删除后就是无法检测的悬空指针。
本项目怎么做：

```cpp
// src/ObjectPool.h:73-82  句柄解释的唯一入口
Slot* lookup(Handle h) {
    if (h.index >= slots_.size()) return nullptr;
    Slot& slot = slots_[h.index];
    if (!slot.alive || slot.generation != h.generation)
        return nullptr;   // 代际不符 = 句柄已过期
    return &slot;
}
```

贴前：注册表的「查表」动作是三层防线——越界、死槽、代际。贴后：任何过期句柄到这都变成空指针，调用方用一次 `if` 就能发现「对象没了」（`src/ObjectPool.h:28-31`（`ObjectPool::get`））。
代价落在谁身上：所有访问方——每次访问一次校验；句柄失效是「返回空」而不是报错，错误处理是静默降级。
与教科书版本的差异：教科书注册表用 id 查找就结束；这里给 id 加了代际，把「曾经有效的 id」和「现在有效」区分开。
证据：`src/ObjectPool.h:17-47`（`acquire`/`release`）、`include/smoke/RenderObject.h:13-21`（`Handle`）。

## 够用的地方就不用模式

- `RenderQueue`、`Frustum`、`ShaderCache` 是被 `Impl` 直接组合的普通对象：没有可替换维度，套模式只添间接。`ShaderCache` 的 LRU 是数据结构选择，不是 Proxy。
- 必查清单逐项查过（13 个文件全文读过，grep 交叉验证：`GetInstance|friend|reinterpret_cast|dynamic_cast|throw|assert|constexpr|#define|accept(|visit(|registerX|shared_ptr` 均无命中）：没有 Singleton、没有注册表式多工厂、没有 Visitor、没有 CRTP、没有 NVI、没有侵入式引用计数、没有 Signal/Slot 库（只有自写的极简 `RenderSignal`）。
- 这里的「够用」是发现不是缺陷：模块只有一条主流程、一个后端，模式的收益（隔离变化）暂时没有变化可隔离。

## 待确认

- `Layer` / `shaderId` 取值范围没有运行时检查（`src/RenderQueue.cpp:18-19` 直接移位），调用方传超 16 位值会污染高位——真实使用方的取值纪律需要真实调用方代码确认。
- 多后端并存时 `RenderSignal` 的订阅者是否需要区分后端，仓库内无订阅者，无从判断。

## 关联知识

- [PIMPL 惯用法](../../02-design-patterns/cpp-specific/pimpl-idiom.md)
- [后端抽象：Bridge 与 Strategy 的取舍](../../02-design-patterns/structural/backend-abstraction.md)
- [观察者模式与无注销变体](../../02-design-patterns/behavioral/observer-pattern.md)
