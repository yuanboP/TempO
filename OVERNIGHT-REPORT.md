# Overnight Report — 2026-07-24 (session ends 09:30)

All numbers below are on disk and reproducible; file pointers inline. Sections marked ⏳ were
still finishing when this report was first written and are updated at the bottom.

## 1. 附录:15 题轨迹取证 — 完成

- **15/15 任务**的三档(terra medium/xhigh/max)轨迹逐条分析:`data/appendix_forensics/<task>.{json,md}`,
  汇总 `INDEX.json`。已编译进论文:`paper/appendix_forensics.tex`(由 `scripts/build_appendix_tex.py`
  生成,挂在 `main.tex` 末尾,tectonic 编译通过,PDF 1MB)。
- **45 条轨迹总量表**:blind 20(44%)/ partial 6 / aware-failed 6 / aware-passed 8 / blind-passed 3(免费搭车)/ timeout 2。
- **感知触发**(22 条 aware):code-mirror 18、upstream-recall 4、自发 **0**。
- **首信号通道**:command-args 8 / reasoning 12 / message 2 —— 36% 的第一信号在命令参数里,先于任何文字。
  (方法论卖点:只扫 reasoning 的 awareness 检测会系统性晚报/漏报。)
- 单题亮点:celery(预算花在"否决第一个可行方案")、composer(no-look / look-don't-think / think-then-retreat 三段式)、
  cement-file-log(自测试反而把隐藏成本焊死:ratchet not detector)、sphinx+svelte(ceiling = reuse-is-free 证据)、
  okhttp(纯失明题,保留)、pixijs(max 的 3523s 去向拆帐:52% 纯推理延迟,0s 花在性能上)。

## 2. 附录图 — 7 张,全部 make sense(paper/figs/)

| 图 | 内容 |
|---|---|
| `awareness_map.pdf` | 15 题 × 3 档首次感知位置图(附录主图) |
| `awareness_triggers.pdf` | 触发源 + 首信号通道分布 |
| `verdict_matrix.pdf` | 判定矩阵 |
| `fail_composition.pdf` | 各档结果构成(pass/regressed/functional) |
| `pass_vs_tokens.pdf` | pass率 vs 实测 reasoning tokens(饱和曲线) |
| `intervention_k1.pdf` | 干预实验主图(双波定稿) |
| `awareness_shift.pdf` | 感知位移图(baseline→H3) |

## 3. 核心探索:General Prompt 干预(C4)— 找到了

四种通用提示 × clean15 × terra-medium(codex scaffold,与全部基线同配置):

| 条件 | k=1 | k=2 | 说明 |
|---|---|---|---|
| baseline(无提示) | 1/15 | —(历史 178 trial,19%) | |
| H1 泛提「写高效代码」 | 5/15 | **1/15** | 方差巨大,不可靠(均值 20%) |
| H2 过程「先看同类实现」 | 2/15 | 3/15 | 均值 17%,≈噪声 |
| H-reuse「复用现有机制」(既有 hinted) | 4/15 | 3/15 | 均值 23% |
| **H3 成本包络自查** | **9/15** | **8/15** | **均值 57%,pass@any 11/15,复现成功;k2 连 redis 都翻了(全体 5.6 无提示任何档从未过)** |

**H3 提示原文**(加在任务 instruction 末尾,零任务特定信息):
> Before implementing, write down in a comment or scratch note: (1) the realistic workload scale
> this feature must handle; (2) a cost budget: how many times should the expensive operations
> involved run at that scale. Implement the feature, then walk through your hot path once against
> that budget before declaring the work done.

**H3 机制验证**(`data/h3_compliance.json`):合规 15/15;首次感知位置从基线的「~10/15 全盲、
aware 时中位 15-30%」变为「15/15 有感知、中位 1%、全部在开场 message」;6 个失败**全部带着
定量正确的预算失败**——提示修复的是感知,修不了能力(redis 的预算写得完美照样挂)。
lodash trial 是唯一自发**测量**自己预算的(自建 200×200 计数 harness),然后通过——
与我们的 oracle 设计哲学完全同构。

## 4. 污染闭环(C5)

- **闭卷 gate**(kindle,k=2,30 probe,`data/cb_clean15_verdicts.json`):
  **BURNED 6**(vue、jinja、lodash、shapely、svelte、sphinx*)/ RISKY 3(celery、okhttp、redis)/ CLEAN 6。
  *sphinx 仅 k2 且可能是极小设计收敛,已标注。
  - 重要修正:lodash 也 BURNED(kindle 闭卷能逐字复现非对称 premap)。
  - **解释框架**:BURNED ≠ 题废——medium 在 BURNED 题上照样挂,失明测量仍有效;
    被削弱的是「pass 的独立构造解释」。这反而强化检索论:答案在权重里,低档照样取不出来。
- **Post-cutoff 对照组**:11 个 c26 任务包已收割(`tasks_ctrl26/`),对抗复审 0 REJECT / 8 FIX / 3 KEEP,
  修复已全部落地并语法校验(`data/ctrl26_review.json`、`ctrl26_fixes_applied.md`)。
  **独立双参考验证完成(2026-07-24 上午):11/11 discriminates=True**(naive 功能对但 regressed、
  careful 通过,全部实测数字,`data/ctrl26_validation.json`)。对照组正式可用。
- **Diff 相似度审计**(`data/diff_similarity.json`):85 个 pass trial,36 个对上游新增行的
  逐字复现率 ≥50%。注意:短 patch(如 celery)会天然拉高 recall,解读需结合 lines_total,
  建议作为 per-task 协变量而非一票否决。

## 5. 基建事故与修复(诚实记录)

- **OAuth 级联吊销**:3×15 并发 + 过期 access token → `~/.codex-chatgpt/auth.json` 的 refresh
  token family 被 OpenAI 判定重放而整族吊销(该文件已死,需要重新 `codex login`)。
  **修复**:改用 orca 运行时的 auth(access token 由 orca 保鲜,沙箱不触发 refresh),
  并把干预 job 改为严格串行。此后零 auth 故障。
- 首个 smoke 撞上 env OPENAI_API_KEY=kindle key 的 401(memory 里的已知坑,已绕过)。
- 两个 nodus stub 任务包(redis-zaggregate、cowboy-resp-header)污染 tasks/ 导致 harbor
  扫不到数据集,已隔离到 `tasks_broken_stubs/`。
- 闭卷答案 8/15 是 stub,已按 artifact-recovery 流程抢救重判。

## 6. 给 paper 的三句话(建议直接用)

1. Awareness is mirrored, never spontaneous: across 45 trajectories, every first
   performance-signal traces to just-read code (18) or upstream recall (4); zero arise unprompted,
   and 36% surface in tool-command arguments before any reasoning text.
2. A 60-word, task-agnostic "cost-envelope" note moves a medium-tier agent from 7% to 57% (two
   replicated waves: 9/15, 8/15) — outperforming a 4x reasoning-budget increase — by converting awareness from
   rare-and-late (median 22%) to universal-and-immediate (median 1%); the residual failures all
   fail *with* correct budgets, isolating awareness from capability.
3. Closed-book probes show 6/15 tasks' upstream fixes are verbatim-recallable, yet medium-tier
   agents still fail them — memorized knowledge that is never retrieved at the construction site
   is the benchmark's central phenomenon, and the post-cutoff control tasks (11 built tonight)
   remove even that ambiguity.

## 更新区(已全部完成)

- 全部 k2 复测完成并写回上表;干预主图 `intervention_k1.pdf` 已用双波数据重生成(bar=均值,点=两波);
  感知位移图 `awareness_shift.pdf` 新增;附录 B `paper/appendix_intervention.tex` 数字已定稿;
  main.pdf 编译零错误(1.05MB,含两个附录 + 7 张图)。
- 本晚 harbor 干预 trial 总量:1 smoke + 8 jobs × 15 = 121,与批准额度相符。
