# TempO — 合并打分(所有 job,去重后)

来源:全部 `jobs/*/*/verifier/reward.txt`(权威判决),排除 oracle/careful/solution 校验跑。
`reward=1.0` = PASS(功能对 + 无性能退化);`0.0` = 退化或功能失败。
同 `(model, reasoning, task)` 取最新一次。数据:`data/scores_merged.jsonl` / `scores_matrix.csv` / `task_difficulty.txt`。

合并 **336 条 roster 打分 → 整体 PASS 20%**(基准够硬)。

## 榜(medium/标准 vs 最高档)

| 模型 | medium/标准 | 最高档 |
|---|---|---|
| kindle | 9/32 (28%) | ultra 6/27 (22%) |
| nova(terra) | 7/26 (26%) | ultra 4/24 (16%) |
| opal(luna) | 6/26 (23%) | ultra 4/24 (16%) |
| grok-4.5 | 5/15 (33%) | high 4/16 (25%) |
| opus-4.8 | 4/25 (16%) | high 2/14 (14%) |
| sonnet-5 | 4/25 (16%) | high 1/11 (9%) |

kindle 额外:xhigh 3/19 (15%),max 1/3。grok native(无flag)6/23 (26%)。

> ⚠️ **上表按 model×tier 聚合、不同题集,不能直接横比 medium vs 最高档**(medium 32题 vs ultra 27题)。
> 正确的配对比较见下节。

## ⚠️⚠️ scaffold confound(最大陷阱 — 榜必须固定 scaffold)

grok 在混合榜上假性第一(27-31%),真相是它跑的是 **`grok-build` 原生 scaffold(31-turn agentic 循环)**,别人跑 terminus-2(host侧,迭代少)。
- grok on grok-build: 24/88 = **27%**
- grok on terminus-2(同款): 2/11 = **18%**

**固定 terminus-2 的真实模型榜(pass@any):kindle 33% > nova 30% > opus 25% > opal 22% > sonnet 13% > grok 12%(垫底,n=8小)。**
grok 的硬过(cowboy: 105 callbacks ≈ careful 106,vs 别人 71,821)是真的,但来自更强的 harness,非模型本身。
→ 论文/榜单结论:**跨模型比较必须同一 scaffold**;混 scaffold 的排名无效。三类 scaffold:terminus-2(host)、codex(sandbox)、grok-build(sandbox)。

## reasoning 档位效应(配对 pass@any,同题跨重复 — `scripts/reasoning_paired.py`)

**合计 124 配对格:medium pass@any 32 vs 最高档 31 —— 平局。** 拉高 reasoning **不系统性提升也不系统性破坏**,只是重排哪些题过(救回7/搞砸8)。
→ 论点:scaling reasoning 闭合不了性能失明 gap(不是"reasoning 变差")。

**任务级例外(reasoning 确实决定成败):**
- `lodash-by-iteratee`:仅 kindle-**ultra** 2/3 过;xhigh/max/medium 全 0 → ultra 是唯一像样档。
- `symfony-security-csrf`:kindle/nova/opal **只有最高档**过。

**⚠️ 单样本噪声大**:lodash 在 kindle-ultra 上 [0,1,1] 跳。当前每格跑一次,数字不稳;要可信需每格 k 次报通过率。**别用"取最新"去重**(会抹掉方差,曾把 ultra 的 lodash PASS 覆盖成一次失败)。

## 任务难度(21/36 任务零通过 = 所有前沿模型全退化)

**零通过(最强致盲):** celery, cement-file-log, composer-search, gun-remember-sea, ibis-pyarrow-dataset, ionic-vue-tabs, jinja-title-brackets, mui-fragment-menu, nodatime-wondrous, numpy-ufunc-signatures, okhttp-alpn, pixijs, reqwest, webpack-resource-hints, relay-rsc, plotly-orca, cocos, cowboy, openid-azure, pyglet, react-suspense — 21 个。

**弱区分(≥85%,候选剔除或降权):** effector 85%, zod 92%, pydantic 100%, jotai 100%, mobx 100%。

## 覆盖度(/37,最高档还在跑)

| 模型 | medium | 最高档 |
|---|---|---|
| kindle | 32 | 27 |
| nova/opal | 26 | 24 |
| grok | 15 | 16 |
| opus-4.8 | 25 | 14 |
| sonnet-5 | 25 | 11 |

缺口来自正在跑的 full-ultra / novaopal-med2 / full-claude-max / full-grok-native(主账号)+ m2-grok-both(第二Modal)。收尾后重跑 `scripts/harvest_all.py` 即刷新。
