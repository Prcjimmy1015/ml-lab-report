---
name: ml-lab-report
description: 补全或重建长沙工业学院《机器学习》实验（训）报告（形如 `机器学习_实验N_实验报告.docx`，正文在一个表格单元格里、按【结果分析】留空槽位）时加载。流程：probe 扫槽位 → 从 educoder 在线实跑取代码与运行结果（CDP 进 iframe，Jupyter.notebook.toJSON 落盘；图表走 base64、网格走 html2png）→ 写「分析文案」计划文件 → fill 断言填充 → verify 与逐槽对账 → 成品写模板同目录、清理 work。用户说"补实验报告""写结果分析""填槽位""自动填充代码""验收报告""实验3/实验4"时触发。
---

# 机器学习实验报告工作流

**技能目录**：`D:\Skill\.dsh\skills\ml-lab-report\`，脚本在 `scripts\`。
**数据现状**（2026-12 实测，参考件在 `test\` 根）：实验1 601 段 / 38 槽 / 14 图 / 35 页，实验2 701 / 33 / 9 / 34，实验3 1455 / 59 / 21 / 67；每槽 316 / 315 / 208 字。三者都可作 `--ref`。

**运行环境（本机实测值；换机跑 `python scripts\web\setup.py` 自动探测并写 `config.json`）**：

| 用途 | 值 | 换机覆盖 |
|---|---|---|
| Python（须装 python-docx） | `C:\Users\jimmy\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe` | 换一个装了 docx 的解释器跑 |
| Node（CDP / html2png） | `D:\DeepSeek Harness\resources\runtime\primary-runtime\dependencies\node\bin\node.exe` | `config.json` 的 `node` / `MLREPORT_NODE` / `ML_NODE` / PATH |
| Edge 调试配置 | `E:\edgeprof-ml-report`（已登录 educoder，勿删；关闭与清理见 6 节） | `MLREPORT_EDGE_PROFILE` 或 `config.json` |
| 调试端口 | `9222` | `MLREPORT_EDGE_PORT` |
| 平台入口 | `https://www.educoder.net/classrooms/o25xc8tl/common_homework` | `MLREPORT_CLS` 或 `config.json` 的 `edu_cls` |
| 覆盖变量 | `ML_PYTHON` / `ML_NODE`（build.ps1 与 cdp 脚本都认） | 优先级：环境变量 > config.json > 自动探测 > 内置默认值 |

**分享/换机**：整个目录即完整技能，复制到 `<工作区>\.dsh\skills\ml-lab-report\`（不能嵌套）后跑 `setup.py`；分发不带 `config.json`、登录态、`tasks_cache.json`、作业成品。详见同目录 `INSTALL.md`；出包用 `git archive --format=zip --prefix=ml-lab-report/`，发布用 `gh release create`。

**平台实训清单**（2026-12 联网核对，`--name` / `--attempts` 直接照抄）：

| 实验 | 平台名称 | 次数 | `--attempts` |
|---|---|---|---|
| 实验1 | 实验1 Python开发环境与机器学习入门 | 2 | `第1次,第2次` |
| 实验2 | 实验2 数据降维与回归分析 | 2 | `第1次,第2次` |
| 实验3 | 实验3 分类算法综合实验 | 3 | `第1次,第2次,第3次` |
**目录约定（2026-12-03 起，按实际作业布局）**：

```
test/
├─ 机器学习_实验N_实验报告.docx      ← 参考成品（只读，作 --ref）
└─ 实验N/
   ├─ 机器学习_实验N_实验报告_模板.docx  ← 模板
   ├─ 实验N_1.ipynb …                  ← 本地 notebook（仅供参考，不用于取数）
   ├─ data/
   └─ 机器学习_实验N_实验报告.docx      ← 本次成品（写在模板旁）
```

取数一律走平台（本地 ipynb 与线上环境不一致）；成品写回**模板所在目录**。

两个 work 分工：取数产物（`nb_*.json` / `map_*.json` / `plan_*.py` / `pages.txt`）放 `test\work\`；出稿中间件（`code.docx` / `draft.docx` / `blocks/` / `imgs/` / `tables.json`）放 `test\实验N\work\`。交付核对完两个一起删。

命名一律 `机器学习_实验N_实验报告.docx`（与 `_模板.docx` 同目录），核对通过后删除该实验目录下的 `work\`。

## 0.0 能力范围（开工前先对照，超出即问）

**能处理**（下列均已在本仓库真机验证）

| 能力 | 边界 | 实测 |
|---|---|---|
| 报告形态 | 正文在一个表格单元格内，按【程序代码】/【运行结果】/【结果分析】标记分段；封面对照模板不动 | 实验1 38 槽 / 实验2 33 槽 / 实验3 59 槽 |
| 取数 | 头歌平台：作业列表 → 实训 → notebook；支持多册；缓存直连；自动释放环境与关标签 | 7 册、5 次实训 |
| 结果呈现 | 纯文本逐行；DataFrame 走 html2png；matplotlib 图直插，宽 ≤14.7 cm | 表 6/3/8 块、图 14/9/21 张 |
| 文案 | 按槽位真实数字写【结果分析】与实验总结，五要素（结论/自洽/对照/局限/改进） | 38/33/59 条 |
| 验收 | 槽位覆盖、逐槽对账、图尺寸、数字覆盖、内容自洽、Word 页数 | 六项全绿 |
| 修补 | 某格补输出（patch_slots）、某条改文案（fix_analysis），不用整本重排 | 实验3 两格 |
| 清理 | 环境 / 标签 / work / 缓存 四层，各有开关 | 见 8 节 |

**不处理**（遇到必须说明，不要硬做）

- ❌ **流程图**：本 skill 不画流程图（那是 C 语言报告的事）；模板里有「流程图」槽时直接说明不覆盖。
- ❌ **PDF 导出**：未实现；需要时另配工具。
- ❌ 用本地 `.ipynb` 取数：与线上环境不一致，一律走平台。
- ❌ 代做本人操作：扫码登录、验证码、平台授权由用户完成。
- ❌ 封面个性化排版：沿用模板，不改封面。
- ❌ 保证页数/篇幅与旧成品一致：图尺寸与展开度不同，页数会少 20% 左右（内容不缺格）。

**前置条件（缺一项就停下来问）**

1. 模板含三个标记且【结果分析】槽位可数；
2. 有参考成品——槽位映射靠与它的【程序代码】逐字节比对；没有则需人工给 `--pairs`；
3. `E:\edgeprof-ml-report` 已登录过一次（登录态持久）；
4. 平台侧：任务未截止、账号未占满 5 个环境；
5. 解释器有 `python-docx`，`node` 可用（渲染与 CDP 依赖）。

## 0.1 开工前核对（必跑，结论为“需确认”时不得擅自开始）

```powershell
cd <工作区>
# 离线：目录、模板标记、槽位数、参考件一致性、栏目新增、交付物覆盖风险、平台就绪度
python <skill>\scripts\web\preflight.py --root test [--exp 1 --exp 2] [--pdf]

# 联网：核对平台上该实验到底有几次实训（需 Edge 已启动且已登录）
python <skill>\scripts\web\preflight.py --root test --online --expect 2 --expect 2 --expect 3
```

两项专项检查：

- **模板新增栏目**：扫模板里的「一、二、三…」「（一）（二）」式小节，凡不在已知范围（目的/环境/内容/总结/成绩…）内即报「未知栏目」，等于老师加了新章节——本 skill 不会写这类内容，必须问要不要留空。
- **平台任务数变化**：联网读作业列表，按「第N次」去重后与 `--expect` 比对；多出一次实训就报「平台任务数有变化」，需确认是否纳入。

脚本按实验输出三类差异，处理方式固定：

| 类别 | 典型内容 | 处置 |
|---|---|---|
| **缺失** | 缺模板 / 缺参考成品 / 缺标记 / 缺 Edge 配置 / 无缓存 | 报告缺什么，给补齐方式（补文件、登录一次、改用 `--pairs` 手工映射） |
| **新增** | 成品已存在（将覆盖）/ 参考件槽位≠模板 / 要求 PDF / 要求流程图 | 报告并给选项（覆盖 or 另存；以模板为准 or 以参考为准；PDF 与流程图不在范围内） |
| **范围外** | 流程图槽、PDF、用本地 ipynb 取数 | 明确说“不做这部分”，问是否继续做其余部分 |

**只要任一类非空，就先把清单和方案摆出来问用户，得到明确答复再动手**；全部为空才直接进入取数。这条已由退出码强制，不靠自觉：

| preflight 退出码 | 含义 | 处置 |
|---|---|---|
| 0 | 全部在声明范围内 | 直接开工 |
| 2 | **前置缺失**（缺模板/缺标记/缺参考件/无 Edge 配置） | 补齐后重跑；`--ack-diff` 不放行缺失 |
| 3 | **有差异需确认**（新增栏目、槽位与参考件不一致、成品将被覆盖、要求 PDF/流程图、平台任务数变化） | **立即暂停**：清单+建议交用户 → 得到明确答复 → 重跑加 `--ack-diff` → 才继续 |

`build.ps1` 第 0 步会自动跑 preflight：rc∈{2,3} 时打印完整清单并以**退出码 4** 结束、**不写任何文件**；只有显式加 `-AckDiff`（= 用户已确认）才继续 fill→验收→自洽→清理。`build_report.py` 未接闸门，用它之前必须手动跑一遍 preflight 并等确认。

## 0 硬规则（违反即返工）

1. **只补【结果分析】**：某任务的【程序代码】/【运行结果】本身为空时先问用户，不自行编造运行记录。
2. **原件只读**：动手前 `*.before_<step>.docx` 备份；写入一律落新文件，`verify --base` 指向备份。
3. **槽位 = 标记段之后第一个空段**，标记段本身不动；占位段非空就停手（`fill.py` 内置断言，重复运行会被拦住）。
4. **格式基准只取【结果分析】段的 run**，不要取栏目标题段——取标题会让整段变粗（实测踩过，靠渲染才发现）。
5. **数字必须复算**：只引用【运行结果】/截图里出现过的数；衍生值写明算式（`1−0.9948=0.52%`、`√33.449≈5.78`）。
6. **完美指标反查**：R²≥0.99 或准确率=1.0 时，先查标签是否公式派生/训练集泄露，正文按「数据构造方式」写。
7. **不改表格几何**：`tblW`/`tblGrid`/`tcPr`/`sectPr` 字节必须不变；跨页只能加 `w:cantSplit`。
8. **成品落在模板同目录**：输出路径一律 `模板所在目录\机器学习_实验N_实验报告.docx`，不写进 `work\`，也不改名加日期。
9. **验收后清理**：`probe` 与 `cmp_slots` 对账通过（段/图/槽位一致）→ **删除整个 `work\` 目录**（成稿各版本、图片、块 HTML、notebook JSON、映射文件、页图全在里面）。工具在技能目录、浏览器配置在 `%LOCALAPPDATA%`，都不受影响，所以作业目录可以做到只剩模板与成品。
10. **差异即暂停**：开工核对或流程中途发现差异（新增栏目、槽位与参考件对不上、代码文件数少于任务组、未知标签、平台任务数变化）→ **立刻停手**，列出清单与建议，等用户明确答复；不得自行决定、不得边做边补、不得先跑再说。确认后才用 `--ack-diff` / `-AckDiff` 继续。

## 1 流程（0 盘点 → 6 清理）

| # | 步 | 命令 | 产物 |
|---|---|---|---|
| 0 | 盘点 | `python scripts\probe.py 报告.docx -o work\slots.json --dump-slots work\slots_context.txt` | 槽位表 + 格式基准 |
| 1 | 取数 | `python scripts\recompute.py --csv data\xx.csv --target MEDV --seed 0 --expect "训练R²=0.7730 测试R²=0.5892 MSE=33.449"` | 复算记录 |
| 2 | 写文案 | 手写 `work\analysis_texts.py`：`ANALYSES=[...]`（顺序＝槽位顺序）+ 可选 `SUMMARY` | 计划文件 |
| 3 | 填充 | `python scripts\fill.py --input 模板.docx --plan work\analysis_texts.py --out <模板目录>\机器学习_实验N_实验报告.docx --summary` | 成稿（在模板旁） |
| 4 | 验收 | `python scripts\verify.py --input 成稿.docx --base 备份.docx --ref 实验1.docx --plan work\analysis_texts.py --pages 1,36`；再跑逐槽对账 | 验收表 + 页图 |
| 5 | 交付 | 导 PDF；给两张清单（未填/跳过项、排版落单）；写回滚点 | PDF + 说明 |
| 6 | 清理 | 核对无误后删 `work\` 内本轮中间产物（见硬规则 9） | 只剩成品 |

第 2 步最花时间（实验2：33 条 × 300 字）。动笔前只看 `slots_context.txt`：每槽的「子步骤 + 程序代码 + 运行结果」都在里面，不必再翻原文。

**写文案前必须先核对映射**（2026-12 实测踩坑）：`skeleton.py` 与 `fill_code.py` 都按 map 的槽位顺序喂数据，而 `map_cells.py` 逐字节匹配失败时会**兜底塞进第一个未用槽**——实验1 第 17 槽就这样把「打印生命值」的格塞进了「参数设置」槽，文案照 nb 写就会引用根本不存在的数字。稳妥顺序：先 `fill_code` 出中间稿 → `probe.py 中间稿 --dump-slots work/slots_context.txt` → 按中间稿的真实【运行结果】逐槽写 → `fill.py`；写完必须跑 `consistency_check.py --doc 成稿`，它的 B 类正是抓这种错位。

## 2 槽位模型

- 三张表：封面（9×2）、正文（5×2：项目名称 / 目的 / 环境 / 内容 / 总结）、成绩评定（1×1）。
- 【结果分析】个数 = 各任务子步骤数之和（实验2 实测 4+4+5+7+7+6 = 33）。
- **图片归属 = 其前一个【结果分析】槽位**；只有【运行结果】文本为空时才需要读图，纯曲线图只描述形状。
- 总结栏 = 标题段 + 空段，结构与结果分析相同，基准与填充方式照第 0.4 条。
- 换模板时先跑 `probe.py`：槽位定义、marker、表格形状全以实测为准。

细节与实测数字见 `references\slot-model.md`。

## 3 数字与写法

- 每条 200–330 字（实验1 316 字/条、实验2 315），单段、句号收尾、无半角引号。
- 五要素：结论 → 数值是否自洽 → 与其他步骤/任务对照 → 局限（量纲/样本量/超参）→ 改进方向。
- 只引用出现过的数；衍生值写算式；术语与运行结果同一写法（PC1/PC2、R²、MSE、coef_）。

规则与反例见 `references\writing-rules.md`、`references\numbers-check.md`。

## 4 验收阈值

| 项 | 合格 |
|---|---|
| 包完整性 | zip 可读，段落数与预期一致 |
| 槽位覆盖 | 空槽 = 0（N 先与子步骤数人工对齐） |
| 逐槽对齐 | 打印「槽位号 / 子步骤 / 字数 / 开头」无错位；字数 120–600 |
| 与 base 差异 | 原非空段 0 丢失、新增 ⊆ 计划（多重集，不数 diff 行数） |
| 图片与几何 | 图片 sha 集合一致；`tblPr/tblGrid/tcPr/sectPr` 字节一致 |
| 与 ref 对照 | **每槽字数差 ≤10%**（跨实验唯一可比）；页/段/图/槽位仅供参考 |
| 文案体检 | 句号收尾、无半角引号、无连续空格 |
| 完美指标 | 出现 R²=1.0x 等 → 提示反查（正文已说明是数据构造则忽略） |
| **数字覆盖** | 每条分析引用本槽输出的数字 **≥60%**（`num_check.py`）；豁免：该槽只有图/空输出 |
| 渲染抽查 | 封面 + 每任务首个分析页 + 末页，无缺字体/乱码/越界 |
| 图片尺寸 | `img_size_check.py 成稿.docx`：所有 inline shape 宽 ≤14.7 cm，超宽退出码 1；`build.ps1` 已内置该步 |
| **内容自洽** | `consistency_check.py --doc 成稿` 零问题且退出码 0：不得「分析称没有输出而该格有输出」，也不得「该格无输出却引用本格之外的数字」（本格代码常量与输出数字不算违规） |
| 页数/字数 | 用 **Word COM**（`page_count.ps1 -InputPath 单个.docx`，或 `-ListFile paths.txt` 每行一个）而非 LibreOffice：同一文件 Word 报 28 页、LO 报 33 页，以 Word 为准；输出是 JSON（`pages` / `words` / `backend`） |

## 5 失败速查

| 症状 | 处理 |
|---|---|
| `module 'numbers' has no attribute 'Integral'` | 脚本名撞了 stdlib，改名（本技能用 `recompute.py`） |
| LibreOffice `EEXIST: mkdir` | `--output-dir` 必须**不存在**，CLI 自己建 |
| `EPERM: mkdtemp` | 沙箱下把 `TEMP`/`TMP` 指到工作区内目录 |
| `fill.py` 报「全部槽位都已填」 | 已填过，从 `*.before_*.docx` 还原再跑 |
| 整段变粗 | 基准取到了标题段的 run，改取【结果分析】段 |
| 页数暴涨（如 21→37） | 内容变长导致表格跨页：加 `w:cantSplit`；**不要反复重排**，落单进清单 |
| 数字对不上 | seed / test_size / 特征列不一致；`recompute.py --expect` 会逐项标出 |
| 成稿被莫名回滚 | plan 里 import 了会写文件的旧脚本（**导入即执行**）：plan 只能是纯数据 `ANALYSES`/`SUMMARY` |
| 总结字数比源文少几个字 | 用 `textwrap` 折了长串，词间空格被吃掉；改定长切片 `[s[i:i+44] for i in range(0,len(s),44)]` |
| 调试端口刚连上就断 | Edge 是命令子进程，被 Job Object 一起杀；改用 `Win32_Process.Create` 创建（脱离作业对象） |
| `--user-data-dir` 带空格失效、开成空配置 | `Start-Process -ArgumentList` 传数组不加引号；拼成带引号的**单个字符串** |
| notebook `execution_count` 恒为 null | 该构建取不到，用 `output_area.outputs` 非空的格数判断是否跑完 |
| 点了「重启服务」没反应 | 还有一道确认弹窗「重启并运行所有代码块」，必须再点 |
| 多个实训同时开着，求值打到别的页 | `evalframe` 用 task id 定位，不要用 `/jupyter` 这种宽匹配 |
| 表格图插成两张 | 克隆的样板段自带 `w:drawing`，克隆后先删再插 |
| 每槽多 1 段 / 多出十几段 | 模板自带空段未清；或多行输出被逐行拆段（应整块渲染） |
| notebook 有格子但跑不出输出、页面显示「正在连接服务」、`kernel.status` 为空且 `wsReady=no-ws` | **容器卡死**：点「退出」释放环境 → 重开 notebook URL（换新容器）→ 再 run-all；重开后 `wsReady=1` 就能跑出全部输出。不要判定为“平台永久坏掉” |
| 某几格补跑时 `NameError` | 乱序执行缺上游变量：必须整册 run-all，不要单格补跑 |
| `cmp_slots` 报某槽「结果 2/1」 | 该格输出多一行，被拆成两段；只影响段数统计，不影响内容，可接受。要压平就让该格输出整块渲染（同表格处理） |

## 6 从 educoder 取代码与运行结果（在线实跑）

**不要读本地 `.ipynb`** —— 它与平台实验环境的依赖版本、路径不同，报告里的数字必须来自线上实跑。

链路（实测可用）：

1. 列表 `/classrooms/<cls>/common_homework` → 卡片「实训」是 React 按钮，用 `el.click()` 触发 → 新标签 `.../common_homework/<id>/detail` → 点「继续挑战」→ `/tasks/<taskid>/jupyter`。
2. notebook 在跨源 iframe（`*.vnc.educoder.net`，带 token）。Jupyter REST API 被 nginx 挡成 **502**，只能走 DOM：CDP `Page.createIsolatedWorld` 取隔离世界读 DOM；要用 `Jupyter` 全局（`toJSON()`、`run-all`）必须进 **默认** 执行上下文。
3. 跑全量：工具栏 `#maintoolbar` 里 title 含「重新运行整个代码」的按钮 → 弹 `.modal-dialog` → 点「重启并运行所有代码块」→ 轮询 `output_area.outputs` 非空的格数。
4. 取数：`JSON.stringify(Jupyter.notebook.toJSON())` 直接落盘，得到含 outputs 的完整 JSON。
5. 映射：把成品每个槽位的【程序代码】抠出来与 cell 源码逐字节比对（去 `\u200b`/空行），得到 cell→slot；**多册 notebook 必须 `--nb`/`--map` 成对传**，否则第二册的格会覆盖第一册的槽位。
6. 落地：`fill_code.py` 按槽位写代码与结果；`image/png` 解码 base64 直接存图，`text/html` 交 `html2png` 渲染。

渲染与排版口径（与成品一致，2026-12 实测修订）：

- **表格**（`text/html`，即 DataFrame）→ 文本+表格拼成一个 HTML，**整块渲染成一张图**；插入时按 `--max-width-cm 14.5 --max-height-cm 18` 等比缩放。
- **图**（`image/png`，matplotlib）→ **直接插 PNG**，不要塞进 HTML 块。塞进去会被 1100px 画布压成 14.5×3.8 cm 的小条；直插后是 14.7×9.8~10.5 cm 的正常大图。同一格若还有文本，**合成一段**（段内换行）放在图前，保持「1 段 + 1 图」。
- 纯文本输出 → 一行一段；无输出 → 写「（无）」。
- 填之前清掉模板每槽自带的空段（【运行结果】与【结果分析】之间那个），否则每槽 +1 段。
- **单位红线**：插图宽一律 ≤14.7 cm。曾出现 15,000,000 EMU（=41.7 cm）直接把图推出页面，肉眼在结构统计里看不出来，必须用 `img_size_check.py` 抽查。

工具全在**技能目录** `scripts\web\`（不要复制进作业目录）：

| 工具 | 用法 | 作用 |
|---|---|---|
| `cdp.js` | `eval <tid> <js>` / `list` / `shot` / `png` | 页面级求值、目标列表、截图 |
| `cdp2.js` | `targets` / `evalurl <urlSub> <js>` / `evalframe <urlSub> <frameSub> <js>` / `savenb` / `html2png <html> <png> [w] [dpr]` / `clickcard <urlSub> <卡片名> [按钮=实训]` / `clicktext <urlSub> <文本>` / `confirmmodal <urlSub-or-frame> <按钮含>` | 跨 frame 求值、跑全部、取 notebook、渲染、点击 |
| `digest.py` | `--template 模板.docx --nb a.json [--nb b.json] --out work/digest.json` | 按槽位打印子步骤/代码首行/输出摘要，写文案只看它 |
| `fill_code.py` | `--template --ref --nb --map --out`（nb 与 map 成对） | 按槽位写代码与结果 |
| `gen_blocks.py` | `--tables work/tables.json --outdir work/blocks` | 块 HTML 包成独立页面 |
| `fill_tables.py` | `--doc --ref --tables --out` | 把渲染好的块图插回【结果分析】之前 |
| `cmp_slots.py` | `--a 我的.docx --b 成品.docx` | 逐槽对账（代码段/结果段/图数） |
| `patch_slots.py` | `--doc 成稿 --nb 册.json --pairs 37=13,38=14` | 把某几格的输出**就地**补进成稿（不整本重排）；槽位号≠册内 cell 序号 |
| `fix_analysis.py` | `--doc 成稿 --map {槽位:新文本}.json` | 就地改写某几个槽位的分析文字（保留格式） |
| `consistency_check.py` | `[--doc 文档]… [--root test]`（默认扫 `test\实验N\`） | 分析 vs 输出的自洽检查，交付前必跑；缺文件跳过，有问题退出码 1。`build.ps1` 只传本次成品 `--doc $Out` |
| `build.ps1` | `-Template -Ref -Plan -Work -Pairs "nb1=map1;nb2=map2" -Out 成品路径 [-Python 解释器] [-Keep] [-DryRun] [-AckDiff]` | **一键出稿**：preflight 闸门→fill_code→块渲染→插图→填分析→对账→自洽检查→清理。`-Out` 必须显式给（从中解析实验号给 preflight）；第 0 步有差异即 exit 4 不写文件，用户确认后才加 `-AckDiff` |
| `map_cells.py` | `--ref 成品.docx --nb a.json [--nb b.json] --outdir work` | 自动推导 cell→槽位并写 map_*.json（替代每实验一份手写映射） |
| `fetch_nb.py` | `--name "实验2 数据降维与回归分析" --attempts "第1次,第2次" --ref 成品.docx --work test/work` | **一条命令取齐所有实训**：点卡片→详情→继续挑战→跑全量→轮询→落盘→映射 |
| `build_report.py` | `--template 模板 --ref 成品 --plan 计划 --work test/work --nb/--map 成对` | **一条命令出稿**：写代码结果→渲染块→插图→填分析→自检→清理 work |
| `skeleton.py` | `--template 模板 --nb a.json --out work/analysis_texts.py` | 生成文案骨架：每槽注释里列出**本步真实输出数字**，写的时候照着用 |
| `num_check.py` | `--doc 成稿 --nb a.json --min 0.6`（或 `--ref 成品`) | 数字覆盖检查：某槽分析是否用上了本槽输出的数，逐条列出缺失 |
| `make_fixture.py` | `--` 见 docstring | 离线自测：把成品反构成 nb+plan，验证管线 |
| `cdp2.js closeurl` | `closeurl /jupyter` | 关掉重复标签（重试容易堆出一堆空白页） |

浏览器：Edge 独立配置放在 **`E:\edgeprof-ml-report`**（不要放 C 盘、不要放作业目录；精简后稳态约 37 MB）。启动必须用 WMI 创建进程，并带上限制缓存的参数：

```powershell
$edge = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
$prof = "E:\edgeprof-ml-report"
$flags = @("--remote-debugging-port=9222", ("--user-data-dir=" + $prof),
  "--no-first-run","--no-default-browser-check",
  "--disable-component-update",              # 不下载组件预置包（原占 185 MB）
  "--disable-background-networking",
  "--disable-features=msEdgeShoppingAssistant,msEdgeWallet,msEdgeEntityExtraction,OptimizationHints,Translate,msEdgeAutofill",
  "--disk-cache-size=1048576","--media-cache-size=1","--disable-gpu-shader-disk-cache") -join " "
Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = ('"' + $edge + '" ' + $flags) }
```

**取数缓存的三条不变量（2026-12-03 加固，已实测）**：

1. **缓存条目必须自带指纹**：`{task, hid, cells, head, ts}`，`head` 是首格源码前 60 字。命中时**两道校验**：notebook 的实际格数必须等于 `cells`，首格源码必须等于 `head`；任一不符即判“污染”，删条目并回退到卡片流程重取。
2. **写入必须原子且延后**：只在 notebook 就绪、格数确认之后写；先写 `.tmp` 再 `os.replace`，避免进程被杀留下半截 JSON。
3. **归因必须闭环**：点到的卡片文本必须含「第N次」；新增 `/detail` 页必须恰好一个（多个直接报错，不猜）；notebook 的 `homework_common_id` 必须等于详情页的 hid。

排查手法：怀疑缓存时加 `--refresh` 强制走卡片流程；想验证防线是否生效，可把 `cells` 或 `head` 改错再跑一次，应当看到「缓存污染：记录 X 格、实际 Y 格」或「首格指纹不符」。

**平台限制（2026-12-03 实测）**：

- 单账号**最多同时开启 5 个实验环境**。每取一册占用一个，连取三次实训就会撞上限，页面提示「请点击一个文件进入实验环境」并列出占用清单。fetch_nb.py 已做到**取完即点「退出」释放**（js_quit_env.js）；若已占满，用页面底部「全选 → 关闭实训」一次性释放。
- 极少数册的末尾单元格会**漏跑且补跑无效**（内核状态一直 empty，execute_cells 不产生输出）。此时不要编数：正文写「本步未返回打印输出」并说明缺失。实验3 任务6 的 #37/#38 各缺 32 段，重建件与成品的段落差主要来自这里。

**全部取数结束后关掉调试实例**，再清缓存（否则每跑一轮涨 30~40 MB）。关闭一律走 `close_edge.ps1`：它按 `--user-data-dir` 精确匹配进程，不动用户自己的浏览器；`taskkill /F /IM msedge.exe` 会把用户窗口一起杀掉，**禁止使用**。

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File <技能目录>\scripts\web\close_edge.ps1          # 只关 E:\edgeprof-ml-report 那个实例
powershell -NoProfile -ExecutionPolicy Bypass -File <技能目录>\scripts\web\prune_edge_profile.ps1  # 再清缓存
```

`prune_edge_profile.ps1` 见到任何 msedge 进程就拒绝（`ERROR: close Edge first`），所以它要在 close_edge 之后、且用户自己的 Edge 也关了才跑得动；跑不动时只删 `Default\Cache`、`Code Cache`、`GPUCache`、`Dawn*` 这些纯渲染缓存即可——登录态在 `Default\Network\Cookies` 与 `Default\Local Storage`，不要碰。

实测：裸配置 551 MB（其中 `component_crx_cache` 185 MB、`ProvenanceData` 169 MB、各种 Cache 83 MB，**真正承载登录态的 Cookies+Local Storage 只有约 2 MB**）→ 清理后 42.8 MB → 跑一轮涨到 75 MB → 再清回到 36.9 MB。`.ps1` 必须**纯 ASCII**（PowerShell 5.1 按 ANSI 读脚本，中文会解析失败），调用要加 `-ExecutionPolicy Bypass`。

### 6.1 三到四条命令跑完一个实验（推荐路径）

```powershell
# 0) 先 cd 到工作区（含中文的路径只在相对形式下传给 python 才不出错）
cd E:\code\python\schoolwork\机器学习

# 1) 取数（自动点卡片、跑全量、落盘、生成映射；一次一册，别塞进会被超时打断的调用）
python <skill>\scripts\web\fetch_nb.py --name "实验3 分类算法综合实验" --attempts "第1次,第2次,第3次" `
    --ref "test\实验3\机器学习_实验3_实验报告.docx" --work "test\work"
# 2) skeleton.py 生成骨架 → 人工填 59/38/33 条分析 → 保存为 analysis_texts.py
# 3) 一键出稿
powershell -NoProfile -ExecutionPolicy Bypass -File <skill>\scripts\web\build.ps1 `
    -Template "test\实验3\..._模板.docx" -Ref "test\机器学习_实验3_实验报告.docx" `
    -Plan "test\实验3\work\analysis_texts.py" -Work "test\实验3\work" `
    -Pairs "...nb_a1.json=...map_a1.json;...nb_a2.json=...map_a2.json" `
    -Out "test\实验3\机器学习_实验3_实验报告.docx"
# 第 0 步 preflight 若有差异 -> exit 4、不写文件；把清单交用户确认后，同一命令加 -AckDiff 重跑

# 旧写法（分步手动）保留参考：
python <skill>\scripts\web\build_report.py --template "test\机器学习_实验3_实验报告_模板.docx" `
    --ref "test\实验3\机器学习_实验3_实验报告.docx" --plan "test\work\analysis_texts.py" `
    --work "test\work" --nb ... --map ...
```

`build_report` 结束会打印段/图/空段与逐槽差异；结构对齐就自动清理 work，否则保留供排查（`--keep` 强制保留）。**页数**不在这条链路里算（Python 调 LibreOffice CLI 会出 EPIPE），需要时用 `scripts\verify.py --pages` 单独查。

取数脚本的几个前提：列表页是 SPA，卡片要等约 20 秒；`/detail` 与 `/tasks/.../jupyter` 偶尔整页空白（服务端问题），脚本会重载若干次，仍失败就报错退出——此时先人工开一次页面确认，再重跑。

## 7 数字覆盖：内容缺口的量化口径

篇幅短不等于信息少，但也可能真的漏了数。实测（2026-12）：

| 实验 | 每条字数 | 与成品分析的数字重合 | 低于 60% 的槽位 |
|---|---|---|---|
| 实验1 | 169 vs 301 | 42% | 25 / 33 |
| 实验2 | 194 vs 316 | 71% | 10 / 33 |

结论：**先看覆盖率，再决定要不要加长**。写文案时用 `skeleton.py` 生成的骨架——每槽注释里已经列出本步输出的真实数字（如 `1259.875 1589 254.24`），照着用即可；写完用 `num_check.py` 复核。`build_report.py` 已内置这一步（阈值 60%，只报不拦）。

## 8 参考

- `references\slot-model.md` — 三张表结构、槽位语义、格式基准、合并行、图片归属
- `references\numbers-check.md` — 复算口径、无 sklearn 复刻公式、完美指标反查、无数据时的替代校验
- `references\writing-rules.md` — 五要素、字数与术语、算式写法、文案体检项
- `references\verify-thresholds.md` — 九项验收的判定细节、环境坑、交付清单模板
