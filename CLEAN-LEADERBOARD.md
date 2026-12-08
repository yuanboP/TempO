# TempO 干净榜 — 仅区分性任务

7 个"人人解出"的 easy 题已移入 `tasks_backup/`(优化=feature定义 / 约束写题面 = 没隐藏成本)。
指标:**pass@any**(跨重复,不取最新)· 排除限流假失败 · `scripts/clean_leaderboard.py`。
已打分区分性任务:**29**。

## A. 干净榜 — 按(模型×reasoning档)细分

**reasoning 档位 = 不同能力层,绝不跨档聚合**(聚合会把 lodash 的 ultra 专属解糊掉)。pass@any 跨重复,排限流假失败。

| 模型×档 (scaffold) | pass@any | |
|---|---|---|
| **nova-medium** (terminus) | 4/24 = 16% | 并列最强 |
| **kindle-ultra** (codex) | 4/24 = **16%** | (排除nudged后,原5→4) |
| kindle-default (terminus) | 1/6 = 16% | n小 |
| grok-medium / grok-high (grok-build) | 3/25 = 12% | |
| **kindle-medium** (terminus) | 3/26 = 11% | |
| opal-ultra (codex) | 2/25 = 8% | |
| grok-default (grok-build) | 2/25 = 8% | |
| opal-medium / nova-ultra | 1/25 = 4% | |
| kindle-**xhigh** (terminus) | **0/13 = 0%** | 比 medium 还差 |
| kindle-max | 0/2 = 0% | |
| **opus 全档 (default/high/max)** | **0%** (0/17, 0/19, 0/2) | |
| **sonnet 全档 (default/high)** | **0%** (0/17, 0/16) | |

**三个细分才看得见的硬结论:**
1. **档位非单调**:kindle **ultra 20% > medium 11% > xhigh 0%**。顶格 xhigh 比 medium 还烂 → "高 reasoning 把正确性做崩"在档位级坐实。
2. **lodash 是 kindle-ultra 做出的**(kindle-ultra ✅;medium/xhigh/max 全 reg)——聚合会抹掉,细分才显。
3. **claude(opus+sonnet)每一档都 0 通过。** 之前 full-claude-max 的 pass 全在已移走的 easy 题(jotai/effector/prettier/svelte)。去掉"优化写题面"的题后,**claude 各档对隐藏退化完全失明。**

⚠️ **confound**:kindle-ultra=codex scaffold,kindle-medium/xhigh=terminus。ultra 的 20% 同时占了"更高 reasoning"+"不同 scaffold"两个便宜,不能干净归因到 reasoning 单因素。要纯看 reasoning 须让 ultra/medium 同 scaffold 跑。

## B. grok scaffold 红利(单列,勿混入模型榜)
- grok on grok-build(31-turn agentic): 5/25
- grok on terminus(同款): 0/6
→ grok 的战绩全是 harness 给的,纯模型 0。

## C. 尽力榜(各取最好 scaffold/档)
kindle 24% > nova 20% ≈ grok 20%(grok-build)> opal 8% > opus/sonnet 0%

## D. 任务难度:19/29 零通过

**零通过(19):** jinja, numpy, pixijs, relay, gun, celery, ionic, nodatime, composer, okhttp, cement-file-log, plotly, ibis, react-suspense, webpack, icu4x, msal(n=1), tornado(n=1), sphinx(n=1)
**部分可解(10):** symfony 3/5, shapely 3/6, redis 2/4, vue 2/4, lodash 2/6, cement-generate 2/6, svelte 2/6, mui 1/6, cowboy 1/5, cocos 1/4

## E. 各模型独家攻破(只有该模型解出,别人全 0)

任务探测的是不同的隐藏成本盲区——没有单一"最强",而是"谁能啃下哪一类"。

**标准条件下(排除 nudged 提示词跑 + 限流假失败)只有 2 个真独家:**

| 模型×档 | 独家攻破 | GT 核查 |
|---|---|---|
| 🏆 **grok-high** (grok-build) | `cowboy-stream-cap` | **VALID**:careful 参考逐字节匹配上游 Cowboy 0.8.2 `init_stream/5`;grok `callbacks=105` ≈ 参考 106,别人炸到 71,821(700×) |
| 🏆 **nova-medium** (terminus) | `cocos-ui-skew` | **VALID**:匹配上游 PR #18212,shear 数学一致;nova metric=0.0 甚至优于参考 |

**~~kindle-ultra / mui-fragment-menu~~ 已撤销**:kindle 的 mui 唯一 PASS 来自 `codex-ultra-nudged`(加了架构提示词),标准 prompt 下 kindle-ultra mui = FAIL(functional,已在 rerun-ultra-clean 复现)。竞争者(nova/opal)的标准 mui 跑又被限流杀过 → 才假性显得"独家"。**标准条件 mui = 0-solve。**

### GT 效度审计(3 个 subagent 深挖上游真实修复)
- **全部 VALID**:三个 careful 参考都 = 真上游修复(cowboy 0.8.2 / mui PR#48122 / cocos PR#18212),阈值都有物理依据(体积÷cap、零克隆不变量、5×理想边界),度量都黑盒。**benchmark 效度扎实。**
- **共性风险(记进方法论)**:任务钉死了参考的具体选择(cowboy 钉 `init_stream/5` 旧 API、cocos 硬 import `components/` 路径、mui 只 instrument `MenuList.js`)→ **用别的合法上游优化的模型可能因"不匹配"被误判失败,非因性能**。所以"独家"部分反映"照字面 spec 做",而非纯能力差异。

### 独家攻破的计数规则(新定)
只有 **标准 prompt + 非限流污染 + 覆盖到该 (模型×档)** 的 PASS 才算独家;nudged / 竞争者被限流的,不算。

→ 论点:benchmark 区分不同模型的不同盲区。grok 纯模型整体弱(terminus 0),但 grok-build 在需要长迭代深挖的题(cowboy)上有别人到不了的深度。

## 已知 caveat(须补)
1. **覆盖不齐**:kindle 29 / opus 23 / sonnet 21 / nova·opal 25 / grok-terminus 仅 6。要出正式榜须补齐同一 scaffold 全覆盖。
2. **单样本方差**:多数 cell 跑 1 次,lodash 类 0↔1 跳;正式榜每格需 k≥3 报通过率。
3. **新题欠测**:msal/tornado/sphinx/icu4x/mantine/networkx/postcss/postgraphile/spark/xstate 基本没跑,难度未知。
4. **pendulum-tz build 坏**(setup.sh Alpine bug),全局需修。
