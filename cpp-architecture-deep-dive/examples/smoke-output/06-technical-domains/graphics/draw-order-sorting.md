# 绘制顺序为什么是层、shader、深度
> 类型：通用原理 ｜ 分类：06-technical-domains/graphics

## 一句话概括

给绘制排队像给行李过安检：先按「这件行李归哪条通道」（层）分流，再按「用什么机器检查」（shader）把同类排一起，最后按「谁最着急」（深度）插队——机器不用频繁换，队伍也不乱。

## 解决什么问题

GPU 换一次状态（shader、纹理、混合模式）有真实开销；透明物体又必须严格按从远到近画才能混合正确。绘制顺序要在「少切状态」和「正确的混合次序」之间排序：把最影响状态分组的字段放最高位，把影响正确性的字段放在组内决定次序。

## 基本做法

通用规则（示意，非项目代码）：

```cpp
// opaque：state 优先、深度无所谓（深度测试兜底）
key = layer << 48 | shader << 32 | depth;
// transparent：深度必须精确从远到近，状态分组让位
key = layer << 48 | depth << 16 | shader;   // 反例对照
```

贴前：同一套打包手法，位段顺序随「谁说了算」变化。贴后：不透明批次把 shader 放高位（同 shader 相邻、切换最少），透明批次把深度放高位（混合次序正确优先于切状态次数）。

## 代价与适用边界

- 位段顺序是领域决策不是技术偏好：放错位要么状态切换翻倍，要么混合出错。
- 层（layer）的价值是「覆盖默认规则」：UI 覆在世界上方这类语义由层表达，不参与深度竞争。
- 深度只对「顺序敏感」的批次有意义；纯不透明批次靠深度测试，键里的深度只是次要优化。

## 本项目中的应用

- graphics（smoke_renderer）：全部批次按「层 → shader → 深度」打包（本模块只有不透明语义，深度是组内次序的次要键），层由 `Layer` 枚举三个值表达。案例展开见 [algorithms.md](../../07-module-case-studies/graphics/algorithms.md) 的排序键节、[execution-flow.md](../../07-module-case-studies/graphics/execution-flow.md) 的一帧流程。
- 模块总览：[graphics/index.md](../../07-module-case-studies/graphics/index.md)。

## 延伸阅读

<!-- 暂无外部链接 -->
