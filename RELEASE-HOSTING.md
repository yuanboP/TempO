# 匿名托管 — 执行清单

AAAI-27 双盲。正文 7/28,**补充材料与代码 7/31**。
关键约束(CFP 原文):材料必须**在投稿时就存在**,审稿人被明确要求
假定「录用后开源」的东西**永远不会出现**——所以「upon acceptance」等于零分。

产物已构建完毕,`python3 scripts/build_release.py` 可复跑:

| 包 | 内容 | 体积 |
|---|---|---|
| `release/` | 44 个任务 + 113 个脚本 + 18 份数据 + README + LICENSE + 校验清单 | **2.7 MB** |
| `release_trajectories.tar.gz` | 记分池与 r3 的 agent 日志、判定输出、trial 配置 | 见构建输出 |

两个包都过了同一套检查:无凭据、无作者身份、无本机路径、无 git 历史。
`release/MANIFEST.sha256` 有 601 个文件的逐个校验和。

---

## 1. 代码与任务 → anonymous.4open.science

社区标准做法,匿名镜像一个 GitHub 私有仓库,审稿期内有效。

```bash
# 新建一个空的私有 GitHub 仓库,不要用你平时的账号命名习惯
cd release
git init && git add -A
git -c user.name=Anonymous -c user.email=anonymous@example.invalid \
    commit -m "RotCodeBench artifacts"
git remote add origin git@github.com:<新账号>/rotcodebench-artifacts.git
git push -u origin main
```

然后到 <https://anonymous.4open.science> 提交该仓库,拿到形如
`https://anonymous.4open.science/r/rotcodebench-XXXX` 的匿名链接。

⚠ **两个坑**
- **提交者本人的 commit 身份会泄露**。上面的 `git -c user.name/email` 是必需的,
  不能只靠 `--author`。
- 仓库**不要**从当前工作树 `git clone` 出来——现有历史里每个 commit 都带真实身份。
  `release/` 是干净新建的,直接在里面 `git init`。

## 2. 轨迹 → Zenodo(匿名评审链接)

`release_trajectories.tar.gz` 太大,4open.science 放不下。

Zenodo 支持 **Restricted access + 评审用共享链接**:上传后在 Access 里选
Restricted,生成 secret link 放进论文。DOI 在投稿时就已存在,满足「材料必须已存在」。

上传时注意:
- Creators 填 **Anonymous**,不要填机构
- Description 里不要出现任何能反查的项目名或 URL
- 选 **Restricted**,不要选 Embargoed(embargo 会显示解禁日期,可能暗示录用时间)

替代方案:HuggingFace datasets 建**私有** repo + 只读 token。
⚠ 但 HF 有历史教训——本项目 `AGENTS.md` 明确规定密钥绝不能进任何会同步到 HF 的文件。
打包脚本已做脱敏,但 HF 是公开索引的,一旦误传无法撤回,优先选 Zenodo。

## 3. 论文里怎么写

两个链接直接放在**第一页摘要下方**,这是 8 篇同规模已录用论文的统一做法
(`data/paper_survey/accepted_round9_structure.md`:0/8 有正文级 reproducibility 段落,
全部用页首 URL 块代替):

```latex
\begin{center}\small
Code and tasks: \url{https://anonymous.4open.science/r/rotcodebench-XXXX}\\
Trajectories: \url{https://doi.org/10.5281/zenodo.XXXXXXX}
\end{center}
```

## 4. 上传前最后一遍

```bash
python3 scripts/build_release.py          # 重建 + 自检,必须打印 clean
shasum -a 256 release_trajectories.tar.gz # 记下来,和 Zenodo 上的对
```

## 5. 已知的取舍(如实记录)

- **不含 final workspace**。它们是 179 GB(轨迹只有 3.6 GB)。每条 trial 的最终代码
  可以从任务的 parent commit 加该 trial 的 diff 重建,判定则可从随附的 verifier 输出直接复核。
  若审稿人要求,可再单独提供。
- **不含 dispatch 脚本**(`scripts/dispatch_*.py`)。它们含有本机路径与凭据注入逻辑,
  与复现无关——复现走 `harbor run --config`,任务包里已带全部所需。
- **`tasks/` 只放论文描述的 44 个**。工作树里另有约 160 个实验/暂存变体
  (`-h10x` 探针、废弃构建),放出去只会让人去评没有任何结论依赖的任务。
