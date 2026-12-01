# 观察者模式与无注销变体
> 类型：通用原理 ｜ 分类：02-design-patterns/behavioral

## 一句话概括

一处广播、多方收听：发布者维护一张「谁想听」的回调名单，事件发生时挨个打一遍电话——发布者不认识任何听众。

## 解决什么问题

状态变化要通知「不知道有多少个、将来还会有谁」的各方。直接持有听众引用，发布者与听众焊死；观察者把「通知谁」从编译期挪到运行期注册表里。

## 基本做法

通用写法（示意，非项目代码）：

```cpp
class Signal {
    std::vector<std::function<void()>> slots_;
public:
    void connect(std::function<void()> s) { slots_.push_back(std::move(s)); }
    void emit() { for (auto& s : slots_) s(); }   // 顺序调用
};
```

贴前：发布者只有一个回调列表加两个动作。贴后：事件源在状态变化处 `emit()`，任何关心者 `connect` 一个回调即可，双方零依赖。

## 代价与适用边界

- 寿命是最常见的坑：听众先死、信号后到，就是悬空调用；成熟方案都配注销与连接管理，代价是接口变重。
- 通知顺序依赖注册顺序；回调里再 `connect`/`emit`（重入）会修改正在遍历的列表，需要防御。
- 广播是同步的：一个慢回调拖住整条 emit 链。

不该用：固定的一对一通知（直接函数调用更直白）；需要返回值或严格顺序契约的通知（观察者天然无序）。

## 变体

- Signal/Slot 库（自动注销、连接对象管理寿命）：重，换安全。
- 事件队列（广播变投递，异步消费）：换并发模型。
- 无注销极简版：约定回调寿命由连接方保证——适合回调注册后永不注销的场景。

## 本项目中的应用

- graphics（smoke_renderer）：`RenderSignal` 是无注销极简版——`connect` 存 `std::function`，`frame` 末尾 `emit` 一次广播「本帧已提交」；仓库内没有订阅者，寿命风险停留在约定层。见 [design-patterns.md](../../07-module-case-studies/graphics/design-patterns.md) 的 Observer 节、[core-abstractions.md](../../07-module-case-studies/graphics/core-abstractions.md) 的 `RenderSignal` 节。
- 模块总览：[graphics/index.md](../../07-module-case-studies/graphics/index.md)。

## 延伸阅读

<!-- 暂无外部链接 -->
