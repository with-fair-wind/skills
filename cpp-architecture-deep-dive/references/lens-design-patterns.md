# 视角：设计模式

## 读什么

对象之间「谁创建、谁保存、谁调用、实现在哪里被确定」的协作关系，以及这些协作把哪类变化限制在了哪里。

## 怎么找

- 先找变化发生的位置（换后端、换工具、换策略），再找谁创建对象、谁保存它、谁调用哪个接口、具体实现何时确定；沿一条真实调用路径确认分派如何改变行为。
- 按特征搜：
  - 纯虚类 / 抽象接口 → Strategy、Bridge、Observer 候选
  - `static` 实例访问函数（`instance()`、`GetInstance()`）→ Singleton
  - 注册表加创建函数（`registerX` / `createX`）→ Factory
  - 回调列表或 `std::function` 成员 → Observer、Command
  - `template <class T> class X : public T` 或 `static_cast<T*>` → CRTP
  - 只含一个指针的 pimpl 类 → PIMPL
  - 显式 `accept` / `visit` → Visitor
  - 池、缓存、复用容器 → Flyweight、Object Pool、Proxy

## 记录字段

公共列之外补记：模式名、参与者（哪个类扮哪个角色）、绑定位置、替换点、教科书版还是变体。

## 判定门槛

- 写得出「参与者 + 省了哪处判断、多了哪次间接或生命周期约束 + 不这么做会怎样」才算一个模式；仅形似的记 `[推断]`。
- 普通函数、值类型、直接组合也可能是值得记录的选择，模式名只是帮助检索。
- 必查清单：GoF 23 个，另加 CRTP、Policy-Based Design、Type Erasure、PIMPL、NVI、侵入式引用计数、Signal/Slot、句柄加注册表。
- 本机装有 `design-modern-cpp-architecture` 时，模式定义与权衡参照它的 `references/classic-patterns-cpp23.md` 与 `references/generic-and-static-patterns.md`；没装就用上面的必查清单。

## 常见误判

- 多个子类共享接口：先看调用方能否选择或替换一套算法、或由对象内部状态决定下一步；只看到继承就只描述多态。
- 一个工厂函数：跟到具体构造和返回处，确定它集中管理的是选择、依赖装配还是寿命。
- 一个回调列表：检查订阅、通知、注销，尤其通知过程中对象被销毁时的约束。
- 模板参数控制行为：找到实例化点，说明哪些决定被提前到编译期、调用方承担了哪些类型约束。
- 简单直接的代码不是缺陷：解释清楚它为什么已经足够，同样是一条有价值的发现。

## 产出落点

`design-patterns.md`（套 `assets/design-patterns-template.md`）。

## 完成标志

每个核心抽象都被本视角过一遍，或明确记为「不涉及（已查：范围）」。
