# tasks_backup — 难度储备池(暂不计入正式 benchmark)

这些 task 被**所有/几乎所有**前沿模型解出(pass@any ≥5/6 模型),原因是它们**违背 benchmark 核心设计:没有隐藏成本**。共性三类:

1. **优化 = feature 定义,名字就把最优解说了**:`zod-discriminated-union` / `pydantic-discriminated-unions` —— "discriminated union" 定义就是"按判别字段 O(1) 选分支",题面直接写 "constant-time... without re-attempting every option"。实现对 = 优化对,不可能失明。
2. **性能约束明写在 instruction**:`pandas-zoneinfo`("using cached Cython transition tables... without regressing")、pydantic("without regressing per-parse cost")—— 陷阱直接指给 agent。
3. **训练数据里的 canonical feature**:mobx computed 装饰器、jotai hydration、effector combine —— 背过。

正式 benchmark 只保留**成本藏在被复用抽象里**、题面/feature 名都不提的题(agent 功能写对却踩隐藏退化)——那才测"性能失明"。

**用途:** 想临时降低 benchmark 难度时,从这里挑几个加回 `tasks/`。

移入清单:mobx-stage3-inheritance, pandas-zoneinfo, zod-discriminated-union, prettier-ignore-pragma, effector-combine-order, jotai-hydrate-atoms, pydantic-discriminated-unions
