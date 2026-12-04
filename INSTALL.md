# ml-lab-report：安装、分享与换机

长沙工业学院《机器学习》实验（训）报告补全/重建工作流（DSH Skill）。
**给别人用只需要这个目录**：`<skill>/SKILL.md` + `references/` + `scripts/`。

## 1 最快装法（30 秒）

1. 把整个 `ml-lab-report` 目录放到对方的 **DSH 工作区** 下：
   ```
   <工作区>/.dsh/skills/ml-lab-report/
   ```
2. 确认 `<工作区>/.dsh/skills/ml-lab-report/SKILL.md` 存在（**不能再嵌套一层**）。
3. 新开一轮对话即可触发；当轮装完当轮调不到，下一轮才出现在技能表。

多工作区共用一份：

```bat
cmd /c mklink /J "E:\work\.dsh\skills" "D:\Skill\.dsh\skills"
```

## 2 依赖

| 依赖 | 用途 | 缺失后果 |
|---|---|---|
| Python 3.8+ + `python-docx` | 读写 .docx、扫槽位、填充 | 完全不能出稿 |
| **Node 18+** | CDP 取数、表格转图 | 不能在线取数 |
| **Microsoft Edge** | 连 educoder 平台 | 不能在线取数 |
| `E:\edgeprof-ml-report` 类调试配置目录 | 保存登录态 | 每次都要重新登录 |
| educoder 账号 + 班级 | 取实训数据 | 无数据可取 |
| Microsoft Word（可选） | 取页数 | 页数改用其他方式核对 |

安装依赖：

```bat
pip install python-docx
:: Node：装 LTS 版即可，或直接用 DSH 自带的 node
```

## 3 换机 5 步

```bat
:: 1 自检（检查 docx / node / Edge / 调试端口 / 班级）
<python> scripts\web\setup.py --check

:: 2 写配置（换班级、换 debug 配置目录时必须）
<python> scripts\web\setup.py --cls 你的班级id --edge-profile "D:/edgeprof-ml"

:: 3 首次启动 Edge 调试实例并登录 educoder（见 SKILL 第 6 节；登录态只在本机）
:: 4 开工核对（联网核对实训次数；有差异退出码 3，先问用户）
<python> scripts\web\preflight.py --root . --exp 1 --online --expect 2

:: 5 出稿
powershell -File scripts\web\build.ps1 -Template ... -Ref ... -Plan ... ^
  -Work ... -Pairs ... -Out 实验N\机器学习_实验N_实验报告.docx
```

## 4 配置（可选）

优先级：**环境变量 > `config.json` > 自动探测 > 内置默认值**。

`config.json`（由 `setup.py` 生成，放 skill 根目录）：

```json
{
  "node": "D:/DeepSeek Harness/resources/runtime/primary-runtime/dependencies/node/bin/node.exe",
  "edge_profile": "E:/edgeprof-ml-report",
  "edge_port": 9222,
  "edu_cls": "o25xc8tl",
  "edge_exe": "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
}
```

对应环境变量：`MLREPORT_NODE`、`MLREPORT_EDGE_PROFILE`、`MLREPORT_EDGE_PORT`、`MLREPORT_CLS`、`MLREPORT_EDGE_EXE`（`ML_NODE` 仍兼容）。

## 5 分享时请剔除

| 不要发 | 原因 |
|---|---|
| `config.json` | 是作者机器的路径 |
| `scripts/web/tasks_cache.json` | 含本人平台的 task id（发了也能用，但会指向别人账号的任务） |
| `scripts/__pycache__/`、`scripts/work/` | 缓存 |
| `dbg_page.py` | 本地调试脚本，硬编码作者机器路径 |
| 任何 `机器学习_实验N_实验报告*.docx` | 含个人学号姓名 |
| `E:\edgeprof-ml-report` | **登录态绝不随包发**（含 Cookies，属账号资产） |

`D:\Skill\share\pack.py` 打包时已自动排除以上内容（`python share/pack.py`）。

## 6 验证装好了

```bat
<python> scripts\web\setup.py --check
<python> scripts\probe.py --doc 某份模板.docx
```

## 7 与作者的差异

- **在线取数**要有账号与未截止的作业；登录态、环境名额（同时 5 个）都不随包走。
- 文案的人味：skill 规定字数/五要素/数字口径，语气需人工过一遍。
- 只交 `.docx`，不导出 PDF。
