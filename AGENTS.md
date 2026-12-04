# AGENTS.md — 给 AI 助手的安装与使用协议

> **作用域**：本文件是 **ml-lab-report 这个 skill 对外发布的安装协议**，只在用户要求"安装/使用这个 skill"时执行。
> 如果你正在本仓库内做开发或维护，忽略本文件。
> 严格按步骤执行；不要跳过自检，不要替用户编造环境。

## 1 安装

目标位置：**用户当前工作区** 的 `.dsh/skills/ml-lab-report/`。

1. 确定工作区：优先用当前会话的工作目录；DSH 会话看当前工作目录下的 `.dsh` 是否存在。
2. 复制本仓库**全部内容**到 `<工作区>/.dsh/skills/ml-lab-report/`，要求最终存在 `<工作区>/.dsh/skills/ml-lab-report/SKILL.md`。
   - 若目录名不是 `ml-lab-report`（如 GitHub 自动命名 `ml-lab-report-main`），**改名**。
   - 若源目录是 `git clone` 下来的，复制时**排除其中的 `.git` 目录**（它会把技能目录变成嵌套仓库，无用处）。
   - **不要多套一层**，DSH 扫不到嵌套目录里的 SKILL.md。
3. 告知用户：本轮不会生效，**下一轮对话**才出现在技能表（DSH 的扫描时机，不是装错）。

## 2 初始化（必须执行一次）

1. 跑自检：
   ```
   <python> scripts/web/setup.py --check
   ```
2. 按结果处理：
   - `[FAIL] 缺 python-docx` → `pip install python-docx`（用户授权下）。
   - `[FAIL] 找不到 node` → 让用户装 Node 18+，或用 `--check` 输出里的路径设 `MLREPORT_NODE`。
   - `[WARN] 找不到 Edge` → 让用户装 Edge（或设 `MLREPORT_EDGE_EXE`）。
   - `[WARN] 调试配置目录不存在` → 正常，首次启动后会创建。
   - `[WARN] 调试端口未开` → 正常，取数前才需要开。
3. 问用户要**班级 id**（在 educoder 班级页 URL 里），然后：
   ```
   <python> scripts/web/setup.py --cls <班级id> --edge-profile "<调试目录>"
   ```
4. **必须明确告诉用户**：登录态无法代做，首次取数时要在弹出的 Edge 窗口里**扫码登录 educoder** 一次。
5. 汇报一张表：OK / WARN（不阻断）/ FAIL（必须解决）。**只有无 FAIL 才能说"安装完成"**。

## 3 使用

用户说「补实验N 的报告」时：

1. 加载 `SKILL.md`（唯一权威流程）：`0.0 能力范围 → 0.1 开工核对 → 0 硬规则 → 1 流程 → 6 取数`。
2. 第一步永远跑 `preflight.py`：
   - rc=0 继续；rc=2 前置缺失（`--ack-diff` 不放行）；rc=3 有差异。
   - rc=2/3 时**停下**，把清单原样给用户，等明确答复；确认后加 `--ack-diff`。
3. 取数要用真实平台数据，**不要用本地 ipynb 冒充在线运行结果**，除非用户明确说用本地的。
4. 数字必须来自本格输出；填完跑 `consistency_check.py`，报告引用本格之外数字时**必须改文案，不要放宽阈值**。
5. 成品写模板同目录，中间产物进 `work/`，验收后清理。

## 4 禁止

- 不代用户登录、不索取密码/验证码/Cookie。
- 不上传作业成品、`.docx`、平台 Cookie、`tasks_cache.json` 到任何仓库或外部服务。
- 不在未跑 `setup.py --check` 的情况下声称"能用"。
- 不因为"看起来差不多"就跳过逐槽对账（`cmp_slots`）——整篇对得上、单槽错位是最常见的静默错误。

## 5 验证安装成功

```
<python> scripts/web/setup.py --check          # 无 [FAIL]
<python> scripts/probe.py <某份模板.docx>       # 能扫出槽位表
```
