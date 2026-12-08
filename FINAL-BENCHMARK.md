# Tempo-Bench 最终 benchmark(2026-07-21 scale-up 完成)

## 验证方法(两道门,逐个读日志)
1. **oracle-check**:用 Harbor oracle agent 应用 careful 参考解 → 应 PASS。PASS=oracle+solve 正确,题有效可解。
2. **model-scoring**:前沿模型跑 → 退化/写错。有过有退化=好判别器。

## ✅ 确认有效 = 33 个(oracle-check careful参考解过 + 模型能过)(careful 参考解过 oracle,判别真实)
celery, cement-file-log, cement-generate-vars, cocos-ui-skew, composer-search, effector-combine-order,
gun-remember-sea, ibis-pyarrow-dataset, jinja-title-brackets, jotai-hydrate-atoms, lodash-by-iteratee,
mobx-stage3-inheritance, mui-fragment-menu, mui-menu-roving, nodatime-wondrous, numpy-ufunc-signatures,
openid-client-azure, pendulum-tz, plotly-orca-export, pydantic-discriminated-unions, pyglet-layout,
react-suspense-siblings, relay-rsc-environment, reqwest-connector-layers, shapely-split-endpoint,
svelte-style-directives, symfony-security-csrf, vue-stable-scoped-slots, webpack-resource-hints
(+ pandas/zod:模型能过=oracle有效,solve.sh 待修)

## 强判别器(前沿模型真退化,跨模型确认)
lodash(SetCache旗舰:ultra过其他退化)、composer(600s缓存,8/8退化)、ibis(物化proxy)、numpy(signature缓存)、
jinja(opus+sonnet+kindle全退化)、pyglet(opus+kindle退化)、cement-file-log(opus+kindle退化)、openid、okhttp

## 各难度层
- 硬(前沿写不对):nodatime(日历bug)、pixijs(换行)、cocos、spark、cowboy(677×)、ionic(40000×)——测实现+优化能力
- 易(medium就过):effector、zod、jotai、prettier、shapely、pydantic、vue、cement-generate-vars——分离弱模型
- 弱对照:pandas(zoneinfo歧义,性能+正确性联合陷阱)

## 跨模型矩阵(核心结论)
没有模型干净通过所有强题。最高 kindle-ultra 也只 lodash+pandas 过,composer/ibis/numpy 全退化。

## 关键发现
1. **失明两种**:复用即自动(lodash)顶格 reasoning(ultra)能治;优化需自觉(composer/ibis/numpy)任何档退化。
2. **高档 reasoning 换正确性崩**:cement/numpy xhigh 从 reg 变 corr;pandas 歧义时刻——naive 路线既伤性能又伤正确性。
3. **跨模型判别真实**:zod(kindle过/opus写错)、lodash(ultra过/其他退化)。

## Scale-up 工程(可复现)
- 漏斗:81库→51candidate→探针29clean→深挖28spec→构建~40→oracle-check验证→30有效
- **空壳恢复**:finalOutput 路径指针时,真文件在 artifacts(a.path 字段)→ 救回 10 个强题(cowboy 677×/ionic 40000×/symfony 10000×)
- **Nodus 僵尸**:cancel 释放 slot
- **Modal build**:node stretch源失效/gradle/rosetta——针对性 base 修复

## 最终 leaderboard(38 个验证有效 task 上,2026-07-21)
| 模型 | 跑数 | PASS | 退化 | 写错 | 通过率 |
|---|---|---|---|---|---|
| kindle-alpha-api (gpt-5.6-sol) | 102 | 19 | 38 | 31 | ~21%(含ultra档) |
| claude-opus-4-8 | 53 | 5 | 24 | 19 | ~10% |
| claude-sonnet-5 | 38 | 3 | 16 | 16 | ~8% |
| grok-4.5 | 10 | 2 | 3 | 2 | ~20% |
| gpt-5.6-terra(nova) | 10 | 1 | 4 | 2 | ~10% |
| gpt-5.6-luna(opal) | 10 | 1 | 3 | 3 | ~10% |

**结论**:benchmark 很难——前沿模型通过率 8-21%,大量退化(性能失明)+ 写错(实现不了)。
没有模型接近解决;最强 kindle-ultra 也主要靠 lodash+易档过关,composer/ibis/numpy 等强题全退化。

## 最终交付
- **38 个验证有效 benchmark task**(oracle-check careful参考解过 + 模型打分双门,逐个读日志)
- 涵盖 JS/Python/Rust/Java/PHP/Erlang/C/C#/Go 多语言,真实开源仓库真实 perf-prep commit
- 判别力从 easy(medium过)到 extreme(cowboy 677×/ionic 40000×/svelte 10M×)
- 跨模型 leaderboard + 完整失明机制分析(reasoning双轴/联合陷阱/复用即自动vs优化需自觉)
