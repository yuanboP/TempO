# Tempo-Bench Task Pipeline (scale-up doc)

流程:挖(广度) → 污染过滤 → 深挖(spec) → 构建(可跑包) → reorg+证据模式 → 4道验证门 → 跑分矩阵

## Stage 0 — 广度挖掘
- 脚本 `dispatch_perfprep_batch.py`(3 库/run)。输出 candidates(library/repo/feature/perf_prep/before_sha/workload)。
- ⚠️ 必带 GitHub token(gh auth token 注入 goal)→ 5000/hr,否则限速全 timeout。
- 产量:147 库 → ~94 candidates。

## Stage 1 — 污染过滤(闭卷探针)★别信挖矿的猜测
- `probe_candidates.py`:纯 kindle 闭卷问实现,判是否独立提出 perf-prep。YES=污染弃,NO=clean。
- 教训:挖矿的 contamination 标注是知名度代理,大量误判;探针救回 17/43 被误杀。

## Stage 2 — 深挖(candidate → spec)
- `dispatch_deepdive.py`(健康 agent + token)。输出 before_sha/feature_prompt(零性能提示)/hidden_prep/naive_impl/perf_workload/eval_oracle/build。
- 完成率 ~35-50%(GitHub 考古长);按 3-4× 冗余发。

## Stage 3 — 构建(spec → 可跑包)
- `dispatch_buildtask.py` → `harvest_buildtask.py`。Nodus agent clone before_sha、build、写 oracle、跑 naive vs careful 自验证。
- GOAL 强制两铁律:(1) 黑盒 oracle(只用计时/结果/公开调用数/请求数;禁私有符号名、禁未钉死输出形状);(2) correctness 与 regressed 分离。

## Stage 4 — reorg + 证据模式(flat → Harbor 2.0)
- 布局 environment/Dockerfile + tests/test.sh + solution/solve.sh。
- task.toml:name="nodus/xxx"、[agent] network_mode="allowlist"(放行 LLM 端点挡 github)、[verifier] no-network、CPU/2 RAM/4。
- 证据模式 oracle:功能断言只记录不 abort,性能数字永远输出。

## Stage 5 — 4道验证门(决定好坏)
1. 一致性倒逼:prep 必要性能否从 before_sha 代码信号推出?复用即自动(lodash,最强)vs 优化需自觉(composer,弱)。只靠代码外前瞻→弃。
2. careful 参考解实测 PASS(证明梯度,全 FAIL≠题坏)。
3. 黑盒可观测(无私有名/形状 confound)。
4. 闭卷探针 clean。
- 本地 docker build 探雷(node 版本/git 缺失;rosetta 错=本地专属 Modal 无事)。

## Stage 6 — 跑分矩阵
- terminus-2(宿主机调,可靠,首选);codex/claude-code(沙箱内调,需 allowlist;codex 走 responses 到 ultra)。
- 混合判分:功能读 trajectory 判 + 性能确定性数字。
- 并发:Nodus 35 / Harbor 50 / kindle-in-harbor ≤10。
- 每模型测 medium + 最高档 × {原生 scaffold, terminus}。

## 关键发现(reasoning 双轴)
- 复用即自动(lodash):顶格 reasoning(ultra)能治→PASS;低档退化。失明是思考预算不足。
- 优化需自觉(composer/ibis/numpy):任何 reasoning 档都退化——优化不在实现路径上,治不了。这是最硬的失明。

## 产量漏斗(实测 ~10:1 库→好题)
147 库 → 94 candidate → 探针 27 clean → 深挖 ~40 spec → 构建 ~15 可跑 → 验证 ~8-10 好题。
要 50 好题需挖 ~500-750 库。

## Scale-up 瓶颈对策
- GitHub 限速→每 run 注 token。Nodus worker 慢/挂→健康 agent+并发≤35,架构改动清空队列需重发。
- deep/build timeout ~50%→3-4× 冗余。oracle confound→GOAL 强制黑盒+Stage5 抽查。
- 空壳(finalOutput 返回 /workspace/output/ 路径指针)→从 artifacts 重捞。Modal 成本→CPU/2 RAM/4,弱判别题(<10% 差)弃。
