# 提交前清单 — RotCodeBench / AAAI-27

## 0. 先决问题(必须先答)
- [ ] **摘要 2026-07-21 是否提交过?** 没有的话,AAAI-27 这轮投不了(正文 7/28、补充材料 7/31)。
- [ ] **Table 1 缺的两格补不补?** 见 `data/table_final_standard_PROPOSED.json`。补上则腐化下限 41%→37%、最佳单元变成 Claude Fable 5 xhigh 0.85。不补也已在图注里如实披露。
- [ ] **投哪个分支?** 建议 `paper/aaai-v3-7page/`(估算 6.96 页,7 页限内)。
- [ ] **机制章用哪版框架?** v3 = 重建后 n=18 / 78% / κ=0.73;v4 = 保留 n=26 / 77% / κ=0.54。我倾向 v3(纪元干净),但这是编辑判断。
- [ ] **标题?** 建议 v2 那条:*Seen but Not Used: Coding Agents Read the Cost Contracts They Go On to Break*。

## 1. 每次改数字后必跑的三个守卫
```bash
python3 scripts/verify_paper_numbers.py            # Table 1 每格 vs 规范数据
uv run --with pypdf python3 scripts/check_paper_vs_data.py   # 11 项 headline 数字:从数据源重算 + 确认 PDF 里写了
python3 scripts/check_branch_consistency.py        # 四个分支共享数字不许分叉
python3 scripts/page_budget.py                     # AAAI 双栏页数估算
```
四个脚本目前全绿。

## 2. 排版(拿到 aaai27.sty 之后)
- [ ] 把 `aaai27.sty` / `aaai27.bst` 放进分支目录,`\ifaaai` 会自动切换
- [ ] `\bibliographystyle{plainnat}` → `aaai27`
- [ ] 确认正文 ≤7 页、参考文献只占第 8–9 页
- [ ] 确认所有浮动在双栏下不溢出(尤其 Table 1 的 9 列与色阶单元)
- [ ] 移除 `\todo` 宏定义(已无使用处)与日期

## 3. 匿名与合规
- [ ] 论文已全部实名(8 个模型 + 三家 provider)——确认与 provider 协议不冲突
- [ ] 提交版去掉致谢与任何可识别作者的链接;仓库用匿名镜像
- [ ] 填写并单独上传 Reproducibility Checklist(草稿 `paper/REPRODUCIBILITY-CHECKLIST.md`)
- [ ] 生成式 AI 使用声明(camera-ready 阶段)

## 4. 数据与代码发布(7/31 前,不能写「录用后开源」)
- [ ] 39 个容器化任务(13 headline + 15 second wave + 11 control)+ oracle + 双参考补丁
- [ ] 全部 trial 轨迹、最终 workspace、逐条判定与其 oracle 输出
- [ ] 脚本:挖矿 / build / 重判 / 打分 / 统计 / 四个守卫
- [ ] 两份独立编码表(`data/second_coding_{A,B}.json`)与 `f_taxonomy_repaired.json`
- [ ] 研究用途许可;每题附上游仓库、parent commit、merged fix

## 5. 已知剩余弱点(诚实清单,写在 Limitations 里)
- 机制分析与干预只在**一个基座模型**上做
- 无开源权重模型的 headline 数据(补 26 个 trial 即可修掉两条质疑)
- 第二次编码是另一个语言模型,不是人类
- 逐档位排序在噪声底内(0–3 题),论文已声明不予解读
- 三个 GPT-5.6 变体评测时是 private preview,端点未必可复现

## 6. 一晚的改动量
105 个提交。六轮对抗性评审(validity / clarity / round2–6),每轮的完整记录在 `data/paper_survey/`。
累计修正 30+ 处数字或自相矛盾,其中约一半是我自己在优化过程中引入的——所以才有了上面那四个守卫脚本。
