# JIT Research Coach

[English](README.md) · [查看示例](examples/riscv-gpu-demo/) · [技能说明](skills/jit-research-coach/SKILL.md) · [MIT 许可](LICENSE)

**把一个大课题拆成今天能完成、能验收的一两件事。** 这个中英双语 Agent Skill 面向需要兼顾课程与科研、工程项目的大学生和初入科研的同学。接下任务前，先估算时间够不够。动手时，只学下一步用得上的知识。换个对话，也能从上次停下的地方继续。

## 90 分钟能做什么

> **你**　我有两周时间，每周能挤出 6 小时。要把 RISC-V 向量加法的执行轨迹和四通道模拟器的结果做个对比。我会 Python，该从哪儿开始？
>
> **教练**　预留 35% 的缓冲后，你有 7.8 小时可用。做完全部内容估计要 10 小时。如果先去掉性能测试，用 7 小时验证结果是否正确，再交一份带注释的执行轨迹，可以吗？
>
> **你，下次打开项目时**　今天只有一个半小时，继续吧。
>
> **教练**　今天按 58 分钟安排。先用 4 分钟回忆一下，四个通道处理六个元素，第二轮应该由哪些通道写入？
>
> **你**　通道 0 和 1，其他通道被掩码屏蔽了。
>
> **教练**　对。用 20 分钟写出两轮预期的掩码，再用 30 分钟逐一核对执行轨迹。留下两行记录和比对结果。卡住的话，可以搜“SIMT 活跃线程掩码 示例”的短视频。最后留 4 分钟记下进展。

考试周只需说出实际能用的时间。教练会缩小或顺延任务，明天不用加倍补进度。中英文都可以，比如“I only have 1.5 hours today, let's continue.”

## 工作流程

```mermaid
flowchart TD
    A["目标、截止日期、每周可用时间"] --> B["梳理前置知识，估算差距"]
    B --> C{"扣除缓冲后能完成吗？"}
    C -->|不能| D["缩小范围或调整截止日期"]
    D --> B
    C -->|能| E["读取进度，复习到期知识点"]
    E --> F["选择一两个可验收的目标及学习资料"]
    F --> G["记录成果，更新两张图"]
    G -->|下次继续| E
    G -->|课业变化| B
```

- **按需学习。** 从要交付的成果倒推所需知识。基础节点 `foundation` 需要能展示自己确实理解了。黑盒节点 `blackbox` 先掌握输入、输出和常见出错情形，如果内部原理成了障碍，再深入学习。
- **选择资料。** 先找视频，其次是帖子、博客或官方文档，最后是书籍或手册中的具体章节。如果东拼西凑更费时间，就改用系统学习。
- **主动回忆。** 有到期复习任务时，先做 3–5 分钟的小测。教练会把复习结果、完成凭据和下一步安排保存在项目工作区。

## 安装

客户端需支持 Agent Skills，能运行 **Python 3.9+** 并写入项目目录。Python 命令行工具只用标准库。以下安装方式任选一种。如果命令里还有占位符，请换成仓库所有者的 GitHub 用户名或组织名。

### Skills CLI

使用 Node.js 22.20 或更高版本，在项目目录运行以下命令，按提示选择客户端。

```sh
npx skills add zhouyou12343/jit-research-coach
```

### Codex

把以下请求粘贴到 Codex 对话框。

```text
$skill-installer Install https://github.com/zhouyou12343/jit-research-coach/tree/main/skills/jit-research-coach
```

### 手动复制

在项目根目录打开 POSIX shell，把 `src` 指向本地克隆的技能目录。设置好变量后，只运行对应客户端的那一行。也可使用源目录的绝对路径，为整个技能目录创建符号链接。

```sh
src="../jit-research-coach/skills/jit-research-coach"
mkdir -p .agents/skills && cp -R "$src" .agents/skills/  # Codex
mkdir -p .claude/skills && cp -R "$src" .claude/skills/  # Claude Code
mkdir -p .cursor/skills && cp -R "$src" .cursor/skills/  # Cursor
```

在项目里新建对话，请智能体使用 `jit-research-coach`，告诉它项目目标、截止日期、每周可用时间和已有基础。下次在同一项目目录中就能继续。

## 示例预览与架构

可以直接查看 **2026-12-14** 的 [RISC-V / GPU 示例](examples/riscv-gpu-demo/)。示例用四通道的 GPU 风格模拟器对照向量加法的执行轨迹，全程无需实体硬件。

| 项目文件 | 用途 |
| --- | --- |
| [`.jit-coach/learning-state.json`](examples/riscv-gpu-demo/.jit-coach/learning-state.json) | 保存任务估时、依赖关系、资料、进度和复习记录，两张图均以它为准 |
| [`.jit-coach/roadmap.md`](examples/riscv-gpu-demo/.jit-coach/roadmap.md) | 在 GitHub 上查看进度概览和 Mermaid 前置依赖图 |
| [`.jit-coach/knowledge-tree.html`](examples/riscv-gpu-demo/.jit-coach/knowledge-tree.html) | 下载到本地打开，可缩放和折叠分支。Markmap 从 jsDelivr 加载，离线时可查看大纲 |

[技能说明](skills/jit-research-coach/SKILL.md)依据[可行性与节奏指南](skills/jit-research-coach/references/feasibility-and-pacing.md)和[资料选择与复习指南](skills/jit-research-coach/references/resource-and-review.md)引导对话。[命令行工具](skills/jit-research-coach/scripts/learning_ops.py)负责更新[结构化状态](skills/jit-research-coach/assets/state.schema.json)。每次学习结束，教练都会校验状态并重新生成两张图。建议将 `.jit-coach/` 加入自己项目的 `.gitignore`，避免把个人笔记提交到仓库。

## 命令行参考

在本仓库根目录打开 POSIX shell，试着创建一个小工作区。

```sh
ops=skills/jit-research-coach/scripts/learning_ops.py
python3 "$ops" init --workspace study --goal "核对最后两个元素对应的通道掩码" --deadline 2030-03-18 --weekly-hours 6
python3 "$ops" upsert-node --workspace study --id mask --title "预测活跃通道" \
  --kind foundation --est-hours 1 --quiz-json '["只剩两个元素时，哪些通道应该写入？"]'
python3 "$ops" audit --workspace study
python3 "$ops" validate --workspace study
python3 "$ops" render-tree --workspace study
```

每个命令都必须指定 `--workspace DIR`。除 `validate` 外，均可使用 `--as-of YYYY-MM-DD` 指定日期，默认取本地当天。成功时，标准输出为 JSON。失败时，错误信息写入标准错误流，退出码非零。

| 命令 | 参数和行为 |
| --- | --- |
| `init` | `--goal TEXT --deadline YYYY-MM-DD --weekly-hours H [--buffer-ratio R]` 创建工作区，已有状态不会被覆盖。缓冲比例可设为 0.30 至 0.40，默认为 0.35。 |
| `replan` | 可调整 `--goal`、`--deadline`、`--weekly-hours`、`--buffer-ratio` 中的一项或多项，保留已有节点和复习记录。 |
| `upsert-node` | `--id ID --title TEXT --kind KIND --est-hours H` 新建或更新一个 `foundation` 或 `blackbox` 节点。未完成的任务填写预计剩余工时。 |
| `audit` | 比较剩余任务的预计工时和有效可用时间。查看 `cut_hours` 或 `extension_days`，了解需削减多少小时或延期多少天。 |
| `due-reviews` | 按紧急程度列出到期和逾期的节点，附带复习问题和当前间隔索引。 |
| `record-review` | `--node-id ID --result pass` 推进复习间隔。用 `--result fail` 将下次复习安排在一天后。 |
| `validate` | 检查结构、字段取值、失效引用和循环依赖。 |
| `render-tree` | 根据同一份状态重新生成 Mermaid 路线图和 Markmap HTML。 |

节点 ID 格式为 `[A-Za-z0-9][A-Za-z0-9_-]*`。更新时，`upsert-node` 会保留省略的可选字段。

- `--parent ID` 指定分组的父节点，`--depends-on id1,id2` 指定前置节点。先创建被引用的节点，两类关系合在一起也不能成环。传入空字符串可清除对应关系。
- `--status` 可选 `locked`、`todo`（默认）、`in_progress` 或 `mastered`。用 `--notes TEXT` 记录成果、阻碍和下一步。如果暂时把某项工作移出当前范围，使用 `--status locked --est-hours 0`，并在备注中说明原因。
- `--resources-json` 和 `--quiz-json` 各接收一个由字符串组成的 JSON 数组。

**可行性判断。** 有效小时数等于剩余天数 × 每周可用小时数 ×（1 − 缓冲比例）÷ 7，截止日当天不计入。所有未完成节点都参与估时，包括锁定节点。工时不超预算时为 `FEASIBLE`，超出但不超过预算的 25% 时为 `TIGHT_NEEDS_SCOPE_CUT`，超出更多则为 `HIGH_RISK`。

**复习时间。** 节点标为已掌握时，或尚未安排复习的节点首次通过小测时，间隔从 1 天开始。后续每次通过依次延长到 3、7、14、30 天，最长 30 天。每次间隔均从实际复习日算起。

## 参与贡献

在仓库根目录运行 `python3 -m unittest discover -s tests -v`。设计原则及提交流程见 [CONTRIBUTING.md](CONTRIBUTING.md)。
