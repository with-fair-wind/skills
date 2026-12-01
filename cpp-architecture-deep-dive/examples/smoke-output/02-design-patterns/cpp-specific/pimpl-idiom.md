# PIMPL 惯用法
> 类型：通用原理 ｜ 分类：02-design-patterns/cpp-specific

## 一句话概括

把类的私有成员整体搬进 .cpp 里的一个 `Impl` 结构，头文件只留一个 `std::unique_ptr<Impl>`——像把机器装箱只露出按钮：客户拿到的箱面（头文件）永远不会因为机器内部换零件而改版。

## 解决什么问题

头文件里每个成员类型都会顺着 include 链传染：实现头一改，所有 include 了门面头的编译单元全部重编；对库而言还意味着 ABI 变动。PIMPL 把实现类型隔离在 .cpp 里，头文件稳定不变，实现随便换。

## 基本做法

通用写法（示意，非项目代码）：

```cpp
// widget.h —— 对外只见指针
class Widget {
public:
    Widget();  ~Widget();
    Widget(Widget&&) noexcept;
    void doIt();
private:
    struct Impl;
    std::unique_ptr<Impl> impl_;
};
// widget.cpp —— 成员全在这里
struct Widget::Impl { BigDep dep; Cache cache; };
Widget::Widget() : impl_(std::make_unique<Impl>()) {}
```

贴前：头文件只剩前置声明加智能指针。贴后：实现成员的增删只动 .cpp，调用方编译单元不受牵连。

## 代价与适用边界

- 每次成员访问多一次指针间接；构造多一次堆分配。
- 特殊成员函数要自己管：析构、移动通常需要 =default 放在 .cpp（`Impl` 完整类型可见处）；忘了移动后的对象会带着空指针到处跑。
- 调试多一层跳转；成员初始化顺序藏在 .cpp 里，出错不如直白成员直观。

不该用：小值类型（间接成本不划算）、性能敏感的内层循环对象、不需要稳定头文件的内部类。

## 变体

- fast pimpl：用固定大小的对齐字节缓冲代替堆指针，省一次分配，换来的约束是 `Impl` 大小不能变。
- 带自定义删除器的共享 PIMPL：多处共享实现时用 `shared_ptr`，代价是所有权含糊。
- 接口类：连数据都不留、纯虚接口加工厂函数，隔离更彻底、调用更间接。

## 本项目中的应用

- graphics（smoke_renderer）：`Renderer` 用 PIMPL 包住十个成员（后端、池、队列、信号、缓存、视锥、环形缓冲、帧号、旗标、线程）；与标准做法的差异是配了默认移动构造并要求析构先收线程。见 [core-abstractions.md](../../07-module-case-studies/graphics/core-abstractions.md) 的 `Renderer` 节、[design-patterns.md](../../07-module-case-studies/graphics/design-patterns.md) 的 PIMPL 节、[cpp-design.md](../../07-module-case-studies/graphics/cpp-design.md) 的「unique_ptr 链式独占」。
- 模块总览：[graphics/index.md](../../07-module-case-studies/graphics/index.md)。

## 延伸阅读

<!-- 暂无外部链接 -->
