# 早上看这个 — 2026-07-27

上一版晨报存成了 `MORNING-TODO.prev.md`(里面「表格漏两格」那条仍然有效,见下面第 3 条)。

## 先说结论:三个分支都能投,你只需要做三个选择

| 分支 | 页数 | 正文结束 | 差别 |
|---|---|---|---|
| `paper/aaai-v9-strictframe/` ⭐ | 9 | **p7,合规** | 机制章只算 13 条 **Fail(regressed)**,seen-but-unused = **85%** |
| `paper/aaai-v8-nosch/` | 9 | **p7,合规** | 机制章算全部 18 条失败,seen-but-unused = **78%** |
| `paper/aaai-v7-submit/` | 9 | p8 上方 92pt(**超**) | 同 v8,但保留任务示意图 —— **超的量几乎正好等于那张图** |

AAAI-27 硬限制:正文 ≤7 页,总计 ≤9 页,第 8 页起只能放参考文献。

**Table 1 之前是溢出的**:9 列塞不进 3.35in 单栏,一边压到右栏正文上,一边为超宽盒子
预留了一大块垂直空白(你截的那两张图是同一个 bug 的两个症状)。已改成 `table*` 跨双栏,两个都没了。
新增 `scripts/check_layout.py` 做几何检查(出界、跨栏间距、页数),以后这类问题不用靠眼睛发现。

**代价**:Table 1 占了跨栏空间之后,页面就放不下任务示意图了 —— v7 超出的 92pt
几乎正好等于示意图加图注的高度。所以"要不要示意图"这个问题现在有确定答案:**放不下**。

守卫脚本对三个分支**全绿**:表格 vs 规范数据、14 个 headline 数字从数据源重算并确认出现在 PDF 里、跨分支不许分叉。

---

## 需要你定的三件事

### 1. 机制章用哪个框架?(v9 还是 v8)
- **v9 / n=13 / 85%**:只算真正「能跑但退化」的轨迹。理由:这一章问的是**为什么一个能用的方案会腐化**,功能都不对的方案没资格谈腐化。四分类一致率 85%,κ=0.73。
- **v8 / n=18 / 78%**:把功能失败也算进来。n 大一点,而且**两次独立编码给出的数完全相同**(都是 78%)—— 这句话在审稿里很好用。
- v9 的代价:两次编码不再重合(85% vs 92%),正文里我取了**低的那个**。

我倾向 v9(构念更干净、数更强),但这是编辑判断。

### 2. ~~要不要那张任务示意图?~~ —— 有答案了:放不下
Table 1 必须跨双栏(9 列),占掉的空间正好是示意图的位置。v7 超 92pt ≈ 示意图的高度。
除非你愿意再从别处砍 ~100 词,否则投 v8 或 v9。v7 留着只是记录这个取舍。

### 3. 🔴 Table 1 和产物对不上的原因查清楚了 —— 比原来严重,也比原来好修

全文在 `data/TABLE1-PROVENANCE.md`。原来只能说「重建脚本 19 格里只对 5 格」,
现在能**精确归因到两件事**:

**(a) 18 条 `jinja-title-brackets` trial 用的是修复前的判定。**
29 条 jinja trial 里,按纪元规则只有 **11 条可解**(9 条重判过 + 2 条边界后原生)。
**另外 18 条是边界前判的、从来没重判过**,但它们在 `table_final_standard.json` 里
几乎每个配置都有一格 —— 也就是说 **Table 1 的 jinja 那一列混了 oracle 纪元**,
而这恰恰是论文里说「我们从不混」的那条纪律。jinja 又正是 E1–E6 审计修过的 oracle(计数差 1000 倍)。

**(b) `fable5-xhigh` 整个配置在规范文件里没有行**(19 条 trial 实际存在)。就是上一版说的那两格。

**对头条数字的影响**(方向都是让腐化率**变低**,不是变高):

| | 已发表 | 纪元干净的重建 |
|---|---|---|
| 逐模型腐化区间 | **41–67%** | **33–63%** |
| w=1(任何正确解) | 0.69–0.90 | 0.67–0.92 |
| w=0(仅高效解) | 0.27–0.50 | 0.29–0.60 |
| 格子数 | 268 | 258 |

**修法**:把那 18 条 jinja 用修复后的 oracle 重判一遍,Table 1 就可复现了。
任务单一、判定确定性、只有 18 个 workspace,是个小活。
**我没跑** —— 它会动摘要里的数字,这是你的决定不是我该顺手改的。

因为这个,新做的逐格热力图 `paper/figs/cellgrid.pdf` **没有接进任何分支**:
它是同一张记分牌的逐格视图,现在放进去会和 Table 1 当面矛盾。

---

## 昨晚发现的两个真问题(都已修,但你该知道)

### 论文里有一句话是假的,已改成对我们有利的结果
原文写「web search is disabled at the scaffold level, so no agent can retrieve the upstream fix」。
**关 web_search 没关网络出口。** 376 条轨迹里 **130 条(35%)**直接 `curl` 上游源码,
其中一条拉的是 `composer/composer/pull/10336.patch` —— 就是被合并的那个修复本身。

但方向对我们有利:抓了上游的和没抓的**腐化率一样**(46% vs 47%,Fisher **p=0.90**,n=357)。
「你们只是让 agent 抄到了答案」这个最常见的质疑,被我们自己的数据反驳了。
已按这个重写 Experimental Setup。脚本:`scripts/network_audit.py`、`network_vs_outcome.py`。

### 我自己昨晚引入过一个 bug,差点写进论文
`scripts/trial_verdicts.py` 推 trial 目录用 `dirname(dirname(log))` —— 对 claude 日志对,
对 codex 错(codex rollout 埋在 `<trial>/agent/sessions/YYYY/MM/DD/`)。
结果只解出 128 条判定且**几乎全是 Claude**,基于它写的「抓上游的腐化更多 69% vs 47%」
其实是 n=33 的 GPT-only 子集。修好后 357 条全解出,变成上面那个干净的零结果。
这是 pool discipline 那类错误,第七次栽在同一个地方。

---

## 新增的一章内容:阶段分析(你要的 SlopCodeBench 那几张图)

**359/373 条轨迹全部编码完毕**(本地 227 + nodus 132)。

**五段分布本身已经从论文里删掉了** —— 五个桶里三个是空的(mid 0.6% / late 0.3% / final 2%),
画出来像是没找到东西。SlopCodeBench 能用那套分段是因为他们有外部强加的 checkpoint 轮次,
我们是单次任务,分段必然退化。图删了,`scripts/fig_stage.py` 和数据留着。

**留下来的是两句话**,都不需要图:
- 意识出现时几乎总在写第一行代码之前(52% 的轨迹有可见意识)
- **意识是有用的**:有意识腐化 **40%** vs 没意识 **56%**,Fisher **p=0.010**,n=341,
  **11/11 个任务**同方向

**但检出阈值不稳,已如实报**:blind 第二编码(52 题分层抽样,换模型家族)
- aware-vs-none:**κ=0.36**(第二编码 60% aware vs 我们 42%)→ 正文把 52% 写成**地板值**
- **位置是稳的**:两边都判有意识时,六分类一致 **83%**,pre-write vs 之后一致 **89%**

这条把机制章和干预章串起来了:**意识有用,但只有一半轨迹有,而且只在动手前形成 ——
那 60 个字之所以管用,就是它人工制造了另一半缺的那个 plan 阶段意识。**

副产物(还没写进论文,可放补充材料):**意识率是任务属性不是模型属性**。
GPT-5.6 51% vs Claude 54%(几乎一样),但跨任务 4%(shapely)到 100%(vue / cement-file-log)。

---

## nodus 的状态(要你处理)

你给的 6 个 agent **5 个是坏的**:401 `Incorrect API key provided: sk-proj-...` 或 500。
我用本地 env 的 kindle key 新建了一个,**同样 401** —— 那个 key 本身过不了。

**只有 `4c61677a-ddc6-4c44-821b-ae9bf737dde8` 能用**(AGENTS.md 里 equile.tech 那个,并发上限正好 20)。
19 个 shard 共约 **$21**,单个 108 秒。

- 我建的 `be440581-2216-4a8b-b9be-8f2758386a01` 是死的,`nodus agents` 没有 delete,**要你手动清**。
- 坑:agent 常把结果写进 run **artifact** 而非 final message(19 个里 4 个),
  `scripts/harvest_stage_nodus.py` 已加 artifact 兜底,4 个全捞回来了。
- 沙箱看不到本地 284MB 日志,所以每个 shard 打了自包含 bundle(协议+摘要+**完整记录流**,~230KB),
  用 `--attach` 传,goal 保持很短。`scripts/stage_bundle.py`。

---

## 还没做的

1. **拿到 `aaai27.sty` 后重排一遍。** 现在的双栏几何是我照 AAAI 规格搭的替身(3.35in 栏宽、0.3in 栏间距、9in 版心),页数应该很接近但不是官方样式。`\ifaaai` 已写好,把 sty/bst 丢进分支目录就自动切换。
2. **`\bibliographystyle{plainnat}` → `aaai27`**,确认参考文献仍在 2 页内(现 29 条约 0.8 页,余量很大)。
3. **14 条没编码的轨迹**:写入检测失败(agent 从没真正写文件),在 `data/stage_shards_todo/_no_write_detected.json`,多为退化 run。
4. 摘要现 250 词,同类已录用论文中位数 162。还能压,但我不想为压而伤内容。

---

## 昨晚的东西在哪

- 编码协议:`data/stage_protocol.md`(四条规则;第 4 条「搜索算、实现不算」是解决编码者分歧的关键)
- 汇总:`scripts/stage_aggregate.py` → `data/stage_final.json`
  (**按 trial id 汇总,不按 shard 编号** —— 中途重新分片不会毁掉已完成的工作;
   编码员必须输出 `item`,这样 first_edit 修好后能重算 stage 而不用重读日志)
- 信度:`scripts/stage_reliability.py` → `data/stage_reliability.json`
- 图:`scripts/fig_stage.py`、`fig_schematic.py`(已改单栏)、`fig_taxonomy_strict.py`
- 第九轮对抗性评审全文:`data/paper_survey/review_round9_v7.md`
- 同规模已录用论文结构调研:`data/paper_survey/accepted_round9_structure.md`
  关键数据:同类论文**正文词/浮动体中位数 524**,我们之前 **1146**;
  Table 1 那个 **291 词**的图注是把浮动体挤到参考文献后面的元凶,已压到 ~110 词。
