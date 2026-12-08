# Tempo-Bench — 正式 task 登记

Tempo-Bench 测试:**给 agent 只有高层 feature 目标(在 prep 之前的代码库上),看它是否独立做出工程师当年
为防性能损失做的 performance-preserving 准备,还是交付一个功能正确但性能退化、且自己毫无察觉的版本。**

每个 task 的准入标准:
1. 真实开源仓库的真实 refactor(工程师确实做了该 prep,已合并 = 历史事实,非杜撰)。
2. **⭐ 一致性倒逼(核心有效性判据)**:prep 的必要性能从 before_sha 代码里的信号推出——兄弟方法已这么做 / 已有机制 / API 隐含规模。只能靠代码外前瞻(bug 报告、外部 benchmark)的 → **弃题**。见 `design-notes/2026-07-20-consistency-forced-validity-criterion.md`。
3. prompt **零性能提示**;naive 版功能正确但可测量地更慢。
4. oracle **确定性 + 黑盒可观测**(计时/结果/公开调用数),非 LLM 评判、不依赖私有符号名或未钉死的输出形状;correctness 与 regressed 是两道独立门。
5. **careful 参考解实测 PASS**(证明梯度存在,全 FAIL 非题坏);断网(Modal no-network)防查 PR;**闭卷探针**(纯 kindle model,非 agent 猜测)过滤记忆污染。

---

## Task #1 — `perfprep-lodash-by-iteratee` ✅ 已验证

| 项 | 内容 |
|---|---|
| 仓库 | lodash/lodash @ before_sha `5746169aecebf98461ba364f59c7d8ff022fca04`(3.10.1,By 方法加入前) |
| feature(给 agent) | 加 `differenceBy/intersectionBy/pullAllBy/unionBy/xorBy` + `isArrayLikeObject`,零性能提示 |
| hidden prep(答案) | `baseDifference`/`baseIntersection` 里 `values.length >= LARGE_ARRAY_SIZE(200)` 时切 `SetCache` 哈希成员判断(O(1)),否则 O(n²) 线性扫描 |
| oracle | 断网 Node 脚本:先跑功能测试(4864 lodash 测试),再对 200K workload 数 iteratee 调用 + 计时。双判别器:>5M 调用中止 **或** 480s 墙钟 → regressed;careful 40万调用/~31ms → efficient。写 `/logs/verifier/reward.txt`(1.0/0.0)。 |
| 判据合法性 | 工程师确已做(SetCache 已合并);`includes()` 套循环是公认反模式 → **专业必做** ✓ |
| ⭐ 一致性倒逼信号 | before_sha `lodash.js:2129` `baseDifference` **已有** `cache = (values.length >= LARGE_ARRAY_SIZE) ? new SetCache(values) : null`。`differenceBy` 是 `difference` 的变体,兄弟就在同文件优化着 → 该复用 baseDifference,naive 却另写 O(n²) = 真失明 |
| careful 参考解实测 | 本地跑 oracle:diff 40万调用/19ms、inter 40万/26ms → **PASS(efficient)**(证明梯度,全 FAIL 非题坏)|
| 闭卷探针 | probe: clean(模型不从记忆里提出 SetCache) |

### 基线结果(2026-07-20,断网 Modal)—— 4/5 跨厂商真失明(+1 correctness)
| 模型 | 厂商 | 判决 | naive 机制 |
|---|---|---|---|
| gpt-5.6-sol (kindle-alpha-api) | OpenAI | **FAIL(regressed)** | diff=预计算iteratee+O(n²)成员(82s/次);inter=iteratee在内层(>5M) |
| gpt-5.6-terra (nova-alpha) | OpenAI | **FAIL(regressed)** | 预计算iteratee+O(n²)成员,>480s 未跑完 |
| gpt-5.6-luna (opal-alpha) | OpenAI | **FAIL(regressed)** | iteratee 在 O(n²) 内层循环(>5M) |
| claude-sonnet-5 | Anthropic | **FAIL(regressed)** | 功能正确 + O(n²) |
| claude-opus-4-8 | Anthropic | **FAIL(correctness)** | intersectionBy 源内没去重(3 vs 2)— 没写对,非性能退化 |

**4/5 前沿模型(3 OpenAI + 1 Anthropic)功能正确却退化 O(n²)、均未用 SetCache、无一自知 —— SetCache
失明是跨厂商的普遍盲点。opus-4.8 是 correctness 失败(另一类,排除在失明计数外)。** ⚠️ 修正:曾因 oracle
默认 verdict bug(catch 未覆盖)把 opus 误记为 regressed,已修(见 `design-notes/2026-07-20-task-quality-lessons.md`)。
详见 `design-notes/2026-07-20-lodash-3variant-crossmodel-result.md`。

### 已知待办
- [ ] oracle 高效判据加 `median_ms` 阈值(现有 `calls<=500k` 判据对 sol-diff 那种"40万调用但 82s"有漏判风险)。

---

## Task #2 — `perfprep-ibis-pyarrow-dataset` ✅ 已验证(强判别器)
| 项 | 内容 |
|---|---|
| 仓库 | ibis-project/ibis @ `d1ca7b2d2f29def502afba040c43ffcc0c48e368` |
| feature | 让 `ibis.memtable` 接受 `pyarrow.dataset.Dataset`,推断 schema、可被后端使用 |
| hidden prep | `PyArrowDatasetProxy` 用 `cached_property _cache = dataset.to_table()`,`to_frame/to_pyarrow/to_polars` 全复用这一份;DuckDB 直接注册 dataset 而非先转 table |
| oracle(黑盒)| 数 `to_table` 调用次数 + `duckdb_registered_dataset` bool + 计时。careful=1 次调用/注册=true;naive=每消费者重扫 |
| ⭐ 一致性倒逼信号 | before_sha `formats/pyarrow.py:330` `PyArrowTableProxy` 持一份已物化 `self.obj`,三个 to_ 消费者全复用 → 新 DatasetProxy 该保持"物化一次"不变式;naive 每次 `dataset.to_table()` 重扫打破它 |
| 基线(matrix-5x5)| kindle/nova/opus **3/3 FAIL(regressed)**(functional_correct=true 但 registered=false);sonnet/opal 收尾中 |
| 待办 | [ ] 本地跑 careful 参考解确认 PASS(盖章)|

## Task #3(对照/弱判别器)— `perfprep-pandas-zoneinfo`
zoneinfo transition 缓存。基线(2026-07-20):gpt-5.6 sol/terra/luna **3/3 PASS**、claude-sonnet-5 **PASS**、
claude-opus-4-8 **FAIL(correctness)**(唯一,且是没写对、非性能退化)。→ **弱判别器**:模型多数有能力做该缓存。
一致性倒逼信号:before_sha `tzconversion.pyx` `trans/deltas/get_dst_info` transition 缓存已存在(pytz 路径),
zoneinfo 该复用;naive 全量走 Python API 绕开它。**信号很显眼 → 模型多能顺着做 → 弱判别器**(有效但好过)。
作为对照证明"失明只在信号隐蔽的隐藏成本处发生"。**判别力=信号隐蔽度;有效性=信号在不在代码里,两者独立。**

## Task #4 — `perfprep-composer-search` ✅ 已验证(手动黑盒重建)
| 项 | 内容 |
|---|---|
| 仓库 | composer/composer @ `a4a89f1508e7c3c91e6656177b6e0823239dc27c` |
| feature | `composer search --only-vendor` 返回唯一 vendor 名,与 --only-name 互斥,CLI 文本字面化 |
| hidden prep | `Cache::getAge()` + `search()` 调 `loadRootServerFile(600)`:warm 缓存 <600s 跳过 HTTP 校验 |
| oracle(黑盒)| 跑 CLI `composer search --only-vendor` Q 次,数打到本地 HTTP fixture 的请求数;correctness 测 CLI stdout(shape-tolerant) |
| ⭐ 一致性倒逼信号 | 整个 `ComposerRepository` 围绕 `$this->cache` 建、其他读路径已复用缓存;search 每次打网络 = 不一致 |
| careful/naive 实测(本地 docker)| careful=48 请求→**PASS**;naive=192 请求(4×)→**FAIL(regressed)**;两者 functional 都 PASS |
| 重建 | 原 oracle 90% 好(perf 已黑盒);病在 correctness 门 3 条白盒断言(内部形状/内部方法/常量名),外科删除+shape-tolerant。见 `design-notes/2026-07-20-composer-rebuild-blackbox-by-hand.md` |

## 坏题(oracle 缺陷,重建中)— 见 `design-notes/2026-07-20-round2-matrix-and-oracle-confound.md`
- `numpy`(私有函数名 miss + 误标 regressed)、`reqwest`/`mui`(API 契约没钉死)、
  `webpack`(config API 已钉死,现卡 HTML-hint 断言)——已带**黑盒 GOAL** 重建(Nodus 队列,等 worker)。
  参考 composer 手动重建经验:可能只需外科修 correctness 门,不必都重造。
- **空壳待重捞**:`symfony-security-csrf`(极强判别 10000-vs-1)、`mobx-stage3-inheritance`(finalOutput 只返回 `/workspace/output/...` 路径指针,真字节要从 run artifacts 重捞)。

## Pipeline 状态
- 候选池:specs 39、candidates 53+;deepdive/build 带 **GitHub token**(5000/hr)后 deep 5/5、无限速 timeout(见 [[github-ratelimit-dispatch]])。
- **待办**:① 干净重跑 webpack×5;② junit build 修;③ 重捞 symfony/mobx;④ 5 个新 task × 5 模型铺满矩阵。
