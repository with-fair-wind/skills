# 后端抽象：Bridge 与 Strategy 的取舍
> 类型：通用原理 ｜ 分类：02-design-patterns/structural

## 一句话概括

把「怎么对底层干活」收进一个纯虚接口，决策代码只跟接口说话——换图形 API 就像换插头，电器（调用方）不用改。

## 解决什么问题

具体平台的调用散在业务代码里，换平台就是全局重写；测试也无法脱离真平台跑。接口把平台调用收敛到一组方法后面，实现可以整套替换。

## 基本做法

通用写法（示意，非项目代码）：

```cpp
struct AudioBackend {                 // 决策方只认识这个
    virtual ~AudioBackend() = default;
    virtual void play(int id) = 0;
    virtual void stop() = 0;
};
std::unique_ptr<AudioBackend> createXAudio();  // 工厂绑定平台实现
// 调用方：backend->play(id); 换平台只换 createXxx 一行。
```

贴前：接口按「决策方需要做的事」切分，不按平台 API 切分。贴后：平台差异全部被压进实现类，调用方代码一行不改。

## 代价与适用边界

- 每次调用一次虚分派（间接 + 阻碍内联）；热路径上按命令批量过接口可以摊薄。
- 接口一旦发布难改：增删方法牵动所有实现；接口要按稳定的最小职责切。
- 抽象漏了就得破洞（接口不断加方法），抽象太细又绑死平台。

不该用：只有一个实现且没有替换预期时——间接买不到东西；接口设计前先确认「变的是哪一维」。

## 变体

- Bridge 全形：抽象与实现各有继承树，抽象的行为可以正交组合实现。
- Strategy：调用方能运行时挑选并切换整套实现；与 Bridge 的差别在「谁决定换」。
- Type erasure：用模板 + `std::function` 或概念约束把多态移到编译期/调用期，省虚表但复杂度换地方。

## 本项目中的应用

- graphics（smoke_renderer）：`IRenderBackend` 是这个家族的退化形——抽象侧没有子类（`Renderer` 直接组合接口），工厂函数只绑一个空桩实现；判定与参与者分析见 [design-patterns.md](../../07-module-case-studies/graphics/design-patterns.md) 的「Bridge / Strategy」节、[core-abstractions.md](../../07-module-case-studies/graphics/core-abstractions.md) 的 `IRenderBackend / OpenGLBackend` 节。
- 模块总览：[graphics/index.md](../../07-module-case-studies/graphics/index.md)。

## 延伸阅读

<!-- 暂无外部链接 -->
