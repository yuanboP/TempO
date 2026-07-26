# 晨报 2026-07-26 — Paper 冲刺 AAAI 状态与待决事项

## 昨夜最重要的事:O1 炸弹已拆(干预全量重判)

三个评审 agent(τ-bench/NFR/机制家族综述、AAAI 录用论文综述、对抗性评审×2)返回后,
验证性评审的 **O1 = killer**:干预主结果 7%→57% 是旧 oracle 纪元的数字,而 oracle 修复本身
就把同一 baseline 抬到 53% —— 审稿人一眼就能发现"效应可能全是判分器修复"。

**已解决,零新 agent 跑,只重判现有产物**(42 个 verifier-only micro-task,Modal 上 ~20 分钟):

| 臂 | 波1 | 波2 | 结论 |
|---|---|---|---|
| baseline (terra-med) | 2/13 | 5/13 | 均值 27%,单波方差大 |
| H1 通用质量建议 | 8/13 | 7/13 | 旧纪元"无效"是假象 |
| H2 过程规则 | 6/13 | 6/13 | |
| **H3 cost-envelope** | **10/13** | **9/13** | **两波都是最强臂,均值 73%** |
| Hreuse / Hinted | 9/13 / 7/13 | 单波 | |
| luna: base→H3 | 3/12, 5/12 → 7/13 | | 方向同、幅度小 |

**故事变形**:「唯程序性提示有效」被推翻 → 新叙事「任何显式提及都点火(≈seen-but-discounted
机制的直接推论);程序性 self-oracle 最强且唯一改变轨迹形态(15/15 即刻觉察,轨迹级证据不受纪元影响)」。
这个新故事其实更自洽、更防攻击。论文已按此重写(macros 27%/73%)。

## 昨夜其他落地(两分支均已编译 0 error、引用全解析)

1. **O2 对照组 rot**:ctrl26 上 luna-max rot 38%、gpt5.5-med 44% —— **rot 在不可能记忆的任务上复现**,写进 §3.3 + v2 摘要。清洁子集(7 题非 BURNED)稳健性:各模型偏移 ≤10pp,区间 33–67%。
2. **O3 五处算术错误**全修(P4 维度计数 10+3、funnel 2%、C1 合并+effort-inert 脚注等)。
3. **O7 WSS 权重敏感性**:发现宝藏——w=1(纯功能正确)时 rot 最高的模型排第一、w=0 时垫底,把"度量反转"写成正文一句话论点。
4. **O4**:bootstrap CI(单元半宽 0.12–0.23)入表注;删掉虚假的"reported with intervals"承诺;RQ3 措辞降级为趋势。
5. **O5/O8**:72% 拆成"读了未连接 31%"+"考虑后拒绝/放弃 41%";"never spontaneous"改为可检测口径+审查偏差让步;32 条的抽样框写明。
6. **O10**:first-of 改为"首个 silent-regression 基准";9 条缺失引文全部 web 核验真实 arXiv 号后补入(LiveCodeBench/GSO/FormulaCode/PERFOPT-Bench/NoFunEval/EvalPerf/Failure-as-a-Process/Terminal-Bench/SlopCodeBench)。
7. **O12**:三个 TODO 附录写成真内容(scaffold 混淆、编码协议+E1–E6 病灶+发生率、污染探针协议);roster 表补齐 crystal/jinja/vue 三行真实 P/R/C。
8. 清晰度评审 5 条全用:Table 1 正文引用、7% 撞车消歧、RQ 分段、长句拆分、§6→§7 桥。
9. AAAI 录用论文综述四篇精读(DOMAINEVAL/TableBench/DMT-RoleBench/PENGUIN+RAISE),已用其 RQ1→2→3 弧线。

## 需要你拍板的事(按优先级)

1. **AAAI 格式硬约束:正文 7 页、无附录**(综述确认;溢出进 repo/arXiv)。当前 12 页。
   需要决定:砍到 7 页的取舍方案(我建议:砍 Related Work 逐条对比→压缩为一段;
   案例框和 roster 全进补充材料;保 Table 1 + erosion 图 + F-taxonomy 表)。
2. **标题三选一**(清晰度评审提案):
   a. Correct but Rotten: … Silently Degrade Performance During Ordinary Feature Work(v1 现用近似)
   b. Seen but Not Used: Why Coding Agents Break the Performance Contracts Nobody States(v2 现用近似)
   c. RotCodeBench: Measuring Performance Rot When the Prompt Never Mentions Performance
   我推荐 **b**(机制卖点独家;a 只卖现象,c 太工具向)。
3. **残余风险清单**(评审仍会打的点,需数据/人力):
   - O5:32 条无第二人工编码(κ 缺失)——一天人工可补,32 条不多
   - O6/O9:无开源模型跑 headline set(建议 1 个开源模型 × 13 题 × 2 trial ≈ 26 跑)
   - funnel 图内文字仍是"15 headline"需 imagegen 重做(数字 13)
   - luna base 缺 jinja 重判 ×2(不影响结论,可补 2 个 micro-task)
4. **svelte 新 oracle 全灭所有臂**(重判中 8/8 全 REG 含旧 PASS)——臂间对比是常数不影响 O1,
   但建议按 E3 口径复查 svelte oracle 是否修过头。

## 花费与资源
- Modal:仅 regrade-o1(42 个 verifier-only,分钟级)+ 检索 agent 若干,远低于 $100 预算
- nodus:昨夜未新开;OAuth/键位约束未触碰
- jobs/ 在外置 SSD,产物完整(重判全部基于已有 artifacts)

## 文件坐标
- 两分支:`paper/aaai/main.tex`(Correct but Rotten)、`paper/aaai-v2-mechanism/main.tex`(Seen but Not Used)
- 重判数据:`data/o1_wave_verdicts.json`(逐波逐题)、`data/o1_final_ladder.json`
- 评审与综述:`data/paper_survey/`(review_validity.md 最重要,12 条按危险度排序)
- commit:`d6a587c`
