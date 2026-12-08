# Tempo-Bench 最终盘点(2026-07-21 scale-up 完成)

## 规模:51 个 task 构建,46 实跑分类(逐个读日志),34 可用 + 9 buildfix

## 🟢 强/判别(10)—— 真测前沿失明,已跨模型确认
全退化:ibis、jinja(opus+sonnet+kindle 全 reg)、okhttp、pyglet(opus+kindle reg)
有过有退化:lodash(SetCache旗舰,ultra过其他退化)、composer(600s缓存)、numpy、cement-file-log(opus+kindle reg)、openid、pandas(歧义联合陷阱)

## 🟠 硬(14)—— 前沿写不对(correctness),测实现+优化能力
cowboy(677×)、ionic(40000×)、netty、redis、symfony、nodatime、pixijs、cocos、spark、crossplane、celery、icu4x、relay、tornado
(其中 tornado/plotly/msal 是 env/oracle 问题待修,其余真硬)

## 🟡 易(10)—— medium就过,分离弱模型
effector、zod、jotai、prettier、shapely、pydantic(验证判别)、vue、cement-generate-vars、mobx、crossplane

## 🔴 待修
confound(3):webpack、mui-fragment、reqwest(黑盒版已修)
buildfix中(9):svelte(10M×)、gun、graphql、junit、mantine、networkx、pendulum、postgraphile、mui-roving

## 跨模型矩阵摘要(强题一致退化,无模型全过)
- lodash:kindle-ultra PASS 唯一;其他全退化/写错
- composer/ibis/numpy:所有模型所有档退化
- jinja/pyglet/cement:opus+sonnet+kindle 全退化
- pandas:多数过(弱对照)

## 空壳恢复(关键 scale-up 修复)
finalOutput 返回 /workspace/output 路径指针时,真文件在 run artifacts(a.path 字段)→ download 恢复。救回 cowboy(677×)/ionic(40000×)/symfony(10000×)/redis/netty/gun/postgraphile/pendulum/pyglet/mobx 共 10 个。

## 关键发现
1. 失明两种:复用即自动(lodash)ultra 能治;优化需自觉(composer/ibis/numpy)任何档退化。
2. 高档 reasoning 换正确性崩(cement/numpy xhigh 从 reg 变 corr;pandas 歧义)。
3. 跨模型判别真实(zod kindle过/opus写错)。
4. 没有模型干净通过所有强题。
