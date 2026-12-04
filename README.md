# ml-lab-report

> **《机器学习》实验（训）报告全自动补全技能**（DeepSeek Harness Skill）
>
> 扫模板槽位 → 连 educoder 平台真跑取代码与运行结果 → 按槽写分析文案 → 断言填充 → 结构/自洽/数字覆盖/逐槽对账验收 → 清理中间产物。

[![skill](https://img.shields.io/badge/DSH-Skill-4b5563)](#)
[![platform](https://img.shields.io/badge/platform-Windows-0ea5e9)](#)
[![python](https://img.shields.io/badge/python-3.8%2B-3776ab)](#)

---

## 一、装它（30 秒）

### 方式 A：让 AI 自己装（推荐）

把仓库克隆或解压到本地，然后对你的 AI 助手说一句：

```
帮我安装这个 skill：D:\path\to\ml-lab-report
```

AI 会读 [AGENTS.md](AGENTS.md) 并照做：复制到 `<工作区>\.dsh\skills\ml-lab-report\` → 运行自检 → 把缺的东西列给你。

### 方式 B：下载发行包（国内网络最稳）

打开仓库的 [Releases](https://github.com/Prcjimmy1015/ml-lab-report/releases) 页，下载最新的 `ml-lab-report-v*.zip`，解压后**直接就是一个 `ml-lab-report/` 目录**，整个放进工作区 `.dsh/skills/` 即可，不用改名。

> GitHub 的 Code → Download ZIP 走 `codeload.github.com`，部分网络环境会失败；Releases 资产走另一条线路，更稳。

### 方式 C：手动装

```bat
:: 1. 放到工作区的技能目录（必须是这一层，不能多套一层）
xcopy /E /I ml-lab-report "<你的工作区>\.dsh\skills\ml-lab-report"

:: 2. 自检（docx / node / Edge / 调试端口 / 班级）
python scripts\web\setup.py --check

:: 3. 换班级或换调试目录时写配置
python scripts\web\setup.py --cls 你的班级id --edge-profile "D:/edgeprof-ml"
```

> DSH 只扫描 `<工作区>/.dsh/skills/<名字>/SKILL.md`。装完**当轮**调不到，**下一轮对话**才生效。

---

## 二、初始化（装完必须做一次）

| # | 事项 | 说明 | 缺了会怎样 |
|---|---|---|---|
| 1 | **Python 3.8+** + `python-docx` | `pip install python-docx` | 完全出不了稿 |
| 2 | **Node 18+** | CDP 取数、表格转图都靠它；PATH 里有 `node` 即可，或用 `--node` / `config.json` 指路径 | 不能在线取数 |
| 3 | **Microsoft Edge** | 取数要开一个独立调试实例 | 不能在线取数 |
| 4 | **Edge 调试配置目录** | 如 `E:\edgeprof-ml`（约 40 MB，登录态存在这里） | 每次都要重新登录 |
| 5 | **educoder 账号 + 班级 id** | 班级 id 就是 URL 里的 `/classrooms/<id>/` 那一段 | 无数据可取 |
| 6 | **作业未截止** | 平台侧状态，skill 只能发现、不能改 | 取不到数据 |
| 7 | **Microsoft Word**（可选） | 只用于取页数核对 | 页数改由其他方式估算 |

### 首次登录（唯一必须人工的一步）

```bat
:: 用独立配置目录启动 Edge 调试实例（SKILL.md 第 6 节有完整命令）
msedge.exe --remote-debugging-port=9222 --user-data-dir="D:\edgeprof-ml"
```

在弹出的窗口里**扫码登录 educoder 一次**。之后登录态保存在那个目录里，重启不用再登。
**登录态不随仓库分发**（含 Cookies，属账号资产），所以每个人都要自己登一次。

**自检通过的样子**：

```
== ml-lab-report 环境自检（...\python.exe）
  [OK]   python-docx 已安装
  [OK]   node：v24.21.0（...\node.exe）
  [OK]   Edge：C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe
  [OK]   Edge 调试配置：E:\edgeprof-ml
  [WARN] 调试端口 9222 未开（取数前要启动 Edge）
  [OK]   educoder 班级：o25xc8tl
```

---

## 三、怎么用

### 一句话触发

```
用 ml-lab-report 补实验3 的结果分析，模板在 test\实验3\
```

### 它实际会做的七步

| 步 | 动作 | 产物 |
|---|---|---|
| 0 | `preflight.py` 开工核对（槽位数、参考件一致性、成品是否将被覆盖、平台就绪度） | 差异清单，**有差异就停下问你** |
| 1 | 取数：开卡片 → 进 notebook → 全量运行 → `toJSON` 落盘 | `work/nb_*.json` |
| 2 | 映射：nb 输出 → 模板槽位 | `work/mapping.json` |
| 3 | 写分析：每槽五要素文案，数字只取本格 | `analysis_texts.py` |
| 4 | 填充：代码块、运行结果、图片按槽写入 | 草稿 docx |
| 5 | 验收：结构、逐槽对账、自洽、数字覆盖、图宽 | 报告 |
| 6 | 清理：中间产物 | 成品写在模板同目录 |

### 会停下来问你的情况

1. **开工核对有差异**（新增栏目、槽位与参考件不一致、成品已存在将被覆盖、要求 PDF/流程图）→ 退出码 3，列出清单，等你确认后加 `--ack-diff`。
2. **前置缺失**（缺模板、缺参考件、无 Edge 配置）→ 退出码 2，`--ack-diff` 也不放行，必须补齐。
3. **文案需要人味**：skill 能保证字数、结构、数字全部来自本格（可用脚本验证），但语气是句池拼的，交作业前建议人工过一遍。

### 常用命令

```bat
:: 开工核对（联网核对实训次数）
python scripts\web\preflight.py --root . --exp 1 --online --expect 2

:: 取一册数据
python scripts\web\fetch_nb.py --name "实验2 数据降维与回归分析" --attempts "第1次,第2次" ^
    --ref test\实验2\机器学习_实验2_实验报告.docx --work test\work

:: 一键出稿
powershell -File scripts\web\build.ps1 -Template ... -Ref ... -Plan ... -Work ... -Pairs ... ^
    -Out 实验2\机器学习_实验2_实验报告.docx
:: 有差异已确认时加 -AckDiff

:: 验收
python scripts\verify.py --input 成品.docx --ref 参考件.docx --plan work\plan.py
```

---

## 四、目录结构

```
ml-lab-report/
├── SKILL.md                  # 技能主入口（DSH 读这个）
├── INSTALL.md                # 详细安装/依赖/配置/剔除清单
├── AGENTS.md                 # 给 AI 的安装协议
├── README.md                 # 你正在看的
├── config.example.json
├── references/               # 槽位模型、写作规则、数字口径、验收阈值
└── scripts/
    ├── probe.py              # 扫槽位
    ├── fill.py               # 填充
    ├── verify.py             # 验收
    ├── recompute.py          # 数字复算
    └── web/
        ├── setup.py          # 换机自检 + 生成 config.json
        ├── preflight.py      # 开工核对（差异闸门）
        ├── fetch_nb.py       # CDP 取数
        ├── map_cells.py      # nb → 槽位映射
        ├── build.ps1         # 一键出稿
        ├── cmp_slots.py      # 逐槽对账
        ├── consistency_check.py
        └── close_edge.ps1    # 只关本 skill 启动的 Edge
```

---

## 五、已知边界

| 不能做 | 说明 |
|---|---|
| 自动登录 | 扫码必须本人操作 |
| 取已截止作业 | 平台不允许，只能人工补 |
| 同时开无限环境 | 平台限 5 个，占满会自动关闭旧的（脚本会处理，但会变慢） |
| 写"有人味"的文案 | 结构与数字合规，语气需人工润色 |
| 导出 PDF | 只交 `.docx` |
| 换模板版式 | 槽位模型绑定"正文在一个表格单元格里、按【结果分析】留空" |

---

## 六、配置优先级

**环境变量 > `config.json` > 自动探测 > 内置默认值**

| 配置项 | 环境变量 | 说明 |
|---|---|---|
| Node 路径 | `MLREPORT_NODE` / `ML_NODE` | 不填则用 PATH 里的 node |
| Edge 调试配置目录 | `MLREPORT_EDGE_PROFILE` | 登录态所在目录 |
| 调试端口 | `MLREPORT_EDGE_PORT` | 默认 9222 |
| 班级 id | `MLREPORT_CLS` | URL 里 `/classrooms/<id>/` |
| Edge 可执行文件 | `MLREPORT_EDGE_EXE` | 默认标准安装路径 |

---

## 七、License

MIT，见 [LICENSE](LICENSE)。
