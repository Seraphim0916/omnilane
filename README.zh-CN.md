<div align="center">

# omnilane

<img src="docs/hero.zh-CN.png" alt="omnilane 把每个子任务派给 Claude Code、Codex、Grok、Antigravity 中最擅长的模型" width="820"/>

[![ci](https://github.com/Seraphim0916/omnilane/actions/workflows/ci.yml/badge.svg)](https://github.com/Seraphim0916/omnilane/actions/workflows/ci.yml)
[![license](https://img.shields.io/github/license/Seraphim0916/omnilane)](LICENSE)
[![version](https://img.shields.io/github/v/tag/Seraphim0916/omnilane?label=version)](https://github.com/Seraphim0916/omnilane/tags)

[English](README.md) · [繁體中文](README.zh-TW.md) · **简体中文** · [日本語](README.ja.md) · [한국어](README.ko.md)

</div>

## omnilane 是什么？

omnilane 让 Claude Code、Codex、Grok Build 或 Antigravity 按工作类型，把任务交给通道指定的模型。它适合希望用同一套命令整合已有模型订阅或支持的 API，并明确控制权限、查看结果的用户和 AI 助手。它通过本地路由表与已验证的模型选择参数，启动兼容的原生子代理或供应商 CLI，不需要另一个托管服务。

## 安装与首次运行

先安装并登录至少一个支持的供应商 CLI（`codex`、`claude`、`grok` 或 `agy`），并准备好 Python 3.9+ 和 npm。请由你本人在能读取登录状态的桌面终端中执行以下整段；初始化会探测供应商并实际派发一次任务进行验证，因此会使用供应商额度。任务文本可以替换；第一个任务只读取数据。

```bash
npm i -g omnilane &&
omnilane resign --init &&
omnilane doctor &&
env OMNILANE_AA_OPERATOR_ASSERTED_HUMAN=1 \
  omnilane route --mode advise --workdir "$PWD" consult "概述这个项目的用途，不要修改文件"
```

初始化成功、doctor 显示所需目标可用后，再继续派发任务。`--init` 会创建第一份本地覆盖文件（记录 CLI 选择参数实际对应哪个模型的验证证据），完成验证、记录首次信任的签名者，并先备份 `local.sh` 再登记；已有覆盖文件时会拒绝运行。面对 CLI 更新、runner 变更或探针引擎变更，`omnilane resign`（或每日定时任务）会在已批准的来源下重新钉住新工具，**不发送任何模型请求**；已验证条目会以“待派工确认”状态继续派发，每次实际派工再依 CLI 回报的模型确认或拒绝对应条目（见 `docs/transport-overlay.md` 的 “After a tool change”）。只有从未探测、已过期或已变更的条目才需要消耗探针。如仍需重新验证整家供应商，可执行 `omnilane resign --vendor VENDOR --full`。签名者或安装来源变更时仍需由你批准。初始化需要交互式终端，不能批准已变更或不安全的签名者；本地自签 CLI 仍需另外由人工检查。

这个环境变量代表**你本人在终端操作**。AI 助手必须使用自己的调用方身份，不能自行设置它或使用 `--operator-asserted-human`；设置方法见后面的参考资料。不必安装所有供应商：系统会跳过不可用的候选，并继续检查调用方分数上限与本地验证。 这个示例的环境变量只对该命令生效。

## 日常使用

先用 `omnilane list` 查看当前生效的通道。初步检查用 `triage`、重复性实现用 `bulk-mechanical`、困难代码问题用 `hardest-coding`、第二意见用 `hard-judgment`；完整通道表位于参考资料中。通道是一串候选顺序，不保证每个模型都已安装，也不意味着供应商调用失败后会自动换一家重试。

```bash
omnilane list
omnilane route --mode advise --workdir "$PWD" triage "检查项目并列出主要风险"
omnilane route --mode work --workdir "$PWD" bulk-mechanical "修正 README.md 中已指出的错字"
omnilane route --background --single-shot --mode work --workdir "$PWD" bulk-mechanical "运行测试并修复失败项"
omnilane jobs list
omnilane jobs wait JOB_ID --timeout 60
omnilane jobs result JOB_ID
```

将 `JOB_ID` 替换为后台任务返回的编号。`advise` 为只读；`work` 允许修改指定工作目录并限制代理工具的网络访问，模型连接仍然可用。`jobs wait` 等待任务结束，`jobs result` 读取回答；接受结果前，仍应检查输出、文件变更和相关测试。助手自己的原生子代理采用另一套交接与完成报告流程，详见参考资料。

## 请求被拒绝或重签名停止时

拒绝消息现在先显示 `omnilane: refused (...)`、通俗原因和 `Next:`，随后保留原有 JSON。需要旧输出格式的程序可以设置 `OMNILANE_REFUSAL_JSON_ONLY=1`。先读 `failed_gate`、`reason`、`next_command` 和 `eligible_lanes`；重签名摘要还提供 `attention` 列表，逐一列出需要处理的供应商、原因及下一条命令。`installed: true` 表示已安装通过验证的变更，不代表每个配置都已可用。

下表中的 `VENDOR`、`MODEL` 请替换为诊断消息中的名称。`whoami` 必须单独占用一次工具调用，不加管道、`&&` 或其他命令。

| 看到什么 | 含义 | 下一条命令 |
|---|---|---|
| `missing-caller-context` / `caller-identity` | 无法读取启动助手时指定的模型或推理强度。 | `omnilane whoami` |
| 调用方模型／强度没有评分项 | 普通通道路由需要完全匹配的评分组合。支持的原生子代理可以继承调用方的实际运行环境，但不算达到通道指定的模型目标。 | `omnilane native-context --vendor VENDOR --model MODEL --inherits-caller-runtime --workdir "$PWD"`，再按参考资料使用 `--inherit` 交接 |
| `target-above-effective-ceiling` | 目标超过调用方允许的分数；查看拒绝消息中的可用通道。 | `omnilane route --explain hardest-coding` |
| `runtime-mapping-unverified` 或 CLI 证据已变化 | 此主机尚未验证该选择参数，或可执行文件已更新。 | `omnilane resign --vendor VENDOR` |
| 退出码 2：未配置覆盖文件 | 首次设置尚未完成。 | `omnilane resign --init` — 由人工在交互式桌面终端执行 |
| 退出码 20：`needs-login-session` | CLI 尚未登录，或当前进程无法读取桌面登录状态；先在桌面终端登录。 | `omnilane resign --vendor VENDOR` — 在该已登录的终端执行 |
| 退出码 20：`cli-not-installed` 或 `review-executable-source` | 缺少 CLI，或可执行文件来源／签名需要检查；批准不能修复无效签名。 | `omnilane doctor`，再按供应商专属指引处理 |
| 退出码 20：`provider-verification-incomplete` 或 `verification-needed` | 验证未完成；先处理列出的 API、额度、网络或尚未探测项。 | `omnilane resign --vendor VENDOR` |
| 环境失败因冷却期／重置时间暂缓 | 普通失败项可以显式要求重试；无人值守的待复查项仍受重试上限和重置时间约束。 | `omnilane resign --retry-failed --vendor VENDOR` — 先排除原因 |
| `deterministic-probe-failure`／模型或强度错误 | 请求与观察结果不符；即使加上 `--retry-failed` 也不会自动重试。 | `omnilane doctor`，修正 CLI／供应商映射后再安排新验证 |
| 退出码 60：`partially-re-signed` | 通过的选择参数已安装；保留项待复查，不能派发任务。需要处理的退出码 20 优先。 | `omnilane resign --vendor VENDOR` — 待原因解除后执行 |
| 退出码 20：`operator-or-login-needed`，或下一步包含 `--approve`、`--allow-shrink`、`--record-signers` 或信任／撤销标志 | 这是操作者决策，不是助手可以自行批准的权限。 | `omnilane doctor` — 由人工检查证据，再在终端执行指定操作 |

## v0.64.0 新功能

- **AA Intelligence Index v5.0.2 与 Claude Mythos 5.2：**将评分表重定基准至 AA v5.0.2（9 行整数分数变动，影响 24 组调用者／车道首选）、新增 `claude-mythos-5-2`（比照 Fable 5.2 计分），并加入版本化领域强度元数据（`g11` T1）。
- **就地重签与真实派工确认：**工具或执行器改版后 `omnilane resign` 可就地重钉选并以真实派工确认模型；新增 `--reprobe-selector` 局部重验、fail-closed 确认账本，以及 Grok 超时不重试。
- **封装与 CI：**新增独立 Antigravity 插件打包、五语系 README 同步、取消指令硬链接输出证据与 macOS 并行 CI 闸门。
- 升级：`npm i -g omnilane@0.64.0`。

## v0.63.5 新功能

- 升级后，在各主机运行 `omnilane resign`，更新已批准 v2 快照的传输证明。
- v2 快照有 88 项实测、22 项推导分数、68 个别名和 3 项比较数据。Gemini 4 Neon high（60）、medium（55）、low（44）仍参与评分；Neon XHigh（61）与 Hydrogen XHigh（54）因 agy 拒绝选择器而仅作比较。
- Neon high 在 11 条启用车道中接在 Hydrogen high 后作为备选；12 条车道的首选都不变。
- 升级：`npm i -g omnilane@0.63.5`。

## v0.63.4 新功能

- **升级后请执行 `omnilane resign`：**获批的评分政策快照已换为 `aa-v5.0.1-2026-11-18-v1`（新增 10 项 `gpt-6.2-astra` 与 `gpt-6.2-sol` 实测行），派工前须更新主机传输证明（未变动的既有证明会自动沿用，新增的 10 项 `codex` 行须完成探测）。
- **新增 GPT-6.2 Astra 与 GPT-6.2 Sol（0.63.4）：**`aa-v5.0.1-2026-11-18-v1` 收录 OpenAI `gpt-6.2-astra` 实测分数 **62／62／60／57／46**（`max`／`xhigh`／`high`／`medium`／`low`，每百万输入／输出 token 为 `$8/$40`）与 `gpt-6.2-sol` 实测分数 **57／56／55／53／41**（每百万输入／输出 token 为 `$2/$10`；两款均拒绝 `none` 推理强度），并保留既有 GPT-6 与 GPT-6.1 配置行。
- **升级四条通道首选与 CI 加固（0.63.4）：**`hardest-coding`、`long-context` 与 `consult` 首选升为 `codex gpt-6.2-astra xhigh`（Gemini 4 Carbon High／Low 保持 `hardest-coding` 第 2、3 位），`bulk-mechanical` 首选升为 `codex gpt-6.2-sol medium`（53 分、每题 3.1 分钟、指数成本 `$405`），并将非 `max` 的 GPT-6.2 行加入 `hard-judgment`、`taste-final`、`ui-draft` 与 `fast-agentic` 备援链；CI 同步并行运行 Python 矩阵，并要求浏览器测试实际运行后才可通过（#202）。
- 升级：`npm i -g omnilane@0.63.4`。

## v0.63.3 新功能

- **升级后请执行 `omnilane resign`：**获批的评分政策快照已换为 `aa-v5.0.1-2026-11-17-v1`，派工前须更新主机传输证明。
- **AA 快照更新（0.63.3）：**Gemini 4 Argon Medium 新增实测分数 48（原始分数 47.60），替代原先的保守上限 50；Argon Low 仅限显式指定的上限同步改为 48。Carbon 与 Argon API 单价下调 50%，每百万输入／输出 token 为 `$2/$10`；Hydrogen xhigh 补上 `mlcrOverall` 0.211。
- **更新两条通道的顺序（0.63.3）：**Argon Medium 排在 `ui-draft` 第 2 位，并接在 `hardest-coding` Gemini 尾部的 Hydrogen High 之后。各通道首选不变，仍须通过主机传输证明及调用者分数上限检查。
- 升级：`npm i -g omnilane@0.63.3`。

## v0.63.2 新功能

- **取消与超时清理会停掉替身辅助进程（0.63.2）：** 辅助进程在处理 TERM 时启动替身，现在会在两秒窗口内按该任务的专属标记重新扫描，最后再补一次 KILL；KILL 必须在新扫描中看到相同的 PID 与启动时间才会发送。`reaped` 统计的是清理期间见到的不同进程身份，`remaining` 是最后一次观察。车道与策略都没变，不需要重新签名。
- **清理中断状态（0.63.2）：** 监督进程在清理前先记录 `reaped=unknown remaining=unknown`；如果清理途中被终止，状态保留 `unknown`，而不是过期数字，`unknown` 也不代表零。
- 升级：`npm i -g omnilane@0.63.2`。

## v0.63.1 新功能

- **Antigravity 桌面版身份来源标注（0.63.1）：** 在 Antigravity 桌面版对话中调用时，仍由该对话最新一条已保存的型号行识别；`omnilane whoami` 与派工输出现在会标明“当前轮次绑定未验证”。调用者上下文文件会记录 `identity_source` 区块，并按对话分文件保存，不会覆盖命令行的上下文文件。车道与策略都没有变化，不需要重签。
- 升级：`npm i -g omnilane@0.63.1`。

## v0.63.0 新功能

- **只能显式指定的型号（0.63.0）：** `--vendor gemini --model gemini-pro-orchestrator-g1-pro` 的派工代理分数为 **54 = max(Argon high 50, Hydrogen xhigh 54)**，不是 AA 实测。没有分数的低强度行取同厂商、同型号较高强度中最低的计分行作为上限（Argon medium/low：50）。两类都不进入车道或价值排序，人工豁免也需要主机传输证明。快照 `aa-v5.0.1-2026-11-13-v2` 有 75 行实测与 23 行衍生分数。见[设计与限制](docs/reports/aa-orchestrator-2026-11-13.md)。
- **全车道按 AA v5.0.1 重排（0.63.0）：** 六条价值车道（`hardest-coding`、`bulk-mechanical`、`hard-judgment`、`taste-final`、`ui-draft`、`long-context`）前段采用 `scripts/aa_rebaseline.py value` 完整链，备援尾段保留其余计分行的原有相对顺序；**`bulk-mechanical` 首选由 GPT-6.1 Sol (medium) 改为 GPT-6.1 Sol (xhigh)**，`coding-overflow` 移除未计分的 Kimi／Qwen／OpenCode，`fast-agentic` 因未公布首字延迟保持原顺序。见[全车道重排报告](docs/reports/aa-lane-rerank-2026-11-13.md)。
- **识别 Antigravity 桌面版调用方：** 在 Antigravity 桌面版对话中，`omnilane whoami` 与 `native-context` 会从该对话的本机数据库读出调用方的 Gemini 型号（harness `antigravity-desktop`），委派不再依赖自行声明。只接受有实测分数、可授权的 Gemini 行；非 Gemini 型号一律拒绝，身份可信度与 Codex 的线程 ID 相同，属于主机自述。工具调用中只放 `omnilane` 这一条命令。解析有长度上限，错误信息不回显不可信的字段内容。见 [`docs/native-executor.md`](docs/native-executor.md)。
- **升级后，每台主机先运行一次 `omnilane resign`。** 评分快照换成 `aa-v5.0.1-2026-11-13-v2`；75 行实测分数与执行器都没有变化，现有选择参数证据可以沿用。Orchestrator 与低强度上限选择参数是新项目，本机证明之前（`omnilane resign --vendor gemini`）一律拒绝，人工豁免也一样。
- 重签探测保留 `USER`／`LOGNAME`，修复 Claude Code 2.1.323 及以后在探测环境中误判未登录的问题。
- 升级：`npm i -g omnilane@0.63.0`。

## 📜 版本历程

## v0.62.0 新功能

- **升级后，每台主机先运行一次 `omnilane resign`。** 评分快照换成 `aa-v5.0.1-2026-11-13-v1`；未变更的选择参数证据可以沿用，但新增的 Gemini 4 Carbon、Gemini 4 Hydrogen 选择参数和改动过的两个执行器（`run-openai-compat.sh`、`run-vote.sh`）需要重新取得主机证明；有 Google AI Ultra 的主机请运行 `omnilane resign --vendor gemini`。退出码 **60** 表示通过项已安装，其他项待复查。
- **Gemini 4 Carbon**（high 60、medium 58、low 54；Antigravity 的 Google AI Ultra）纳入计分：high、low 依次领跑 `hardest-coding`，medium 领跑 `ui-draft`。**Gemini 4 Hydrogen**（xhigh 54、high 51、medium 41、low 27）纳入计分；在每条含 Argon 的车道中，Hydrogen high 排在 Argon high 正后方。两者没有传输证明都不会派出，人工豁免也一样；在此之前车道会跳过它们，未指定 `--model` 的 `--vendor gemini` 也一样：本机没有证明、或分数超过调用方上限的同厂商行会被跳过（每跳过一行在 stderr 打印一行），改为检查车道中的下一个 Gemini 行，因此 `hardest-coding`、`ui-draft` 会选中 Argon high，不再被拒。锁定厂商不会跨到其他厂商；显式指定 `--model` 而没有证明时仍会被拒。
- **三层无损任务传输。** 纯 API 供应商发送完整任务，供应商报告超出上下文长度时以退出码 2 加一行说明结束；可读文件的工人超过字节上限时，改为接收经过验证的工作目录文件指针；其他目标在创建任务、线程或目标状态之前就拒绝。详见 `docs/task-transport.md`。
- 安装程序只写入简短的路由区块，已有标记区块时原地替换；`--dry-run` 保持只读。
- Codex 的 `upstream_eof`／`upstream_error` 连接中断与任务失败分开归类（退出码 75），不会自动续跑。收据会打印该任务专用的 `omnilane jobs resume ID` 命令，沿用原来的会话、路由与模式继续执行。
- 升级：`npm i -g omnilane@0.62.0`。

## v0.61.0 新功能

- **升级后，每台主机先运行一次 `omnilane resign`。** 未变更的选择参数证据可以沿用，新增或变更项需要验证。退出码 **60** 表示通过项已安装，其他项待复查；用 `omnilane doctor` 查看，排除原因后再重试。
- 已批准的 AA Intelligence Index **v5.0.1** 快照加入 **Claude Fable 5.2**（需要 Claude Code **2.1.321+**），并将它设为 `hardest-coding`、`hard-judgment` 首选；`long-context` 首选改为 GPT-6 Astra medium。显式指定的原生模型／强度也必须仍有评分；请从 `native-rows.json` 移除已撤回的组合，或使用支持的继承子代理。
- 首次设置改用 `omnilane resign --init`。拒绝消息用通俗语言说明下一步，退出码 20 提供各供应商的 `attention` 指引，doctor／overlay-health 显示沿用与新增／尚未探测项的数量。
- 部分供应商验证失败时，重签名仍保留通过项的可用性；无人值守的待复查有重试上限，遵守重置时间，模型不符则视为确定失败。整批未登录时，第一次探测失败就停止，不重复相同登录失败。
- 升级：`npm i -g omnilane@0.61.0`。

## v0.60.1 新功能

- 此版本无需执行 `omnilane resign`：AA 快照、策略文件与通道均未改变。SKILL.md 有改动（说明如何在 Claude Code 后台运行 `jobs wait`），请重新部署技能到每个运行面。
- 提示截断不再切断 UTF-8 字符：头尾两个切点都移到字符边界，大型中文任务仍是合法的 UTF-8。截断标记改为列出 `original`、`cap`、`dropped` 字节数，截断时 stderr 会输出警告。上限不变。
- `jobs wait --json` 会说明 wait 没有 JSON 模式并列出支持的写法；等待进程被 SIGTERM、SIGHUP、SIGINT 中断时会说明是等待被中断、任务仍在运行。退出码不变。
- `jobs close` 等待退出回执改用单调时钟计时，系统时钟跳变不会让等待提前结束或延长。
- origin 策略读取显式管理自己的文件描述符：只关闭一次，关闭错误不会掩盖原本的失败。
- 升级：`npm i -g omnilane@0.60.1`。

## v0.60.0 新功能

- 此版本本身无需执行 `omnilane resign`：AA 快照与通道均未改变。请重新部署技能，让每个运行面读到新的 SKILL.md。
- `jobs cancel` 与整项任务的 `--job-timeout` 也会结束脱离进程组的任务进程（例如经 `setsid` 启动的），按环境变量 `OMNILANE_JOB_TOKEN` 逐项匹配；`jobs --json status` 会报告 `leftovers`。在任务内启动的派发不再带有该任务的标记。
- 所有 JSON 读取都以显式检查拒绝超过 256 层的嵌套，Python 3.9 到 3.14 结果一致；`aa_retry` 遇到过深输入不再崩溃。
- Runner 修复：单次调用的看门程序只有在看到子进程超过期限仍在运行时才返回 142，否则保留子进程自身的退出码；Gemini（agy）调用受 `--timeout` 限制；Grok 遇到退出码 125 不再重试。
- SKILL.md 说明查看通道候选时以本地覆盖为准。CI 固定 ShellCheck 0.11.0，并测试 Python 3.9、3.12、3.14。
- 升级：`npm i -g omnilane@0.60.0`。

## v0.59.0 新功能

- 升级后，每台主机都要运行 `omnilane resign`，因为 AA 快照已更新。
- AA 快照 `aa-v4.3.2-2026-10-28-v1` 新增六组由 Antigravity 托管的 Claude Opus／Sonnet 5.5 评分配置，评分行总数为 136。现有分数和通道保持不变；新增配置需要在各主机本地探测。
- 作业在发送信号前核对进程身份与进程组成员，拒绝不安全的取消；`ps` 被拦截时报告状态未知。缺少新版监工元数据的旧作业无法用这种方式取消。实时关闭会在期限内等待，并修复完成／移除竞态与退出文件写入问题。
- 工人禁止嵌套派工、保留 `task.txt`，并清理已跟踪的提示副本。Codex work 作业在工作目录内使用私有临时目录，并可选用经过验证的供应商请求头；另修复实时收件箱处理与 Bash 3.2 的失败退出。
- `goal status` 在收件箱送达后仍保留完成时间与结果尾段；已消费记录保留 14 天，不再只保留最新 200 条。
- 加快长文本 JSON 转义，并保持与区域设置相关的输出不变。另修复 Python 3.9／3.10 主机配置解析、重试诊断、自执行统计、完成记录格式检查与重签名登录错误分类；详见 CHANGELOG。
- 来源批准保留带注释的签名标识符，团队范围的批准提示会说明其适用范围。原生作业读取器打印结果时不再持有锁。
- 升级：`npm i -g omnilane@0.59.0`。

## v0.58.0 新功能

- 升级后，每台主机都必须运行 `omnilane resign`，因为 AA 快照已更新。
- AA 快照 `aa-v4.3.2-2026-10-27-v1` 新增 GPT-6.1 Terra 的六个推理档位评分，评分行总数为 130。Terra 加入部分通道的备选顺序；现有分数和各通道首选保持不变。
- 修复派工拒绝信息、Codex 实时会话、调用方身份读取、结果规范化，以及状态文件与 overlay 文件解析的多项问题；清单见 CHANGELOG。
- 升级：`npm i -g omnilane@0.58.0`。

## v0.57.0 新功能

- 升级后，每台主机都要在终端跑一次 `omnilane native-context --install`；从 0.56.0 升级的主机，因为 AA 快照换版，还要在图形终端跑一次 `omnilane resign`。
- `omnilane native-context --install` 会记下各执行环境自身配置的起始模型；派工读不到调用方身份时（例如 Codex 只读沙箱），无需额外参数即可回退到继承式工人。
- 仅因读不到调用方身份而被拒的车道派工，只要 `--native-context` 文件写明调用方模型，就会回退到 `--inherit` 交接；不会猜测身份。
- 每次车道拒绝都会打印一行 `omnilane refusal:` 摘要，并把证据存到 `$OMNILANE_HOME/refusals/`。
- `omnilane self-exec record` 与 `omnilane stats self-exec` 记录并统计主控在拒绝之后自己完成的工作。
- `codex/gpt-5-4-mini` 回到评分表（没有车道使用）；`routing.yaml` 未改动。
- `omnilane resign` 在启用 advisor 工具时，不再把正常的 Claude 选择器误报为 `model-mismatch`，也会保留被搁置厂商的失败探测输出。
- 升级：`npm i -g omnilane@0.57.0`。

## v0.56.0 新功能

- 从 0.55.0 升级后，请在图形终端运行一次 `omnilane resign --vendor gemini`，因为 `run-gemini.sh` 已更新。
- Gemini 任务不再被静默截断：macOS 和其他非 Linux 平台超过 180,000 字节、Linux 超过 130,000 字节时，会在启动 agy 前以 rc=2 明确失败，`task.txt` 保留完整输入。
- 配额预检会在最新的 Codex 每周用量达到默认 90% 阈值时，为符合条件的通道调度改道，明确指定的目标和现有会话续接则保持原路由。
- 未知模型名称会列出已注册的别名，并提示运行 `omnilane list`。
- 实时会话的单次调用超时，只有在所有轮次都已完成、最终输出可用，且没有待处理输入、后续活动或转发失败时，才会改判成功。
- Grok 4.6 从路由退役，Gemini 3.6/3.7 Flash 选项从 configure 移除。
- 修复实时会话的关闭期限处理，让关闭期限测试可在干净的工作副本中单独运行。
- Gemini 的 advise 模式现在可以读取派工目录以外的文件，私密的凭证与会话路径除外。
- 升级：`npm i -g omnilane@0.56.0`。

## v0.55.0 新功能

- 从 0.54.0 升级时，需要在图形终端运行一次 `omnilane resign`（AA 快照已更新）。
- Gemini 4 Argon（High）加入评分表与车道，排在 Gemini 3.8 Flash 前；仅使用 Antigravity 的主机会优先使用它，现有默认值与其他模型顺序保持不变。
- AA 快照 `aa-v4.3.2-2026-10-14-v1` 已于 2026-10-18 获操作者批准，各主机仍需单独完成传输验证。
- 修复后台任务超时回执与进程退出的竞态；`which-bin` 保持只读，不写入 Python 字节码缓存。
- 升级：`npm i -g omnilane@0.55.0`。

## v0.54.0 新功能

- 之后评分表换新快照时，请求参数和可执行文件身份未变的行会自动沿用原有验证；只有新增或发生变化的行需要 `omnilane resign`。本版沿用 0.53.0 的评分表快照。
- API 错误、超时、登录、配额或连接等环境原因造成的探测失败，可用 `omnilane resign --vendor VENDOR` 重试。非交互运行会对每个失败行等待 20 小时；交互运行或加上 `--retry-failed` 可立即重试，不会因此批准签名者变更。已确认的模型或强度不符不会自动重试。
- 派发被阻止时，消息会指出供应商和配置行，附上下一步的完整命令，并说明是否需要图形终端。
- `omnilane doctor` 和 `omnilane doctor --json` 逐行列出未验证配置的请求与观察身份、失败原因、探测时间、证据路径及下一步；证据损坏时也会说明如何恢复备份或重新探测。
- `omnilane resign --daily` 将失败的非零退出码及运行中断保留在本机私有状态中，由 `omnilane doctor` 显示，不依赖 Telegram，也不会自动安装定时任务。
- 升级：`npm i -g omnilane@0.54.0`。从 0.53.0 升级无需重签；从更早的版本升级，仍需在图形终端运行一次 `omnilane resign`。

## v0.53.0 新功能

- 升级后每台主机在图形终端运行一次 `omnilane resign`：评分表快照换成 `aa-v4.3.2-2026-10-08-v1`，重签前所有派发都会被阻止，错误信息为 `transport overlay snapshot mismatch`。
- Claude Haiku 5.5 新增五行评分：max 43、xhigh 41、high 38、medium 34、low 29；Claude Sonnet 5.5（low）以 36 分回到表内，共有 120 行已评分配置。Haiku 的模型标识符与强度已确认，但主机传输仍待探测。
- `taste-final` 首选改为 Claude Sonnet 5.5（xhigh，52 分）。Haiku 5.5 加入较低分数上限的编码、批量、初筛与风格裁决候选；未提升为 `fast-agentic` 候选。
- `resign` 改用新的三位数加法验证响应，不再要求逐字照抄；同时重签的第二个进程以 50 退出；覆盖配置文件不存在或无法读取时以 40 退出，不留下锁文件。
- 前台 Claude 与 Gemini 派发改为单次运行，答案完成后不再等常驻会话超时而以 124 退出；后台派发保留常驻会话。
- `jobs close` 会等待完整的 11 秒；工作进程关闭期间再次收到关闭信号，不再被终止并以 158 退出。
- `jobs rm` 与 `jobs prune --apply` 把任务移到 `${OMNILANE_TRASH_DIR:-~/.Trash}` 下每次运行专属的回收站目录，以 `manifest.tsv` 记录任务标识符与原路径；永久删除留给操作者决定。
- 升级：`npm i -g omnilane@0.53.0`，然后 `omnilane resign`。

## v0.52.0 新功能

- 升级后每台主机在图形终端运行一次 `omnilane resign`：评分表快照换成 `aa-v4.3.2-2026-10-02-v2`，runner 脚本也改了，重签前派发会被拒绝。
- 该快照移除三行 `gpt-5.4-mini` 的 Codex 配置（Codex 在 ChatGPT 账号下拒绝使用），重新评分 GPT-6 Sol 与 Luna 共十二行；`fast-agentic` 改为 GPT-6.1 Sol low 排在 GPT-6 Sol low 之前。
- 新增仅限操作者设置的 `option.grok-macos-work: unconfined`，让 macOS 上的单次 Grok 工作不经隔离运行。默认关闭，开启后各处都会标明。
- `resign` 无法探测某家时，保留其已验证的映射并标记 `pending_recheck`；主机配置损坏时以 40 退出；锚定派发实际运行的可执行文件。`doctor` 在派发解析到的可执行文件与 overlay 固定的不同时报告失败，并比对已安装的技能文件与 checkout。
- 任务新增 `dead` 状态；`jobs close` 最多等待 11 秒；被空闲上限关闭的 live 任务保留结果；runner 的文件一创建就是私有权限。
- CI 除了 Linux，也在 macOS 上运行行为检查。
- 升级：`npm i -g omnilane@0.52.0`，然后 `omnilane resign`。

## v0.51.1 新功能

- 升级后每台主机运行一次 `omnilane resign`；之前漏测新模型的主机（例如经 ssh 重签后的 Sonnet 5.5）只会补测那几行。请在图形终端运行，才能读取 Claude、Gemini、Grok 的登录。
- `resign` 把“这台主机从未探测过的配置”视为漂移，即使可执行文件没变也一样。`--check` 会列出这些配置并以 10 退出。测过但失败的配置不重测；签名者检查、`--approve`、`--trust-adhoc` 不变。
- 安装后仍有未探测的配置时会发出警告并列出名称。
- 升级：`npm i -g omnilane@0.51.1`，然后 `omnilane resign`。

## v0.51.0 新功能

- **升级后每台机器都要运行一次 `omnilane resign`。** 策略文件快照换成
  `aa-v4.3.2-2026-09-30-v1`；旧的传输覆盖文件不再加载，重签前所有派工都会被拒绝。
- Claude Sonnet 5.5 与 GPT-6.1 Sol 已评分；按 2026-09-30 的 AA 数据，通道以性价比优先重新排序。
- Claude 调用方的身份改为从它的会话记录读取（当前的模型与强度；启动参数作为后备；
  `OMNILANE_AA_CLAUDE_TRANSCRIPT=0` 可关闭）。桌面版会话中途换过模型或强度，
  或用 `--model default` 启动的计划任务，都能正确读出。
- 主机声明的原生行：`$OMNILANE_HOME/native-rows.json` 补上主机子代理工具能运行的
  模型／强度组合；`native-context --host-rows FILE`／`--no-host-rows`。
- 升级：`npm i -g omnilane@0.51.0`，然后 `omnilane resign`。

## v0.50.0 新功能

- **升级后每台机器都要运行一次 `omnilane resign`。** 策略文件快照换成
  `aa-v4.3.2-2026-09-27-v1`。
- 按 2026-09-27 的 AA 数据更新策略文件：所有分数不变，AA 重新测量了速度，通道都不变。
  GPT-6 Sol 与 Luna（medium）被 AA 在 2026-09-26 撤下的速度数字，用新的
  `scripts/aa_rebaseline.py fill` 沿用旧值。
- GPT-6 Sol 与 Luna 已验证：Codex 额度重置后，模型代号 `gpt-6-sol`、`gpt-6-luna`
  通过 `resign` 探测。
- 版本号从 0.47 直接跳到 0.50，作为里程碑。
- 升级：`npm i -g omnilane@0.50.0`，然后 `omnilane resign`。

## v0.47.0 新功能

- **升级后每台机器都要运行一次 `omnilane resign`。** 策略文件快照换成
  `aa-v4.3.2-2026-09-23-v2`；overlay 重建之前，模型主控在每条通道都会被拒绝
  （`transport overlay snapshot mismatch`）。GPT-6 Sol 与 Luna 要等 `resign`
  能连到 Codex 才能验证；在那之前，各条链会改派排在它们后面的那一行。
- **GPT-6 Sol 与 GPT-6 Luna 加入策略文件**（Sol 从最高 48 到低 34，Luna 从 37
  到 21），`omnilane configure` 菜单加入两者，另有别名 `GPT-6 Sol`、`GPT-6 Luna`。
- **每条通道改按性价比排序。** 对每个主控上限，链会给出质量接近该上限所能拿到
  的最好一行、且最便宜的那一行。质量攸关的通道只在几乎持平时才换便宜的；
  吞吐量通道的容许范围更宽。所有链都不再包含 max 档。现在
  `hardest-coding` 由 Astra xhigh 领头、`bulk-mechanical` 由 Opus 5.5 medium、
  `triage` 由 GPT-6 Luna high、`fast-agentic` 由 GPT-6 Sol high 领头。
  `scripts/aa_rebaseline.py value` 可以查看每条链背后的选择。
- 升级：`npm i -g omnilane@0.47.0`，然后 `omnilane resign`。

## v0.46.0 新功能

- **升级后请运行一次 `omnilane resign`。** 策略文件快照换成 `aa-v4.3.2-2026-09-23-v1`，而传输覆盖文件绑定的是快照；覆盖文件重建之前，模型身份的派工在每条车道都会被拒，消息是 `transport overlay snapshot mismatch`。在 `resign` 于本机探测过 Opus 5.5 之前，车道会跳过 Opus 5.5 各行，由下一个候选服务。
- **Claude Opus 5.5 加入策略文件与车道**（AA v4.3.2：max 58、xhigh 56、high 54、medium 51、low 42），按各车道自己的测量排入。`hardest-coding` 与 `ui-draft` 由它的 xhigh 领先，`hard-judgment` 与 `taste-final` 由它的 max 领先，后面接它的 xhigh、high；max 进入这两条链是因为在那里明显胜过 xhigh，`hardest-coding` 上 max 没有更高，所以不放。`consult` 的 Claude 位改用它的 xhigh，`live-search` 的 Claude 备用改用它的 medium。以 medium 运行的 Opus 5.5 主控上限是 51，够不到链首那几行。新增别名 `Opus 5.5`；`Opus` 仍指 Opus 5。数字都在 `docs/model-capabilities-2026-09.md`。
- **另外补上 7 个 AA 行的分数**（gpt-5.3-codex、gpt-5.5-instant、gemini-3.5-flash-lite、gpt-oss-120b、gpt-oss-20b），让以这些模型运行的主控有上限可查；它们不进入任何车道。
- 升级：`npm i -g omnilane@0.46.0`，然后 `omnilane resign`。

## v0.45.0 新功能

- **升级后请运行一次 `omnilane resign`。** 分数策略文件换了新快照，而传输覆盖文件绑定的是快照；覆盖文件重建之前，模型身份的派工在每条车道都会被拒，消息是 `transport overlay snapshot mismatch`。
- **分数改用 Artificial Analysis Intelligence Index v4.3.2。** v4.2 与 v4.3.2 是不同的量尺，各家差距也不一样（Fable 5.1 max 57 → 53、Grok 4.6 high 51 → 44、Sol high 48 → 42），所以是整份重新计分，而不是只加一行。上限随之变化：Fable 5.1 max、Fable 5.1 xhigh、Astra max 现在同为 53 分；以前在 `hard-judgment` 什么都派不到的中档主控，现在派得到了。`scripts/aa_rebaseline.py` 会从保存下来的 AA 抽取文件重建策略文件，下次指数改版重跑即可。
- **车道表是重写，不是修补。** 每条车道先说明“这类工作该看哪些测量”，候选再按那些测量由强到弱排列：`hardest-coding` 看高难度终端编码（Terminal-Bench 4.0，顶尖模型还没有做满的那个编码评测），`hard-judgment` 看专家级推理与文档的分析质量评分，`taste-final` 看文档呈现质量评分，`fast-agentic` 看自动化正确率与每步耗时，`long-context` 看较难的那个长上下文评测，`ui-draft` 看图像理解。有八条车道换了首选：`hardest-coding` 由 Astra (xhigh) 领先，`bulk-mechanical` 与 `fast-agentic` 由 Astra (low) 领先，`ui-draft` 由 Astra (high) 领先，`taste-final` 由 Opus 5 (max) 领先，`long-context` 由 Opus 5 (high) 领先，`coding-overflow` 和 `live-search` 一样由 Grok 4.7 领先。每条车道链同时沿着分数往下排，所以无论主控的上限在哪，它第一个派得到的就是它派得到的最好的。Fable max 与 Astra max 不在任何车道链里：xhigh 与它们持平或更好，花费少得多。数字都在 `docs/model-capabilities-2026-09.md`。
- **Grok 服务的每条车道都加入 Grok 4.7**，排在 Grok 4.6 前面，4.6 留在后面：车道会跳过本机尚未验证的候选，所以在 `resign` 探测过 4.7 之前仍由 4.6 服务。带 `--vendor grok` 时不会往下找；在那之前请指定 `--model grok-4.6`。
- **修掉一个失效的备用。** `claude claude-sonnet-5 high` 在旧策略文件下永远派不出去；现在探测通过后即可解析。
- 升级：`npm i -g omnilane@0.45.0`，然后 `omnilane resign`。要用 Grok 4.7，重签时 `grok` CLI 必须处于登录状态。

## v0.44.0 新功能

- **你自己修补过的 CLI 也能无人值守重新签署。** 如果本机有个步骤会在每次更新后修补某家 CLI、再用 adhoc 重新签署，以前签署者检查会把每一次这种更新都拦下来等 `--approve`。现在对该家运行一次 `omnilane resign --trust-adhoc VENDOR`，同一个安装目录里的 adhoc 新版就会和同签署者的更新一样，走每日 `omnilane resign` 自动重签。未签名的可执行文件、换了目录的 adhoc、其他厂商，仍然会停下来等你。信任记录在覆盖文件上，之后任何一家重签都会保留，而且是操作者动作，模型不会执行。四家都适用。
- **登录过期会提示“先登录”，不再说“稍后重试”。** `Failed to authenticate`、`OAuth session expired`、`Invalid API key`、`Unauthorized`、`401` 现在都会把该家标为无法探测，被拦下的消息会提示先登录。
- 升级：`npm i -g omnilane@0.44.0`。若从 0.42.x 升级，另外运行一次 `omnilane resign --record-signers`（见 0.43.0 说明）。

## v0.43.1 新功能

请安装这一版，不要安装 0.43.0。0.43.0 的 `build_overlay.py` 与 `probe.py` 在 Python 3.9 上一导入就会出错，导致该版本上首次安装的覆盖文件创建步骤与 `omnilane resign` 无法执行。其余没有变动，下面 0.43.0 的说明全部适用。升级：`npm i -g omnilane@0.43.1`，然后执行一次 `omnilane resign --record-signers`。

## v0.43.0 新功能

十天之内，0.42.x 有四次把所有模型调用者全部拒绝，每一次都是因为 omnilane 管不到的事实：启动器改了名、runner 脚本改了却没重签、四家厂商 CLI 在同一周各自更新、Codex 定时任务不记录强度。每一件都变成“什么都派不出去”。这一版把它们各自缩小成讲得清楚的结果，最常见的那一种还会自己修好。

- **厂商 CLI 更新了？`omnilane resign`。** 它会找出哪里变了、只重新探测那一家、检查结果、换上去、用一笔真实派工确认，失败就恢复旧的覆盖文件。只有新可执行文件的签署者相同、位置也相同时，才会**无人值守**地重签；其他情况会停下来，打印出你应执行的那一行 `--approve` 命令。先运行一次 `omnilane resign --record-signers`，再把 `omnilane resign` 安排为每天执行，之后 CLI 更新就不再是你的事。已用一次真实的 Codex 自动升级（0.155.0 → 0.155.1）验证：无需批准、映射全部保留、退出码 0。
- **拒绝消息会告诉模型该怎么办。** 每一笔被拒的派工都带着 `failed_gate`、`reason`、`next_command`、`required_caller_effort`，以及 `eligible_lanes`（这个调用者现在*派得动*的通道）。
- **没有记录强度改为缩小范围，不再全拒。** Codex 心跳定时任务会被限制在它那个模型的最低分，而不是每条通道都拒绝。便宜的通道照常可用，贵的会说明需要哪个强度。
- **助手自己的子代理。** `omnilane native-context` 会写出以前必须手写的能力声明文件；`omnilane route --inherit` 规划一个“调用者分身”工人：不经外部 CLI、不看覆盖文件、连调用者身份读不到时也能用，并且诚实标明*不是*该通道的目标模型。已在 Claude Code 与 Codex 桌面版完整跑通。
- **Codex：每次工具调用只下一条 omnilane 命令。** `omnilane whoami; echo $?` 读不到身份，单独的 `omnilane whoami` 读得到。拒绝消息现在会直接这样提示。
- **doctor 能看到搬了家的 CLI**（新版装在旧文件旁边），完全没有覆盖文件时会警告并附上步骤。
- **技能文件与教程重写。** 技能文件现在是模型照着走的五个步骤；这份 README 一步步带你让助手来驾驶 omnilane。
- **限制。** 无人值守重签依赖 macOS 代码签名；在 Linux 上，以及任何没有签名或在本地改过的 CLI，每次更新都会要求你 `--approve`。`--inherit` 还没有在 Grok Build 里跑过，Antigravity 没有提供子代理工具。完整细节见 [CHANGELOG](CHANGELOG.md)。
- **升级。** `npm i -g omnilane@0.43.0`，然后执行一次：`omnilane resign --record-signers`。

## v0.42.9 新功能

- **经启动器带起的 Codex 桌面版。** ChatGPT.app 若通过 codex-profile-switch 启动 app-server，
  进程名是 `codex-modified`；0.42.8 只找名为 `codex` 的进程，会直接跳过它，该会话的每一次派发
  都被拒为 `missing-caller-context`。现在能识别这个名称；同目录的 `codex-code-mode-host` 仍不视为 CLI。
- **实机验收。** 2026-09-13 在经启动器带起的 Codex 桌面版会话执行 `whoami`，退出 0，
  读出 `codex/gpt-5-6-sol-medium (score 46)`，来源是 `codex-modified` 进程。
  升级：`npm i -g omnilane@0.42.9`。

## v0.42.8 新功能

- **Codex 当前轮次身份。** `app-server` 始终忽略启动参数中的模型和强度默认值。
  其他 Codex 启动保留明确的 `-m` / `--model` / `-c model=...` / `--config`；
  未指定模型（包括只指定 profile）时读取当前轮次记录。TOML 模型覆盖需要 Python 3.11+。
- **证据不明就拒绝。** 本进程的当前环境与 Codex 直属子进程的初始环境必须有相同、符合 UUID 格式的
  `CODEX_THREAD_ID`。记录文件在 `$CODEX_HOME/sessions`（默认 `~/.codex`）下按
  `rollout-*-<对话串>.jsonl` 查找，对话串续用后还会有 `rollout-*-<对话串>_<会话>.jsonl`；
  取最后写入的那一个，`session_meta.id` 必须一致。最后一个 `turn_context` 必须包含模型、强度和轮次 ID；
  后面若出现**同一个轮次 ID** 的 `task_complete` / `turn_complete`（读取别名）/ `turn_aborted`，
  就拒绝使用过期身份，并在消息里写出两个轮次 ID，以及该记录多久没有被写入。
- **Codex 沙箱拒绝。** 仍会先查询祖先进程；若在 `CODEX_SANDBOX=seatbelt` 下查询失败，
  `whoami` 会说明进程查询、写入 `~/.omnilane` 和联网都需要在沙箱外重新执行命令。
- **隐私与兼容。** 逐行读取 JSONL，诊断不含消息正文；`whoami` 会报告对话串和轮次 ID。
  不从配置默认值、模型列表、归档或其他对话推断。其他供应商、明确或继承的身份、人类声明
  的优先级不变；`OMNILANE_AA_CALLER_FROM_PROCESS=0` 同时关闭两种读取路径。
- **测试自己清环境。** 测试不再沿用派工工人带进来的 `OMNILANE_AA_*`；在工人里运行时，
  授权者身份与传输对照表的哈希锁定会盖掉各夹具自己的人类豁免，导致 6 个测试失败。
- **实机验收。** 2026-09-12 在 Codex 桌面版实测：新建对话串与续用对话串（原始记录文件
  前一天就停止写入）各跑一次，`whoami` 与 `dispatch.sh --dry-run` 都退出 0，读出
  `codex/gpt-6-astra-xhigh (score 54)`、`"allowed":true`，且没有创建任何任务。
  升级：`npm i -g omnilane@0.42.8`。

## v0.42.7 新功能

- **模型 session 派工不再需要身份文件。** 没给 `--caller-context` 时，dispatch 会沿进程树往上找到最近的厂商 CLI，读取它启动时带的模型与强度。以前不在 omnilane 目录下的 session 会卡在 `missing-caller-context`，把问题丢回给操作者——2026-09-08 与 2026-09-10 就有三个 session 这样停下来。
- **`omnilane whoami`** 会把这个身份打印成 caller-context 文件，读不到时说明确切原因（缺 `--effort`、模型别名、claude 该强度只剩 non-reasoning 行），绝不猜测。
- **比手写的文件更难作假。** 闸门只检查身份文件的格式，不核对它与实际运行的模型是否一致。启动标志由 harness 设置，模型改不了，而且每个 session 各算各的：同一模型分别开 `high` 和 `max`，上限就是 52 和 54。
- **明确指定仍然优先。** `--caller-context` 文件、worker 继承的环境、`--operator-asserted-human` 都优先于自动读取。`OMNILANE_AA_CALLER_FROM_PROCESS=0` 可恢复「只认文件」的规则。
- **被拒时会告诉你出路。** `missing-caller-context` 和重试被拒的消息都改为指向 `omnilane whoami`。
- **`omnilane --version` 恢复正确。** 0.42.6 发版时漏改了 `VERSION`，会报告 0.42.5。
- **升级。** npm 发布后运行 `npm i -g omnilane@0.42.7`。既有的 repo symlink 安装更新检出后确认 `omnilane --version` 即可。

## v0.42.6 新功能

- **「已验证」现在会说明是怎么验的。** 每条 overlay 映射带一个 `evidence_tier`：`billed-model` 是供应商自己说出计费的模型（claude、grok），`client-echo` 是 CLI 记下自己送出的模型（codex、agy），`selector-only` 是 CLI 收下选择器、其余不表态。`client-echo` 是 CLI 自己抄的订单，`billed-model` 是供应商开的收据。
- **只汇报，不拦截。** 派工照旧只看 `runtime_verified`，等级低不会让原本跑得动的车道被拒。已有测试确认三种等级下每个判定都不变。
- **等级跟着证据走，不跟着厂商走。** 本次发布之前的探测会重判为 `selector-only`；哪天某支 CLI 开始汇报计费模型，不改代码就自动升级。
- **`omnilane doctor` 显示分布**，并点名哪几家值得重探。
- **overlay 锚定的是真正在跑的可执行文件。** 过去路径写死在 `build_overlay.py` 里，会无声地锚到没在用的版本——线上 overlay 哈希的是 claude `2.1.263`，但每次派工跑的都是 `2.1.266`。
- **抓到三条已死的车道。** `gpt-5.4-mini` 在 2026-09-07 探测还会过，现在回 HTTP 400——「ChatGPT 账号使用 Codex 时不支持此模型」。签好的 overlay 永远不会发现某条车道在上游死掉，重探才会。那三条移进 `unproven[]` 并附上原因，映射剩 46 条。 现行快照 `aa-v4.3.2-2026-10-02-v2` 已把这三行移到不具权限的 `unknown_configs`，并移除配置菜单别名与探测候选。其他分数和顺序不变（计分行 117 -> 114，Codex 57 -> 54）。快照 ID 已改变，每台主机都必须运行 `omnilane resign`；详情见 `docs/reports/aa-rebaseline-2026-10-02-v2.md`。
- **升级。** npm 发布后运行 `npm i -g omnilane@0.42.6`。既有的 repo symlink 安装更新检出后确认 `omnilane --version` 即可。

## v0.42.5 新功能

- **升级一支 CLI 不再阻断所有厂商。** overlay 的证据项目可带 `vendor` 标签；带标签的项目哈希漂移或文件消失时，只让该厂商降级为 `unknown-target-runtime`。未标签的证据维持全局 fail-closed。
- **`omnilane doctor` 会加载 overlay。** 新增 `transport-overlay` 检查，失败时指出是哪个文件、哪一家厂商，成功时报告各厂商的已验证映射数。
- **探测会记录判定。** `probe.py` 以计费的 `modelUsage` 判断 Claude 响应，并在 CLI 静默改用默认强度时判为失败。`build_overlay.py` 拒签未通过的探测，改记入 overlay 的 `unproven[]`。
- **重建工具纳入版本控制。** `build_overlay.py` 与 `probe.py` 移入 `scripts/lib/`，并接受 `--root`。
- **升级。** npm 发布后运行 `npm i -g omnilane@0.42.5`。既有的 repo symlink 安装更新检出后确认 `omnilane --version` 即可。

## v0.42.4 新功能

- **快速上手现在真的跑得起来。** `omnilane route` 必须知道「是谁在问」,但 60 秒上手漏了这件事,新安装照抄会直接吃到 `missing-caller-context` 且没有任何指引。现在会先用 `OMNILANE_AA_OPERATOR_ASSERTED_HUMAN=1` 表明操作者身分,并说明模型主控该改用什么。
- **命令参考。** `dispatch.sh` 的用法摘要补上 `[--caller-context FILE | --operator-asserted-human]`。

## v0.42.3 新功能

- **纯文档更新。** 路由、评分、闸门与执行器行为均未变更。
- **`--caller-context` 进入快速参考。** 派工命令签名现已列出该参数，并说明模型主控未携带时会在创建作业前被 `missing-caller-context` 拒绝。
- **完整的 caller-context 示例。** 冻结 exact-AA 下行闸章节补充了可直接复制的 JSON 示例，并要求在首次派工前建好，而非被拒后才补。
- **自行查询强度，不要猜测。** 当运行环境只给出模型名称而无强度时，沿自身祖先进程链读取确切标志；应比对整条链，而非主机上第一个同名进程。声明最低分配置是查不到时的退路，而非首选，因为过低的上限会静默关闭车道。
- **两个拒绝码，两种修法。** `missing-caller-context` 表示未提供文件；`runtime-mapping-unverified` 表示目标缺少已验证的本机选择器，须以真实证据支撑的 `--transport-overlay` 条目修正，绝不可通过修改冻结注册表解决。
- **升级。** npm 发布后执行 `npm i -g omnilane@0.42.3`。既有的 repo 符号链接安装可更新检出并确认 `omnilane --version`，无需重跑安装。

## v0.42.2 新功能

- **Grok 强度确实传入 CLI。** 显式的 `low`、`medium`、`high`、`xhigh` 通过 `--reasoning-effort` 传递；Grok 4.6 默认路由指定 `high`。
- **本机映射以证据验证。** 主机本地覆盖文件证明精确 CLI 选择器契约，不调整固定 AA 分数或获准的注册表 SHA。缺失或错误映射仍拒绝派工；实时 ACP 的显式强度在验证完成前仍阻止执行。
- **升级。** npm 发布后执行 `npm i -g omnilane@0.42.2`。现有 repo-symlink 安装更新 checkout 并确认 `omnilane --version`，无需重新安装。

## v0.42.1 新功能

- **修复 CI 测试夹具。** 完整 Python discovery 现在会为旧 routing 与 Grok readiness 测试显式指定 synthetic-human caller；production 的缺失身份拒绝、获准 registry SHA、向下分数闸、重试 lineage 与 skip 断言均保持不变。
- **可移植的 lineage 证据。** encoded-effort Gemini spy 改用可移植的 Python 解释器选择，并验证精确的 `--model gemini-3.8-flash-high` 参数对。AA 覆盖仍为 78 个 scored target、1 个 scored reference-only 项目和 10 个 unknown configuration。
- **补丁版升级。** npm 发布后可运行 `npm i -g omnilane@0.42.1`。现有 repo-symlink 安装只需更新 checkout 并运行 `omnilane --version`；除非有意重新接线，否则不要再次运行 `./install.sh`。GitHub release 与 npm 发布仍相互独立。

## v0.42.0 新功能

- **原生优先执行。** `--executor auto` 只在主机提供精确兼容的能力上下文时使用调用方持有的原生代理；否则保持同一供应商、模型和推理强度走 CLI。原生 handoff 仍是待执行任务，并不代表已经完成。
- **冻结的 exact-AA 向下委派。** 内置 AA v4.2 策略在每次供应商调用前检查当前 caller 与继承上限，生成精确子上下文，并在重试时重新验证。78 个评分配置是策略输入，不表示 78 个配置都可运行。
- **明确的原生复用边界。** 复用现有 Codex 代理要求调用方已确认空闲、允许保留上下文且运行身份完全匹配；容量不足不会把新代理请求静默改成复用。完成记录也不是上游模型身份认证或冷启动容量保证。
- **Codex 完成续验。** `scripts/completion-wakeup.py` 绑定控制线程与任务白名单，记录排程注册，并区分送达和验收。这是定时 heartbeat 轮询，而不是即时推送。
- **封装与升级。** npm 包现在包含 AA 策略、原生／AA／wakeup 辅助脚本以及公开协议文档。npm 发布后可运行 `npm i -g omnilane@0.42.0`；GitHub release 本身不代表 npm 已上架。

## v0.41.1 新功能

- **Astra 默认 xhigh。** `hardest-coding` 与 `hard-judgment` 的 Astra 默认改用 `xhigh`；需要时可明确指定 `--vendor codex --effort max`。供应商顺序与其他模型的推理强度保持不变；这不代表已实测节省 CLI 订阅额度。

- **Python 3.9 兼容性。** Agy 工作目录策略的建立与清理改用 `Path.lstat()`，保留符号链接、inode 和并发替换保护。
- **隔离 CI 测试数据。** 严格 doctor 验收补齐明确启用插件与目录来源设置；设置缺失、停用或路径不匹配时仍会失败。
- **可移植的离线 CI 测试数据。** 测试移除对操作者 HOME 的依赖，采用跨平台权限模式检查，并按实际平台验证 Linux／macOS 的实时任务限制。
- **Bash 3.2 的 Gemini 任务。** 保护空任务参数展开，同时保留 `set -u`、非空续接参数以及现有模式与权限策略。
- **有时间上限的 Codex 实时关闭。** FIFO 背压与部分写入会保留字节顺序及未发送尾段，供限时关闭排空处理；若执行器提前退出，已接受但尚未转发的排队输入仍会保留并报告失败，不会静默丢弃。其他供应商沿用原有转发路径。
- **npm 上架后升级。** 运行 `npm i -g omnilane@0.41.1`，或更新 checkout 后再次运行 `./install.sh`。npm 单独发布，GitHub 发布不代表 npm 已上架。

## v0.40.0 新功能

- **区分模式并修复 Grok 网页工具。** advise 只读并保留支持的原生搜索；work 限于明确的 `--workdir` 且关闭代理工具网络；sysops 每次显式启用完整权限。Grok 完整单次 `plain` advise 已取得真实搜索、抓页和写入拒绝证据；macOS work 与受限实时模式仍保留前置检查。
- **Codex 与 Grok 显式实时会话。** Codex work 与 Grok sysops 作业可用 `--background --live` 继续发送消息并显式关闭；Codex／Grok 自动派发仍保持单次执行，Claude／Gemini 保留原有自动实时行为。Grok advise 因 ACP 没有可强制执行的只读边界而拒绝 `--live`。
- **有界且可观测的关闭流程。** 能识别 EOF 的能力探测、每项作业的不可变 worker 快照、解释器／SHA 来源、关闭期限与进程组清理，可限制卡住或被终止的实时作业，但不宣称操作系统沙箱隔离。
- **AA 驱动的模型覆盖。** 12 条通道默认值已纳入 Fable 5.1、GPT-6 Astra 与 Gemini 3.8 Flash，同时保留现有供应商和显式模型覆盖。日期化 AA v4.2 覆盖快照记录 643 个榜单配置；模型出现在目录中不代表运行环境已验证支持。
- **升级。** 运行 `npm i -g omnilane@0.40.0`，或更新 checkout 后再次运行 `./install.sh`。

## v0.33.0 新功能

- **四厂商线程派发。** `--thread NAME` 可让固定厂商、模型、effort 与工作
  目录的 Claude、Codex、Grok 或 Gemini 对话跨前台或后台单次作业延续；
  direct-API 厂商、`exec`、实时模式与固定值冲突都会以清晰的退出码 2 提示停止。
- **线程状态管理。** `jobs.sh threads`、`threads show NAME`、`threads rm NAME`
  可列出、查看或删除本地线程状态。

## v0.32.0 新功能

- **基于 AA 2026-09 快照全面重评路由。** Fable 5.1 和 Gemini 3.7 Flash 进入默认表，数据集中在新的日期化文档。
- **模型目录同步当前 CLI 接口。** 加入 Fable 5.1，移除 agy 已下架的 Gemini 3.5 Flash 项，并同步投票器。
- **Opus 5 仍可使用。** 它保留在 `long-context`，也能通过 `routing.local.yaml` 覆盖任意通道。

## v0.31.0 新功能

- **目标预算默认不设上限。** `budget_jobs` 和 `budget_seconds` 现在以 JSON `null` 保存并显示为 `unlimited`；此前隐含的 8 个任务和 900 秒上限已移除。只有使用 `--budget-jobs N` 或 `--budget-seconds S` 才会启用硬性上限；重复失败保险丝不是预算，默认仍然启用。
- **管道中的目标状态不再误报失败。** `omnilane goal status` 的消费端提前关闭管道时，现在会以状态码 0 退出，而不是触发 `BrokenPipeError`，因此 `| head` 和 `| grep -q` 可在 `pipefail` 下正常工作。

## v0.30.0 新功能

- **目标台账。** `omnilane goal open` 创建默认不限制作业数量和秒数的目标台账；`goal dispatch` 会在每个作业运行前检查调用方设置的作业数量或总耗时上限，以及默认启用的重复失败熔断器。`goal note` 保留调用方叙事，`goal status` 显示预算和每个作业记录，`goal close` 会写入 `goals/<id>/report.md`。
- **循环由调用方负责。** 打开目标的会话或用户负责选择、派发、审阅和收尾；omnilane 不会运行内置的规划模型。
- **doctor 检查。** `omnilane doctor` 现在会检查目标编排功能。

## v0.21.0 新功能

- **显式选择会话模式。** 可使用 `dispatch --live` 要求常驻会话，或用 `--single-shot` 强制单次派发；对不支持实时会话的供应商，`--live` 会立即失败并列出可用供应商。
- **Gemini 加入实时邮箱。** Gemini 通过 `agy` 流式协议加入常驻实时任务，与 Claude 并列支持。
- **实时任务的空闲上限。** `--idle-timeout N` 会自动关闭无人处理的实时会话，并在关闭原因与 `meta.json` 中保留超时信息。

## v0.20.0 新功能

- **Foreman 完成收件箱。** 后台派发完成后会写入私有完成记录，内置 Claude
  Code 插件会在 Foreman 的下一次提示中递交匹配记录。输出尾段已做提示注入防护：
  移除控制字符及 `U+2028`／`U+2029`，并将工作器输出框为缩进数据。
- **可安装的 Claude Code 插件。** `.claude-plugin/marketplace.json` 使用自指
  来源，已发布的 npm tarball 也包含 `hooks/`、`skills/` 和
  `.claude-plugin/`。
- **Claude 实时邮箱。** 常驻后台 Claude 作业可在运行时接收消息，并写入
  `events.jsonl`。操作方式请见 [📬 实时邮箱](#-实时邮箱)；其他供应商会明确
  降级为单次模式，并留下 `stderr` 与 `mode-notice.txt` 通知；`jobs.sh wait`
  最后会输出 `done exit=N`。
- **Foreman 会话身份。** `SessionStart` hook 会将 Claude `session_id` 绑定到
  PID 与启动时间，避免 PID 重用误判。派发会沿父进程向上查找，将
  `foreman_session` 写入 `meta.json` 与完成记录；收件箱优先按会话匹配，旧记录
  才回退至 `workdir`，避免同一 repository 的两个 Foreman 互取通知。

## v0.15.0 新功能

- **流式保留 Codex 进度证据**：`codex exec --json` 会将 JSONL 事件逐条写入
  `out.txt.progress.log`，即使超时也会留下最后执行到哪一步。`out.txt` 与任务列表显示保持不变。
- **超时诊断回归证据**：超时提示明确说明它本身不足以判定原因，提供三步检查清单，并说明空的
  进度日志不是 Codex 从未推进的证据。
- **直接给出 rollout 记录位置**：超时输出会根据第一条进度事件的 `thread_id`，打印
  ${CODEX_HOME:-$HOME/.codex}/sessions 下对应 `rollout-*.jsonl` 的绝对路径，便于查看
  被中断而未回报的完整对话历程。

## v0.14.0 新功能

- **基于证据的路由建议**：`jobs recommend` 与 MCP `jobs_recommend` 只读取公开作业元数据，并且不会自动修改路由。
- **可选的真实能力探测**：`doctor --probe V` 与 MCP `provider_probe` 仅在明确请求时调用供应商，报告不包含回答正文。
- **Live Board 历史搜索、筛选与导出**：支持最近 50 条作业，并且只导出当前可见的公开元数据。
- **固定质量／成本基准**：`omnilane benchmark` 默认只做 dry-run，`--run` 才实际调用供应商。
- **严格安装验收**：CI 在隔离环境执行 `doctor --strict --json`，并修正 macOS／GNU `stat` 权限检测差异。

## v0.13.0 新功能

- **`long-context` 改用 AA-LCR 排序**——那是 Artificial Analysis 的长脉络推理基准,
  量的正是这条通道的工作。Gemini 3.1 Pro 在该榜领先两个备援,因此它的第一顺位
  从「未复审」升格为「有据」。
- **这条通道原本的建议是反的,已移除。** 它原先要人把多跳整合改派给 Claude 候选,
  依据是上一代模型的二手数字;以第一手当代数据看,Claude 反而是三个候选里最弱的。
  备援因此换位,GPT-5.6 Sol (high) 排在 Claude Opus 5 (high) 前面。
- **`release-audit --require-tag` 会标出没有 GitHub release 的 tag。** 只警告不中断,
  `gh` 缺席或离线时自动跳过(CI 仍可跑),且只看最近几个 tag。
- **范围注记:** AA-LCR 测的是 10k–100k token 的文件,所以它能定「长文整合谁强」,
  定不了 1M 的行为。GPT-5.6 Luna 在该榜居首且便宜得多,**刻意不升**——这条通道的
  招牌工作是 1M 扫读,而该基准涵盖不到。

## v0.12.0 新功能

以下保留当时版本的历史说明。当前三种模式的契约以[模式](#-模式)为准，包括 0.40.0 独立的完整权限 sysops 策略。

- **`hardest-coding` 的 Sol 从 `max` 降到 `xhigh`**——在 AA 分档位的 Coding Index
  上,Sol 的 xhigh 不但胜过自己的 max,也胜过所有 Claude 档位,成本还少约三分之一。
  这类工作超过 xhigh 之后,多加的 effort 买到的是过度思考,不是正确率。
- **`fast-agentic` 改由 GPT-5.6 Luna 领头**,Gemini 3.6 Flash 退居第二。Luna 在 AA
  的 Agentic Index 上大幅领先 Flash,而且 2026-07-30 降价后每任务成本只剩零头。
  Flash 只剩吞吐量优势——若你的循环受延迟限制,可在本机覆写把它调回第一。
- **lane 注释不再放数字。**`routing.yaml` 只说明每条排序「为什么」成立;所有分数、
  价格与吞吐量连同取数日期,一律放在 `docs/model-capabilities-2026-09.md`。数字过期
  不再需要动路由表。
- **新增 value profile**(在 `routing.local.yaml.example`):用约一个 Intelligence
  Index 分数,换每任务成本降三到四成。
- **新增 `--mode sysops`**——等于 `work` 拿掉 vendor 沙箱,用于沙箱会挡掉的服务操作。
  它会把整台机器的访问权交给工作端,因此只能逐次指定,永远不能设成 lane 默认值。
- **价格与基准数据刷新**至 2026-07-30 OpenAI 降价后的版本,并记录 AA 的 Coding Index
  **不是** Coding Agent Index——两者成分完全不同,数值却会撞在一起。

## v0.11.0 新功能

- **Live Board 提供五种语言** —— 英文、日文、韩文、繁体中文与简体中文。首次加载依
  浏览器语言决定，可用标题栏的切换器覆盖，选择会记在本地。标题、搜索提示文字、
  筛选按钮、空状态与错误状态、内容标记，以及屏幕阅读器会朗读的 `aria-label` 全部
  涵盖，`<html lang>` 也跟着切换。
- **作业状态有翻译，但读取状态的地方不受影响** —— `state-` 的 CSS class 仍是原始值，
  状态配色不变；搜索索引同时收录两种写法，输入 `running` 或译文都能找到同一条作业。
- **路由没有任何变更。** 派发行为与 v0.10.4 相同。

## v0.10.4 新功能

- **`long-context` 不再把多跳任务指向错的模型**——这条通道原本自称长文*整合*,
  首选却是 Gemini;但公开的百万 token 多针分数显示 Claude 领先约三倍,Gemini
  强的是单针检索。通道说明已改为扫读与检索,跨来源整合请改用 Claude 候选。
  排序刻意不动:那批证据是二手且测的是上一代模型,不足以移动已发布的默认值。
- **Coding Agent Index 不再被当数字引用**——同一个模型在不同版本与 harness 下
  读出 80、78、67 三种值。现在只用来看排序,并记录每个观测值的出处。
- **`taste-final` 补上写作专项证据**——此前完全靠不测文笔的通用与 agentic 指标
  排序。已加入 EQ-Bench Creative Writing v3、EQ-Bench Longform 与 Lech Mazur
  三个榜,全部取自发布者第一手。
- **补上逐档位成本与吞吐**,说明默认为何用 `xhigh`:拿到与 `max` 相同的指数
  分数,每任务却便宜 30-53%。

## v0.10.3 新功能

- **五种语言的 README 全面重整**——文档开头改成先讲清楚「这是什么、我为什么会
  想要它」,版本历程全部收拢到最下方,不再打断开头的介绍;新增常见问题,回答
  一直被问到的几件事:是不是每家订阅都要有、代码会被送去哪、为什么默认表没有
  Fable 5、为什么用 `xhigh` 而不是 `max`、首选 CLI 没装会怎样、被派工的模型会不会
  改文件。
- **修复:插件清单的版本号没跟上**——`plugin.json` 与
  `.claude-plugin/plugin.json` 在 0.10.1、0.10.2 发布后仍写着 `0.10.0`,导致插件
  安装显示错误版本。
- **修复:`routing.local.yaml.example` 还指着已退场的模型**——起手配置里的
  `claude-opus-4-8` 全数改为 `claude-opus-5`(并按通道给对应档位),Gemini 3.5
  Flash 候选改为 3.6 Flash,与 0.10.0 以来的默认值一致。
- **对照原始资料修正智能指数数字**(`docs/model-capabilities-2026-09.md`):
  那是指数点数不是百分比;补上 AA-Briefcase / GDPval-AA v2 对照,并记下两项与
  默认值相反的结果:Fable 5 在事实知识领先、GPT-5.6 Sol 在呈现质量领先。

## v0.10.2 新功能

- **`hardest-coding` 与 `hard-judgment` 的 Claude 档位由 `max` 降为 `xhigh`**,
  对齐 Anthropic 对 Claude Opus 5 的官方建议:编码与 agentic 工作从 `xhigh` 起跳,
  `high` 是其他吃智力任务的下限,`max` 保留给正确性重于成本的场合。要拉回去用
  `omnilane configure set <通道> "<配置>"`。
- **修掉两条死的 CHANGELOG 比较链接**——它们指向从未发布的 `v0.10.0` tag。

## v0.10.1 新功能

- **默认路由加入 `claude-opus-5`**:成为 `hard-judgment`、`taste-final` 第一顺位,
  也纳入最高难度编程任务的备选。
- **`omnilane configure` 已扩展全部 13 个提供商**:共 106 个可选模型,完整收录
  Codex、Claude Code、Grok Build、Antigravity 实时列表,并加入已验证的
  OpenRouter／OpenCode 快捷项;仍可用 `c` 输入自定义模型 ID。

<details>
<summary>旧版本(v0.10.0 以前)</summary>

## v0.10.0 新功能

- **Gemini 3.6 Flash 默认路由**——`fast-agentic`、`triage`、`bulk-mechanical`
  的 gemini 候选(与 `Gemini Flash` 别名)改用 Gemini 3.6 Flash:输出 token
  更少、输出单价更低、Artificial Analysis 实测输出速度第一。
- **证据重审计**——路由注释、模型能力笔记与 Gemini 价格表对官方来源刷新。

## v0.9.1 新功能

- **修复**:`configure set` 不再删除 `routing.local.yaml` 中手写的注释——
  只改写自身的戳记行与被替换的 lane。

## v0.9.0 新功能

- **新增 5 个 OpenAI-compatible direct-API vendor** — `deepseek`、`zai`(GLM)、`mistral`、`groq`、`cerebras`,与 `openrouter` 同为免 CLI 通道(curl 加一把 `<VENDOR>_API_KEY`);`lib/common.sh` registry 一行即加一个。详见 [`docs/model-capabilities-2026-09.md`](docs/model-capabilities-2026-09.md)。
- **fish shell 补全** — `omnilane completion fish | source`。

## v0.8.3 新功能

- **MCP server** — `omnilane mcp` 启动零依赖的 stdio MCP server,任何支持
  MCP 的宿主(Claude Code、Codex、Gemini CLI、Cursor、OpenCode……)无需安装
  skill 即可发现并调用 omnilane:提供 `route`、`jobs_status`、`jobs_result`、
  `list_lanes` 四个工具。`route` 默认只读 advise 模式;work 模式必须明确
  指定 workdir。

## v0.8.2 新功能

- **`openrouter` vendor** — 只需 `curl` 加一个 `OPENROUTER_API_KEY`,
  即可直连 OpenRouter API 派工:任何 omnilane 安装都能访问数百个
  托管模型,无需再装任何代理 CLI。仅限 advise/consult(不能改文件,
  work 模式会明确报错指路),模型 slug 必填,例如
  `dispatch.sh --vendor openrouter --model anthropic/claude-sonnet-5 consult "..."`。
- **`opencode` vendor** — 通过 OpenCode 多供应商聚合 CLI 无头派工
  (`opencode run`)。advise 模式锁定内置只读 `plan` agent;work 模式
  用 `--auto`。加入默认 `coding-overflow` 链作为最后回退。

## v0.8.1 新功能

- **Claude Code 插件开场自动载入路由提醒** — 插件新增 `SessionStart`
  hook(`hooks/hooks.json`),在会话开始(`startup|resume|clear`)时自动
  注入路由提醒,安装插件即生效,无需修改 `~/.claude/CLAUDE.md`。其他
  CLI 仍使用 `install.sh` 的指令文件提醒。

## v0.8.0 新功能

- **两个新派工 vendor** — `kimi`(Moonshot Kimi Code CLI)与 `qwen`
  (Alibaba Qwen Code CLI)加入,沿用统一 runner 契约:advise 只读、
  work 自动批准、剥除 API key 环境变量改用 CLI 自身订阅登录、空输出
  视为失败。可用 `--vendor kimi|qwen` 直接指定。
- **coding-overflow 新增备选链** — 额度溢流道改为 grok → kimi → qwen
  再到 `off`,三家装任一家即可用。runner 以假可执行文件完成契约测试;
  欢迎反馈真实模型实测结果。

## v0.7.1 新功能

- **路由表更新(2026-07 模型数据)** — hardest-coding 首选改为 GPT-5.6 Sol
  **max** 档位:Artificial Analysis Coding Agent Index v1.1 测得 Sol (max)
  80 分为当前最高,替换旧的「xhigh 胜 max」快照。
- **Claude 备选升档** — hardest-coding 与 hard-judgment 的 Claude Opus 4.8
  备选改为 **xhigh**,依 Anthropic 官方对困难任务与长时间工作的建议。

## v0.7.0 新功能

- **先预览再派工** — `--dry-run` 打印完整解析后的派工计划(vendor、模型、
  模式、超时、副作用判定),不调用模型、不创建作业状态。
- **版本化 JSON 自动化** — `--list`/`--explain`/`--validate` 与
  `jobs list|status|result|stats` 都提供 `--json` 信封;另有只读 `jobs wait`、
  `jobs audit`,以及带可复现 manifest 的离线 `omnilane release-audit` 发布审计。
- **本地作业一条龙** — `jobs tail` 查看实时输出、`jobs retry` 以 fail-closed
  方式重派已完成作业、`prune --older-than` 按时间清理,`--help` 覆盖所有命令。
- **安装与补全更安全** — `install.sh --check`/`--dry-run` 只读报告漂移,
  `omnilane completion bash|zsh` 提供安全的 tab 补全,并修复五个 macOS 自带
  Bash 3.2 崩溃。

## v0.6.0 新功能

- **离线理解并验证路由** — 使用 `--explain` 查看每个备用候选，或使用
  `--validate` 检查完整生效路由表；都不会调用模型或创建作业状态。
- **用机器可读数据观察本地状态** — `jobs.sh stats` 提供有界统计，
  `omnilane doctor --json` 提供健康检查，同时不会泄漏任务或结果正文。
- **在 Live Board 比较两条作业** — 将一条已加载作业固定为仅存在于内存中的
  参考快照，并排比较模型路径与公开结果。
- **让锁恢复更安静** — 所有者文件在检查与读取之间消失时，不再泄漏容易误判的
  缺失文件诊断，同时保持 fail-closed。

## v0.5.1 新功能

- **在非 Git 目录使用 Codex work** — 普通文件夹仍完整支持；Omnilane 不要求，
  也绝不会自动执行 `git init`。
- **干净停止非 Git 卡死** — 未设置整体上限时，解析后的单次看门狗会自动成为
  进程组保险丝，同时保留手动 timeout 的优先级和退出码语义。
- **让版本显示可信** — `VERSION` 现在统一提供给 `omnilane --version` 和两份
  plugin manifest，CI 会检查变更记录和五种语言 README 是否一致。

</details>

## 参考资料

## 覆盖文件验证与重试细节

仅更新评分表快照时，调用参数和可执行文件身份未变的行会自动沿用探测证据；分数或日期变化立即使用新上限，无需运行 `omnilane resign`、图形登录或联网，也不改写覆盖文件。只有新增或参数合约、可执行文件身份变化的行需要 `omnilane resign --vendor VENDOR`；拒绝消息指出行及是否需要图形终端。软件包包含可信来源快照时，旧格式 1 可直接使用；未知的更早来源先用 `omnilane resign --check` 检查。首次配置使用 `omnilane resign --init`，签名者审批规则不变。每日任务使用 `omnilane resign --daily`（或 `bash scripts/resign-daily.sh`）：失败保留非零退出码，本机私有记录由 `omnilane doctor` 显示，不依赖 Telegram，也不会自动安装定时任务。

环境原因（API 错误、超时、登录、配额或连接问题）造成的失败，可用 `omnilane resign --vendor VENDOR` 重试。非交互运行会在每行失败后等待 20 小时；交互运行或 `omnilane resign --retry-failed --vendor VENDOR` 会立即重试。重试标志不会批准签名者变更。失败证据及时间戳是否存在都受完整性保护；记录被修改或删除时会报告问题，不会重试。

过期证据通过同一套缺失行补测流程刷新，不会重新探测正常的行。模型或强度不符属于已确认的问题，即使加上 `--retry-failed` 也不会自动重试。请运行 `omnilane doctor`，检查记录的请求以及 CLI 和供应商路由，修正原因后再安排新的验证。下方版本说明描述各次发布时的行为；当前安装以本节为准。

## 🤖 让你的 AI 助手来驾驶 omnilane

助手（Claude Code、Codex、Grok Build 或 Antigravity）会读取一份技能文件，里面教它怎么选通道、怎么派工。每台机器做一次，共四步。

### 第 1 步：把技能交给助手

`./install.sh` 会为它找到的每个 CLI 建好链接。手动做法：

| 助手 | 做法 |
|---|---|
| Claude Code | `claude plugin marketplace add <本仓库路径>`，再 `claude plugin install omnilane@omnilane`（同时提供 `/route`、`/route-jobs` 和完工收件箱）；或把 `skills/omnilane` 链接到 `~/.claude/skills/` |
| Codex | 把 `skills/omnilane` 链接到 `~/.codex/skills/` |
| Grok Build | `grok plugin install <本仓库路径> --trust` |
| Antigravity | [构建、严格验证并安装独立插件](docs/antigravity-plugin.md) |

### 第 2 步：证明一次“每个 CLI 真的会选到你指定的模型”

模型来派工时，只能派给这台机器**证明过**的目标：例如 `codex -m gpt-6.1-sol` 真的运行的是 Sol。这份证明是一个本地文件，叫**传输覆盖文件（transport overlay）**。安装包里不会附带。没有它，每条通道都会用 `runtime-mapping-unverified` 拒绝模型调用者，`omnilane doctor` 也会警告 `no overlay configured`。

请在普通的桌面终端里创建。（通过 ssh 登录的会话读不到 CLI 登录用的钥匙串，会把每一家都报告为未登录。）

```bash
omnilane resign --init
```

首次安装须在交互式终端中执行；已有覆盖文件或同时使用 `--daily` 时会拒绝。命令会验证探测结果和实际派发、记录首次信任的签名者，并在备份 `local.sh` 后保留原有设置、加入覆盖文件路径。不安全的签名或签名者变化仍会被拒绝。[手动备用步骤](docs/transport-overlay.md#first-installation)。

未登录的那一家会被标为 `unprobeable`，只是保持未验证，其他家照常可用。

### 第 3 步：让这份证明自己保持最新，不用你动手

覆盖文件用哈希值钉住每个 CLI 可执行文件，而**这些 CLI 会自己更新**，常常一周一次。更新之后，那一家的通道就会被拒绝，直到覆盖文件重新签署为止。先运行 `omnilane resign --check --json`，查看下一次运行预计对每家供应商发送多少次请求。可执行文件发生变更时需要对该供应商进行整批扫描。已批准的注册表更新可将有效证明延续下去，包括对修订后分数说明的本地复核结果。新的请求参数或 effort 需要各自独立探测。`omnilane resign` 在发布暂存覆盖文件前会先以一笔真实派工验证。迁移中断后，符合条件的通过证明可在 20 小时内复用。[请求次数与重试规则](docs/transport-overlay.md#request-budget-and-resumption)

`--init` 已自动记录首次信任的签名者；只有旧覆盖文件需要由人工操作者另外运行 `omnilane resign --record-signers`。原有团队记录会形成官方通道，但当前文件仍须通过 Apple 证书链、团队、标识名称和解析后安装位置的检查。只有自签记录、没有操作者信任的旧文件，不会因升级而新增信任。

```bash
omnilane resign --record-signers # 仅限旧覆盖文件，由人工操作者运行
```

如果你自行修补并自签，执行 `omnilane resign --trust-adhoc claude`，信任同一位置之后的自签更新。另在**每台主机分别**安装有效官方样本时执行 `omnilane resign --trust-origin claude`；当前若为自签，使用 `omnilane resign --trust-origin claude --team TEAMID`，将 `TEAMID` 换成你独立确认的十位团队代码。命令仅限终端，必须输入屏幕要求的明确确认，没有跳过确认的选项，也没有默认团队。官方更新与随后的自签更新分别需要补测。同位置信任无法证明替换文件由谁产生。自签样本看不到官方识别名称，所以加 `--team` 等于批准该团队在这个位置的所有程序：在替换之前，该团队签名并放在这里的任何程序都能通过来源检查并进入补测，不只是这个 CLI。`omnilane resign --check` 和 `omnilane doctor` 会显示为 `"identifier_family": ""`。要绑定到这个产品，请在安装有效官方样本时，不加 `--team` 再执行一次 `omnilane resign --trust-origin claude`，它会取代团队层级的那条批准。

```bash
omnilane resign --trust-adhoc claude   # 只有你自己会把 claude 签成 adhoc 时才需要
```

已固定的脚本或非 macOS 原生文件可用 `omnilane resign --trust-location VENDOR`。位置变化或首次出现脚本时，确认来源后执行 `omnilane resign --approve VENDOR`，补测成功后再信任新位置；批准只限本次，不建立通道。使用 `omnilane resign --revoke-origin VENDOR KIND` 撤销；`KIND` 可为 `developer-id`、`adhoc`、`script`、`no-platform-signature` 或 `location`（全部位置通道）。撤销后的空列表仍优先于覆盖文件的旧信任。

`omnilane resign --check` 和 `omnilane doctor` 显示种类、通道，以及阻止时观察到的团队和标识名称。签名损坏、无法验证、macOS 原生文件完全未签名、通道文件损坏或属于其他主机时始终停止，批准不能修复这些问题。来源失败和登录失败提供不同指引；先恢复有效安装或本机通道备份，再重试。 来源阻止适用于可执行文件已变更的情况。未变更且已固定的可执行文件，沿用既有缺失配置补测、重试和证据更新规则。

通道保存在绑定主机、0600 权限、原子写入且变更前备份的 `$OMNILANE_HOME/transport-origins.local.json`，不要跨主机复制。`resign --init` 现在会在暂存策略中执行首次信任登记，以没有已有身份、路径或策略项的供应商为单位。它会检查符合条件的可执行文件来源、拒绝本地 adhoc 自签样本，并仅在设置与验证成功后写入信任。已有信任不会被覆盖，升级也不会自动信任脚本或非 macOS 文件。助手不得自行执行信任、批准、签名者记录或撤销命令。

然后让它每天运行一次。用什么调度器都行，但必须运行在**你的桌面登录会话里**（CLI 需要钥匙串）。macOS 可以用 LaunchAgent：

```bash
cat > ~/Library/LaunchAgents/dev.omnilane.resign.plist <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>dev.omnilane.resign</string>
  <key>ProgramArguments</key><array><string>/bin/zsh</string><string>-lc</string><string>omnilane resign --daily</string></array>
  <key>StartCalendarInterval</key><dict><key>Hour</key><integer>9</integer><key>Minute</key><integer>0</integer></dict>
  <key>StandardOutPath</key><string>/tmp/omnilane-resign.log</string>
  <key>StandardErrorPath</key><string>/tmp/omnilane-resign.log</string>
</dict></plist>
EOF
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/dev.omnilane.resign.plist
```

上面的 LaunchAgent 是可选示例，不会自动安装计划任务。请在自己的桌面登录环境运行 `launchctl kickstart gui/$(id -u)/dev.omnilane.resign`，再用 `omnilane doctor` 检查结果。

`omnilane resign` 的退出码：

| 退出码 | 含义 | 你要做的事 |
|---|---|---|
| 0 | 没有东西变动，或变动的都已重签 | 不用做 |
| 10 | 只有 `--check` 会出现：有东西变了 | 执行 `omnilane resign` |
| 20 | 来源、登录或验证需要处理 | 按对应消息操作；批准不能豁免损坏签名、未签名或无法验证的情况 |
| 30 | 候选验证或派工失败，或线上文件在验证期间被修改 | 检查报告以及是否有并发改动后再重试 |
| 2 | 没有配置覆盖文件 | 做第 2 步 |
| 40 (`EXIT_HOST_CONFIG`) | 主机配置加载失败，或已配置的覆盖文件无法读取、JSON 无效；不做更改 | 修正 stderr 指出的路径与原因；每日任务的通知方式由负责人决定 |
| 50 (`EXIT_BUSY`) | 这台主机已有另一个 `omnilane resign` 在运行；不读也不写 | 等它运行完再执行这一次 |
| 60 | 已安装通过验证的选择器，其余保留的选择器待复验 | 用 `omnilane doctor` 查看原因，排除后运行 `omnilane resign` |

argparse usage errors also return 2; a configured but unreadable overlay returns 40, not 2.

### 第 4 步：在助手里面试试看

请你的助手执行 `omnilane whoami`。它应该报告自己是哪个模型、哪个强度，以及一个分数。接着请它派一件小事：“用 omnilane 让 triage 通道数一数这个项目里有几个 TODO 注释”。

如果被拒绝，拒绝消息会说明是哪一关没过、该怎么办：

| `failed_gate` | 白话 | 怎么修 |
|---|---|---|
| `caller-identity` | omnilane 看不出是哪个模型在问 | 让它把 `omnilane whoami` 作为那次工具调用里的**唯一一条命令**。Codex 尤其如此：后面接了 `; echo $?`、`&&` 或管道就读不到 |
| `target-transport` | 这台机器还没证明过那个目标、CLI 之后更新过（已批准的更新可用 `omnilane resign` 零请求重新钉住），或某次派工由其他模型作答（`dispatch-model-mismatch`） | `omnilane resign`（第 3 步）；若为模型不符，重新探测该条目 |
| `downward-ceiling` | 目标模型的分数比提问的模型高；模型只能平派或向下派 | 从拒绝消息列出的 `eligible_lanes` 里挑一条，或用更高的强度启动助手 |

Codex 的定时任务唤醒已有会话时不会记录强度。omnilane 这时会把该调用者限制在它那个模型的最低分，而不是直接拒绝：便宜的通道照常可用，贵的通道会告诉你需要哪个强度才派得动。

完成通知与 `$OMNILANE_HOME/inbox/` 的会话绑定及投递细节，请见[领班完工收件箱](#领班完工收件箱)（仅链接技能不会安装插件通知流程）。

## 🧭 工作原理

omnilane 让**任何**一个 agentic CLI 的主循环把子任务分类到通道(lane),
再以无头方式把每条通道派发给该项工作最强的厂商——直接沿用你已有的订阅登录
(`openrouter` vendor 例外:免装任何 CLI,一把 API 密钥直连):

```mermaid
flowchart LR
    M["主循环<br/><i>你在用的任一 CLI</i>"] --> T{{"routing.yaml<br/>一张共用路由表"}}
    T -->|hardest-coding| C1["Gemini — 4 Carbon (High)<br/><i>或 Claude — Opus 5.5 (high)</i>"]
    T -->|bulk-mechanical| C2["Codex — GPT-6.1 Sol"]
    T -->|taste-final| C3["Claude — Sonnet 5.5"]
    T -->|long-context| C4["Codex — GPT-6 Astra"]
    T -->|live-search| C5["Grok — 4.7"]
    T -->|"arbitrate(可选)"| C6["vote — 1-4 模型评审团"]
```

- **`routing.yaml`** — 通道 → 厂商+模型+推理档位。一个文件,四个执行框架共用。
- **候选链** — 一条通道可以列多个候选(`codex … | claude … | off`),
  派发时自动采用本机**实际安装了**的第一个厂商 CLI。只订一、两家也能用同一张表。
- **`scripts/dispatch.sh [--vendor V] <通道> "<任务>"`** — 查表后以无头方式
  调用对应厂商的 CLI。`--vendor` 会锁定指定厂商，不做降级。
- **`skills/omnilane/SKILL.md`** — 一份技能四个框架都能加载:
  先认出自己是哪个模型,自己通道的活自己干,其余派出去。
- **`omnilane mcp`** — 同一套路由改以 MCP stdio server 提供,
  给走 MCP 而非 skill 集成的宿主。

<div align="center">

| | | |
|:---:|:---:|:---:|
| 🧭 **一张表**<br/>四个执行框架共用 | 🪂 **候选链**<br/>自动降级到你装了的 CLI | 🗳️ **意见评审团**<br/>重大决定多模型投票 |
| 🔒 **安全机制**<br/>排队锁 · 看门狗 · 禁嵌套 | 🌏 **五种语言**<br/>安装器说你的母语 | ↩️ **完全可逆**<br/>`--uninstall` 一键还原 |

</div>

## 🛤️ 通道一览(默认值;实际生效值运行 `scripts/dispatch.sh --list` 查看)

AA `aa-v5.0.1-2026-11-13-v2`：**已批准（操作者 2026-11-14 批准）**；75 行实测计分加 23 行仅限显式指定的衍生上限。以下是这份快照对应的 0.63.0 历史重排：六条价值车道（`hardest-coding`、`bulk-mechanical`、`hard-judgment`、`taste-final`、`ui-draft`、`long-context`）前段完整采用 `scripts/aa_rebaseline.py value` 链，备援尾段保留其余计分行的原有相对顺序（`bulk-mechanical` 首选由 GPT-6.1 Sol medium 升为 GPT-6.1 Sol xhigh；`hardest-coding` 与 `ui-draft` 在 Carbon 之后紧接 Claude Opus 5.5 high），`coding-overflow` 移除未计分的 Kimi／Qwen／OpenCode，`fast-agentic` 因 AA v5.0.1 未公布首字延迟保持原顺序。`gemini-pro-orchestrator-g1-pro`（代理上限 54）与 22 行低强度上限行仅限显式指定、不进入任何车道、不能授权调用方上限，且即使在人工豁免下也必须有 `omnilane resign` 的主机传输证明。[重测报告](docs/reports/aa-rebaseline-2026-11-13-v2.md) · [Orchestrator 设计](docs/reports/aa-orchestrator-2026-11-13.md) · [全车道重排报告](docs/reports/aa-lane-rerank-2026-11-13.md)。

AA `aa-v5.0.1-2026-11-13-v1` 于 2026-11-13 批准，当时有 75 行计分。就原始版本而言，Gemini 4 Hydrogen（xhigh 54、high 51、medium 41、low 27）纳入计分；当时构建该快照的主机上，agy 1.5.7 列出了四个选择器，包括 `gemini-4-hydrogen-xhigh`。价值规则当时没有选中任何 Hydrogen 行。Hydrogen High 当时加入每条包含 Argon High 的车道，排在 Argon 后面；当时由 Argon 处理的 `--vendor gemini` 调用仍会选择 Argon；Hydrogen 只服务无法使用 Argon 的主机（仅限 Google AI Ultra）。以上仅描述 2026-11-13 的历史状态：从 `aa-v5.0.1-2026-11-19-v2` 起，Gemini 4 Hydrogen XHigh 与 Gemini 4 Neon XHigh 仅供比较、不可派工，历史分数保留。与 Carbon 一样，Hydrogen 当时需要 `omnilane resign` 的主机证明才会派出；未证明的主机会跳过它。

AA `aa-v5.0.1-2026-11-12-v1`：**approved（操作者 2026-11-12 批准）**；沿用同一份 AA v5.0.1 抓取，71 行计分。Gemini 4 Carbon（high 60、medium 58、low 54；Google AI Ultra 在 Antigravity 可用，agy 1.5.5）由仅供比较改为计分行，可用 `gemini-4-carbon-high`／`-medium`／`-low` 指定。这三个选择器字符串是按 agy 把强度写进型号的惯例推断的，Google 没有公布，也还没有主机实测；需由有 Ultra（ADC）权限的主机运行 `omnilane resign` 确认。价值规则把 Carbon high（其次 low）排在 hardest-coding 首位、Carbon medium 排在 ui-draft 首位；其他顺位不变，尚未用 `omnilane resign` 证明 Carbon 的主机会跳过它，选到的与之前相同。[证据](docs/reports/aa-rebaseline-2026-11-12.md)。

AA `aa-v5.0.1-2026-11-10-v1`：**approved（操作者 2026-11-10 批准）**；改用 AA Intelligence Index v5.0.1，68 行计分。新增 Claude Fable 5.2（max 65、xhigh 62、high 62、medium 56、low 54；需要 Claude Code 2.1.321 以上），并去掉 v5.0.1 不再计分的行。该版快照当时由 Fable 5.2 xhigh 成为 hardest-coding 与 hard-judgment 的首选；Claude Opus 5 失去分数，long-context 改由 GPT-6 Astra (medium) 领头；Gemini 4 Carbon 当时仅作参考行、没有可派发的代号，不在任何车道。每台主机都要运行一次 `omnilane resign`，让 overlay 针对新评分表重新验证。[证据](docs/reports/aa-rebaseline-2026-11-10.md)。取代 `aa-v4.3.2-2026-10-28-v1`（2026-10-28 批准）。

AA `aa-v4.3.2-2026-10-27-v1`：**approved（2026-10-27 由主控按操作者当天“把新模型收进去”的指示批准）**；130 行计分、9 行未知。新增 GPT-6.1 Terra（六行，max 48），按价值规则放入 hardest-coding、bulk-mechanical、ui-draft、fast-agentic，各车道首选不变。仍需主机传输验证。[证据](docs/reports/aa-rebaseline-2026-10-27.md)。取代 `aa-v4.3.2-2026-10-18-v1`（2026-10-19 批准）。

AA `aa-v4.3.2-2026-10-08-v1`：**approved（操作者已于 2026-10-08 批准）**；2026-10-08 已由官方确认 Haiku 5.5 的 `claude-haiku-5-5` 代号与五种强度，仍待主机传输探测。[证据](docs/reports/aa-haiku-5-5-evidence-2026-10-08.md)。

AA 快照 `aa-v5.0.2-2026-12-01-v1` 已批准（`approved`）。各主机须先取得传输证明才能使用 Neon。Hydrogen XHigh 与 Neon XHigh 仅供比较、不可派工；历史分数保留。菜单中可以选择 `gemini-pro-orchestrator-neon`，但它没有可供模型调度使用的 AA 分数。 9 项调度分数取整后发生变化。在 93 个主控与 11 条通道的组合中，21 组会改选其他模型，另有 3 组在分数上限内找不到候选。 [分数与通道变化](docs/reports/aa-rebaseline-2026-12-01.md) · [Mythos 5.2](docs/reports/claude-mythos-5-2-scores.md)
下表使用 0.63.5 随包提供的 [routing.yaml](routing.yaml) 候选顺序，不是上面的历史快照。

| 通道 | 首选模型 | 备选模型 | 用途 |
|---|---|---|---|
| 🔥 hardest-coding | GPT-6.2 Astra (xhigh) | Gemini 4 Carbon (High) → Gemini 4 Carbon (Low) → Claude Opus 5.5 (high) → Claude Sonnet 5.5 (xhigh) → Claude Opus 5.5 (medium) → Claude Fable 5.1 (high) → GPT-6.2 Astra (low) → GPT-6.1 Terra (xhigh) → Claude Sonnet 5.5 (high) → Claude Fable 5.1 (low) → Claude Fable 5.2 (xhigh) → GPT-6.2 Astra (high) → GPT-6.2 Astra (medium) → GPT-6.2 Sol (high) → GPT-6.2 Sol (xhigh) → GPT-6.2 Sol (medium) → GPT-6 Astra (xhigh) → Claude Opus 5.5 (xhigh) → GPT-6.1 Sol (xhigh) → GPT-6.1 Sol (high) → GPT-6.1 Sol (medium) → GPT-6.1 Terra (high) → GPT-6.1 Terra (medium) → GPT-6.2 Sol (low) → Claude Opus 5.5 (low) → GPT-6.1 Sol (low) → Claude Sonnet 5.5 (medium) → Claude Haiku 5.5 (high) → Claude Sonnet 5.5 (low) → GPT-6.1 Terra (low) → Claude Haiku 5.5 (medium) → Claude Haiku 5.5 (low) → GPT-6 Luna (xhigh) → GPT-6 Luna (high) → GPT-6 Luna (medium) → GPT-6 Luna (low) → Claude Haiku 4.5 → Gemini 4 Argon (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → Gemini 4 Argon (Medium) → Gemini 3.8 Flash (Medium) → Grok 4.7 (high) → Grok 4.7 (low) | 最难的实现、深度调试、正确性关键的修改 |
| 🏗️ bulk-mechanical | GPT-6.2 Sol (medium) | GPT-6.1 Sol (medium) → GPT-6.1 Terra (high) → GPT-6.2 Astra (low) → GPT-6.2 Sol (low) → GPT-6.1 Terra (medium) → GPT-6.2 Sol (xhigh) → GPT-6.2 Sol (high) → GPT-6.1 Sol (xhigh) → GPT-6.1 Sol (high) → Claude Opus 5.5 (medium) → Claude Sonnet 5.5 (high) → GPT-6.1 Sol (low) → Claude Sonnet 5.5 (medium) → Claude Haiku 5.5 (low) → GPT-6.1 Terra (low) → GPT-6 Luna (low) → Claude Haiku 4.5 → Gemini 4 Argon (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → Gemini 3.8 Flash (Medium) → Grok 4.7 (low) | 重构、迁移、测试、大范围扫描——机械耐力活 |
| 🧹 triage | GPT-6 Luna (high) | Gemini 4 Argon (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → Gemini 3.8 Flash (Low) → Claude Haiku 5.5 (medium) → Claude Haiku 5.5 (low) → Claude Haiku 4.5 | 大量扫描、第一轮筛选 |
| ⚖️ hard-judgment | Claude Fable 5.2 (xhigh) | Claude Fable 5.2 (medium) → Claude Fable 5.2 (low) → Claude Fable 5.1 (xhigh) → Claude Opus 5.5 (medium) → Claude Fable 5.1 (high) → Claude Fable 5.1 (medium) → Claude Fable 5.1 (low) → GPT-6.2 Astra (xhigh) → GPT-6.2 Astra (high) → GPT-6.2 Astra (medium) → GPT-6.2 Sol (xhigh) → GPT-6.2 Sol (high) → GPT-6.1 Sol (xhigh) → Gemini 4 Argon (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → GPT-6.2 Sol (medium) → GPT-6.1 Sol (medium) → GPT-6.2 Astra (low) → GPT-6 Astra (low) → Claude Opus 5.5 (low) → GPT-6.2 Sol (low) → GPT-6.1 Sol (low) → Gemini 3.8 Flash (High) → Claude Sonnet 5.5 (medium) → Gemini 3.8 Flash (Medium) → Claude Haiku 5.5 (high) → Claude Sonnet 5.5 (low) → GPT-6 Luna (high) → GPT-6 Luna (medium) → GPT-6 Luna (low) → Claude Haiku 5.5 (medium) → Claude Haiku 5.5 (low) → Claude Haiku 4.5 → Grok 4.7 (high) → Grok 4.7 (low) | 架构裁决、深度推理、第二意见 |
| ✒️ taste-final | Claude Sonnet 5.5 (xhigh) | Claude Sonnet 5.5 (high) → Grok 4.7 (high) → GPT-6.2 Astra (xhigh) → GPT-6.2 Sol (xhigh) → GPT-6.2 Astra (high) → GPT-6.2 Sol (high) → GPT-6.2 Sol (medium) → GPT-6 Astra (xhigh) → GPT-6.1 Sol (xhigh) → GPT-6.1 Sol (high) → GPT-6.1 Sol (medium) → GPT-6.1 Terra (xhigh) → GPT-6.2 Sol (low) → Claude Haiku 5.5 (xhigh) → Grok 4.7 (low) → Claude Haiku 5.5 (high) → Claude Haiku 5.5 (medium) → GPT-6 Luna (xhigh) → GPT-6 Luna (high) → GPT-6 Luna (medium) → GPT-6 Luna (low) → Claude Haiku 5.5 (low) → Claude Haiku 4.5 → Gemini 4 Argon (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → Gemini 3.8 Flash (Medium) | 对外文字、提示词／文档润色、风格裁决 |
| 💬 consult | GPT-6.2 Astra (xhigh) | GPT-6.2 Astra (high) → GPT-6 Astra (xhigh) → Claude Opus 5.5 (xhigh) → Grok 4.7 (high) → Gemini 4 Argon (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → Gemini 3.8 Flash (High) | 直接指定模型咨询；保留 `--vendor` 避免降级 |
| 🎨 ui-draft | Gemini 4 Carbon (Medium) | Gemini 4 Argon (Medium) → Claude Opus 5.5 (high) → GPT-6.1 Sol (high) → GPT-6.1 Sol (xhigh) → GPT-6.1 Sol (medium) → GPT-6.1 Terra (high) → Claude Opus 5.5 (low) → GPT-6.2 Astra (xhigh) → GPT-6.2 Astra (high) → GPT-6.2 Astra (medium) → Claude Opus 5.5 (medium) → GPT-6.2 Astra (low) → GPT-6.1 Terra (medium) → GPT-6.1 Sol (low) → Gemini 4 Argon (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → Gemini 3.8 Flash (High) → GPT-6.1 Terra (low) → GPT-6 Luna (xhigh) → GPT-6 Luna (low) → Claude Haiku 4.5 → Gemini 3.8 Flash (Medium) → Grok 4.7 (low) | 仅在提供设计系统／参考图时生成 UI 草稿 |
| 📚 long-context | GPT-6.2 Astra (xhigh) | GPT-6 Astra (medium) → GPT-6.2 Sol (low) → GPT-6.1 Sol (low) → GPT-6 Luna (high) → GPT-6 Luna (low) → GPT-6.2 Astra (high) → GPT-6.2 Sol (xhigh) → GPT-6.2 Sol (high) → GPT-6.2 Astra (medium) → GPT-6.1 Sol (medium) → GPT-6.2 Sol (medium) → GPT-6.2 Astra (low) → GPT-6 Astra (low) → Claude Opus 5.5 (xhigh) → Claude Opus 5.5 (medium) → Claude Sonnet 5.5 (low) → Claude Haiku 5.5 (medium) → Claude Haiku 5.5 (low) → Claude Haiku 4.5 → Gemini 4 Argon (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → Gemini 3.8 Flash (Medium) → Grok 4.7 (low) | 长文档提取与综合，按 AA-LCR、成本和吞吐排序 |
| ⚡ fast-agentic | GPT-6.1 Sol (medium) | GPT-6.1 Terra (medium) → GPT-6.1 Terra (low) → GPT-6 Astra (medium) → GPT-6.1 Sol (low) → GPT-6 Astra (low) → GPT-6.2 Sol (medium) → GPT-6.2 Sol (low) → GPT-6.2 Astra (medium) → GPT-6.2 Astra (low) → Gemini 4 Argon (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → Gemini 3.8 Flash (Medium) → Claude Sonnet 5.5 (medium) → Claude Opus 5.5 (low) | 高速多步骤工具循环、多模态检查 |
| 📡 live-search | Grok 4.7 (high) | Gemini 4 Argon (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → Gemini 3.8 Flash (High) → Claude Opus 5.5 (low) → off | 实时 X／网页搜索与社交上下文 |
| 🚰 coding-overflow | Grok 4.7 (high) | Gemini 4 Argon (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → Gemini 3.8 Flash (High) → off | Codex 配额耗尽时的中量级编码安全阀 |
| 🗳️ arbitrate | off (opt-in vote panel) | — | 重大决定的内置意见评审团；默认禁用，在 `routing.local.yaml` 启用，每位评审每轮调用一次 |

11 条启用通道的 Gemini 备选顺序均为 Argon High → Hydrogen High → Neon High，之后的候选因通道而异。Argon Medium 实测 48 分，位于 `ui-draft` 和 `hardest-coding`；Argon Low 只有显式选择用的上限 48，不在通道内。Gemini 需要本机传输验证。`consult --vendor gemini` 不跨供应商，但可能跳过未验证或超出上限的候选。

表中备选是配置的候选，不是主机实际选中的结果。`omnilane list` 按可用性为每条通道显示一个结果；`omnilane route --explain LANE` 显示候选顺序。使用 `omnilane route --dry-run [flags] LANE "TASK"` 确认调用方、模式和传输条件，不会调用供应商。

> **0.63.0 全车道价值重排（`aa-v5.0.1-2026-11-13-v2`）：** Gemini 4 Carbon (High) 领头 `hardest-coding`（未验证 Carbon 的主机首选为 Claude Opus 5.5 (high)），Claude Fable 5.2 (xhigh) 领头 `hard-judgment`，GPT-6.1 Sol (xhigh) 领头 `bulk-mechanical`，Gemini 4 Carbon (Medium) 领头 `ui-draft`。重排前后完整链与分数见[全车道重排报告](docs/reports/aa-lane-rerank-2026-11-13.md)与 [`docs/model-capabilities-2026-09.md`](docs/model-capabilities-2026-09.md)；各通道权衡见[常见问题](#-常见问题)。

### 自然语言咨询

通过 `omnilane` 技能或 `/route`,你可以直接说: **“请 Opus 挑战这个架构。”**
自然语言由 Agent Skill 判断,不是在 `dispatch.sh` 里做自由文本 shell 解析。

- 只问“哪个模型适合”时,回答匹配通道当前第一个可用模型,不发出模型调用。
- 只指定厂商名时,使用该厂商在 `consult` 通道中配置的候选模型。
- 指定标准模型别名(例如 Opus)时,会锁定技能表中的确切模型家族。明确目标
  不存在或 CLI 不可用时会清楚失败,不会暗中更换厂商或模型家族。

<details>
<summary><b>模型角色指引：仍须派发</b></summary>

<br/>

通道的最佳模型不会因为主控是谁而改变。以下是角色提示，不是自己执行的豁免：
即使模型相同，也要委派。只有调用方明确确认模型、推理强度、模式、工作目录、
工具、隔离方式和生命周期都相符时，才可以用原生代理；否则走 CLI。
主控负责编排和验收，工作代理执行任务，不得再派发。
以下为 0.63.0 历史示例。当前默认配置见上方通道表；调用方分数上限见[技能](skills/omnilane/SKILL.md#notes-for-your-main-model)。

下面各条的起点只按 AA v5.0.1 实测分数上限推算（`aa-v5.0.1-2026-11-13-v2`，0.63.0 全车道价值重排；衍生上限行不能授权调用方上限）；继承上限、主机探测失败或
额度不足，都可能让链继续往下走。

- **Claude Code · Fable 5.2**——上限最高的提示词层主控（需要 Claude Code 2.1.321 以上）：领头 hard-judgment（xhigh，其次 medium、low），并在 hardest-coding 排在十个价值行之后的第一个备援（第 11 顺位，xhigh）。在 max、xhigh、high（65／62／62）时，hard-judgment 从 Fable 5.2 自己开始（仍要派发），hardest-coding 在已验证 Carbon 的主机从 Carbon High 开始、否则从 Opus 5.5 high 开始。medium（56）与 low（54）时，hardest-coding 从 Carbon Low（有 Carbon 证明）或 Opus 5.5 high（无证明）开始，hard-judgment 分别从 Fable 5.2 medium 与 Fable 5.2 low 开始（low 时 consult 从 Grok 4.7 开始）。
- **Claude Code · Fable 5.1**——xhigh 在 hard-judgment 排第四（high、medium、low 接在 Opus 5.5 medium 后完成价值前段），high 与 low 则是 hardest-coding 的价值行（第 6、第 10 顺位）。xhigh（50）时，hard-judgment 从 Fable 5.1 xhigh 自己开始（仍要派发）；hardest-coding 与 taste-final 从 Sonnet 5.5 xhigh 开始；bulk-mechanical 与 ui-draft 从 GPT-6.1 Sol high 开始；fast-agentic 与 long-context 从 GPT-6.1 Sol medium 开始。
- **Claude Code · Opus 5.5**——high 在 ui-draft 排第二（紧接 Carbon Medium 后）、在 hardest-coding 排第三（紧接 Carbon High 与 Low 后，因此在未验证 Carbon 的主机为首选）；medium 在 hardest-coding 与 hard-judgment 均排第五。xhigh（57）时，hardest-coding 从 Carbon Low（有 Carbon 证明）或 Opus 5.5 high（无证明）开始，bulk-mechanical 从 GPT-6.1 Sol xhigh、hard-judgment 从 Fable 5.2 medium、ui-draft 从 Opus 5.5 high 开始；medium（48）时，hardest-coding 与 hard-judgment 从 Opus 5.5 medium 自己开始，bulk-mechanical、ui-draft 与 long-context 从 GPT-6.1 Sol medium 开始。
- **Claude Code · Opus 5**——只有 max 有 AA 实测分数（44；较低强度仅有显式指定上限 44），不在任何通道，只作为显式点名的独立复核者。上限 44 时，hardest-coding 从 Sonnet 5.5 high、bulk-mechanical 与 ui-draft 从 GPT-6.1 Terra high、hard-judgment 从 Fable 5.1 medium、long-context 从 Astra low 开始。
- **Codex · GPT-6.1 Sol**——xhigh 领头 bulk-mechanical（后接 high 与 medium），medium 领头 fast-agentic；medium 在 hardest-coding 排第七，xhigh 在 hard-judgment 排第九，high／xhigh／medium 在 ui-draft 排第三至第五，medium／low 在 long-context 排第二与第四。xhigh（52）时，hardest-coding 与 ui-draft 从 Opus 5.5 high、bulk-mechanical 从 GPT-6.1 Sol xhigh 自己、hard-judgment 从 Fable 5.1 xhigh、long-context 从 Astra medium 开始；high（50）时，hardest-coding 从 Sonnet 5.5 xhigh、bulk-mechanical 与 ui-draft 从 GPT-6.1 Sol high 开始。
- **Codex · Astra**——consult（xhigh）与 long-context（medium，low 排第三）的第一候选，xhigh 位于 hardest-coding（第 12 顺位）与 taste-final（第 4 顺位）的备援段。xhigh（55）时，hardest-coding 从 Carbon Low（有证明）或 Opus 5.5 high（无证明）、bulk-mechanical 从 GPT-6.1 Sol xhigh、hard-judgment 从 Fable 5.2 low 开始。需要时明确指定 `--vendor codex --effort max`；显式指定的 model／effort 始终优先。
- **Codex · GPT-6.1 Terra**——Sol 之下的 Codex 性价比行：fast-agentic 第二、第三（medium、low），bulk-mechanical 第四、第五（high、medium），hardest-coding 第八（xhigh），ui-draft 第六（high），taste-final 第八（xhigh）。xhigh（45）时，hardest-coding 从 Terra xhigh 自己、bulk-mechanical 与 ui-draft 从 Terra high、hard-judgment 从 Fable 5.1 medium、long-context 从 Astra low 开始。GPT-5.6 Terra 只剩 max 有实测分数（32），不在任何通道。
- **Grok Build · Grok 4.7**——live-search 与 coding-overflow 的第一候选，在 taste-final 进入价值前段排第三（high；low 在备援段排第十）、consult 排第三，并担任 hardest-coding 与 hard-judgment 的 Grok 备援尾段（low 也排在 bulk-mechanical、ui-draft、long-context 末尾）。high（上限 35）时，hardest-coding 从 Opus 5.5 low、bulk-mechanical 从 GPT-6.1 Sol low、hard-judgment 从 Flash High、taste-final 从 Grok 4.7 high 自己开始。Grok 4.6 不在任何通道。仍需验证 API 签名和引用的事实。
- **Antigravity · Gemini 4 Carbon／Argon／Hydrogen／3.8 Flash**——Carbon 在已通过 Google AI Ultra 主机验证时领头 hardest-coding（High 60、Low 54）与 ui-draft（Medium 58）；未验证主机会自动跳过。Argon High（50）与紧随其后的 Hydrogen High（51）在除 arbitrate 外的每条通道占据 Gemini 位置，排在 Flash 前面。Flash 是其后的跨厂商备用：consult、ui-draft、hard-judgment、live-search、coding-overflow 用 High；hardest-coding、bulk-mechanical、taste-final、long-context、fast-agentic 用 Medium；triage 用 Low。不要从代理／编码评测推断审美能力或主控权。

</details>

## 使用助手自己的子代理

omnilane 默认把工作交给厂商的命令行工具。当该做这件事的模型就是助手**自己那一家**的时候，再绕出去调用另一个 CLI 是多走一趟：多一次登录、多一个进程，那个 CLI 一更新又多一个会坏的地方。多数助手自己就能启动子代理，omnilane 可以改为替它规划这种工作。有两种做法。

**与助手运行完全相同内容的工人（`--inherit`）。** 助手启动子代理时*不指定模型、也不指定强度*，工人就是调用者的分身。分身不可能比本体强，而 omnilane 的分数检查要防的就只有这件事，所以这条路不需要厂商 CLI、不需要传输覆盖文件；调用者的强度读不到、或覆盖文件过期时，它照样能用。

```sh
omnilane native-context --workdir /absolute/repo --inherits-caller-runtime   # prints a capability file
omnilane route --inherit --native-context /path/printed/above --workdir /absolute/repo triage "Count the TODO comments"
# -> a PENDING handoff (JSON). The assistant now starts its own sub-agent with no
#    model argument, checks the result, and records it:
omnilane jobs --json complete-native JOB_ID /absolute/completion.json
omnilane jobs --json status JOB_ID
```

诚实的部分：交接单上标着 `satisfies_lane_target: false`。通道在这里只是“这是哪一类工作”的标签。这样做出来的结果是“助手自己的子代理”做的，绝不是“hardest-coding 那个模型”做的；需要比调用者更强模型的通道，照样会被拒绝。`--inherits-caller-runtime` 是助手自己声明“我的子代理工具就是这样运作”，omnilane 观察不到。各家目前已知的情况：

| 助手 | 不带模型参数的子代理 |
|---|---|
| Claude Code | 官方文档写明会使用主会话的模型，强度沿用会话（除非代理定义另有设置）。内置 general-purpose 代理、且未设置 `CLAUDE_CODE_SUBAGENT_MODEL` 时成立。请在自己的主机验证继承行为 |
| Codex | `collaboration.spawn_agent` 不带模型、不带强度。请在自己的主机验证继承行为 |
| Grok Build | 文档写明沿用上层的模型（内置 `general-purpose` 代理是 `model: inherit`）；强度没有文档说明。请在自己的主机确认支持情况 |
| Antigravity | `agy` 1.2.7 中找不到子代理工具。不适用 |

**助手的工具能指定的特定模型。** 把工具真正接受的内容写进能力声明文件（从 `omnilane native-context` 生成的文件开始，每组确切的模型与强度加一行），再用普通的 `omnilane route` 带上 `--native-context FILE`。只有某一行完全匹配时 omnilane 才会使用子代理：模型、强度、模式、工作目录、工具、隔离方式、生命周期都要对上。同一家厂商不等于同一个模型，也不会根据你装了哪些 CLI 去猜。`--executor native` 不匹配就失败、不回退；`--executor cli` 强制走外部 CLI。如果同厂商的目标只因为没给文件而走了 CLI，派工现在会明说。

无论哪一种，子代理都共用助手的工具与文件系统：没有操作系统层面的沙箱，`advise`／`work` 是意图，不是强制。后台、常驻、具名会话、多轮、投票与 `sysops` 工作仍走 CLI。协议处理需要 Python 3.9 以上。结构定义、完成文件、代理复用与取消：见 [docs/native-executor.md](docs/native-executor.md)。

## 🖥️ Live Board

每一次派发——无论前台还是 `--background`——都是落盘的一条 job。Live Board
是架在这个 job 存储之上、可选且只读的本地工作台:每个模型被问了什么、答了
什么、怎么路由、是否还在运行,一眼看完。

<div align="center">

<img src="docs/live-board.png" alt="Omnilane Live Board 桌面版——左侧为作业列表,右侧为选定作业的任务、公开结果与模型路径" width="820"/>

<img src="docs/live-board-mobile.png" alt="Omnilane Live Board 手机版——可搜索的作业列表与状态筛选" width="280"/>

</div>

```bash
omnilane ui start    # 启动或复用服务器，输出通过认证的网址
omnilane ui status   # 查看本地服务器状态
omnilane ui url      # 输出当前通过认证的网址
omnilane ui stop     # 正常停止
```

桌面版的作业列表与详情区域可分别滚动;手机版使用列表／详情切换，支持返回键与
Esc。服务器发送事件(SSE)会实时更新，又不会重建当前聚焦的作业行;短暂断线时
保留最后画面并自动重连。可将任意已加载作业固定为参考，再选择另一条作业，并排
比较模型路径和公开结果;参考快照只留在浏览器内存中，关闭页面即消失。服务只绑定
`127.0.0.1`、使用随机令牌保护、全程只读。界面只显示 `task.txt` 和公开的
`out.txt`，不会显示工作端或厂商原始日志。

界面提供英文、日文、韩文、繁体中文与简体中文。首次加载依浏览器语言决定，可用标题栏
的切换器覆盖，选择会记在本地。

Live Board、调用方身份识别及传输重签都需要 Python 3.9 或更高版本。只有 Bash 入口不足以完成一般安装和派发。

### 领班完工收件箱

已完成的派工会把私密完工记录写入 `$OMNILANE_HOME/inbox/`。Claude Code 的 `SessionStart` 钩子会将各领班由钩子提供的会话 ID 绑定到其活跃进程树，随附的 `UserPromptSubmit` 钩子则会在领班下一次输入提示时，原子投递最多十条属于该会话的记录。不含会话 ID 的旧记录仍沿用原派工的 `workdir` 范围；已认领的记录会移至 `inbox/consumed/`。在派工时设置 `OMNILANE_INBOX=0` 可关闭记录写入，默认为开启。

## 📦 安装

前置需求:想路由到的厂商 CLI(`codex`、`claude`、`grok`、`agy`,另可选
`kimi`、`qwen`、`opencode`)已登录且在 `PATH` 上——**有几家装几家就好**,
缺的通道会自动降级。`openrouter` vendor 是例外:不需要任何 CLI,只要
`curl` 和环境变量里的 `OPENROUTER_API_KEY`。

最快:`./install.sh` — 自动检测本机的 CLI、接好技能、列出其余的插件安装命令、
打印这台机器的生效路由表,最后询问是否进入交互设置菜单(`--uninstall` 可逆)。
安装界面依系统语言自动切换(英/繁中/简中/日/韩,可用 `OMNILANE_LANG=zh-CN`
强制)。另提供可选的各 CLI **常驻路由提示**:在各 CLI 指令文件中加入一段简短、带
标记、可逆的区块(`~/.claude/CLAUDE.md`、`~/.codex/AGENTS.md`、
`~/.grok/Agents.md`、`~/.gemini/GEMINI.md`——路径可能随 CLI 版本不同);
非交互安装可带 `OMNILANE_HOOKS=all|none|claude,codex`。

领班完工通知需要通过 Claude Code 插件安装；仅用技能符号链接的方式不会投递完工通知。从此代码检出目录安装插件：

```bash
claude plugin marketplace add <path to this repo>
claude plugin install omnilane@omnilane
```

重新安装会原位替换已有标记区块，保留前后字节；没有区块时才追加到文件末尾。
简短提示仅在需要委派时指引读取 `SKILL.md`，生效路由通过 `omnilane list` 查询。

`./install.sh --check` 可只读检查漂移；安装或 `--uninstall` 加上
`--dry-run`，可先预览每个由这份 checkout 拥有的文件动作。
要回滚安装器拥有的链接与标记提示，执行 `./install.sh --uninstall`。

- **Claude Code**:以插件安装(附 `/route`、`/route-jobs` 命令,并内置
  `SessionStart` hook,会话开始时自动注入路由提醒,无需修改 CLAUDE.md),
  或把 `skills/omnilane` 放进 `~/.claude/skills/`。
- **Codex**:把 `skills/omnilane` 放进或链接到 `~/.codex/skills/`。
- **Grok Build**:`grok plugin install <本仓库路径> --trust`
- **Antigravity**：[构建、严格验证并安装独立插件](docs/antigravity-plugin.md)。

### MCP server

`omnilane mcp` 会启动零依赖、跑在本机的 MCP stdio server,让任何支持 MCP
的宿主无需安装 skill、也不用加路由提醒,即可发现并调用 omnilane。在宿主
配置里指向已安装的 CLI 即可:

```json
{
  "mcpServers": {
    "omnilane": {
      "command": "omnilane",
      "args": ["mcp"]
    }
  }
}
```

Server 提供 `route`,以及一组只读查询工具:`list_lanes`、`explain`、`validate`、`dry_run`、`jobs_list`、`jobs_status`、`jobs_result`、`jobs_stats`、`jobs_audit`、`doctor`。
`route` 默认只读 `advise` 模式;选择 `work` 的调用必须同时提供明确的
`workdir`。

唯一的运行需求是 Node.js(不装任何 npm 包);也可以直接
`npm install -g omnilane`,CLI 连同 MCP server 一起装好。

## ⚙️ 自定义设置

三层,全部可选:

1. **交互菜单** — `scripts/configure.sh` 列出可配置的通道,让你逐条选
   厂商 → 模型 → 推理档位(有建议清单,也可自由输入未来的新模型名),
   写进 `~/.omnilane/routing.local.yaml`。多厂商 `consult` 会被刻意跳过,
   如需修改请手动编辑。`install.sh` 装完会主动询问。
2. **`~/.omnilane/routing.local.yaml`** — 手改覆盖文件,格式同 `routing.yaml`,
   本机优先。参考 `routing.local.yaml.example`。
3. **`~/.omnilane/local.sh`** — 机器专属的可执行文件路径、代理、认证包装;
   每个执行器都会加载,永不进版本控制。参考 `local.sh.example`。

随时检查结果:

```
scripts/dispatch.sh --list     # 生效表,标出候选链降级与关闭的通道
```

## 📖 命令参考

```
omnilane list | route … | jobs … | configure
eval "$(omnilane completion bash)"
source <(omnilane completion zsh)
omnilane completion fish | source
omnilane mcp
omnilane release-audit [--target VERSION] [--json]
omnilane ui start
omnilane ui status
omnilane ui url
omnilane ui stop
omnilane doctor [--json] [--strict] [--probe V [--probe-timeout SEC]]
omnilane benchmark [--json] [--run] [--vendor V] [--cost-per-call V=USD]
dispatch.sh [--background] [--live|--single-shot] [--dry-run] [--thread NAME] [--mode advise|work|sysops] [--workdir DIR]
            [--vendor V] [--model M] [--effort E] [--timeout SEC] [--job-timeout SEC]
            [--caller-context FILE | --operator-asserted-human]
            LANE "TASK"
dispatch.sh [--json] --list [--json]
dispatch.sh [--json] --explain LANE [--json]
dispatch.sh [--json] --validate [--json]
jobs.sh [--json] {list | status ID | result ID}
jobs.sh [--json] list [--lane L] [--vendor V] [--status running|done|dead|pending|cancelled|expired]
jobs.sh wait ID [--timeout N]
jobs.sh cancel ID
jobs.sh rm ID
jobs.sh [--json] stats [--last N] [--lane L] [--vendor V]
jobs.sh [--json] recommend [--last N] [--lane L] [--min-samples N]
jobs.sh audit [--last N] [--json]
jobs.sh prune [--keep N] [--older-than DAYS] [--apply]
configure.sh
omnilane configure set LANE SPEC
omnilane configure get LANE
omnilane configure unset LANE
omnilane configure list
omnilane configure diff
```

`configure diff` 在两份视图中保留 `local.sh` 的相同本机可用性设置，因此比较的是路由覆盖，而不是本机程序设置缺失造成的差异。 任一检查失败时，会返回该退出状态并说明失败阶段，而不会输出比较结果。

`configure get` 会传递检查失败的退出状态，不会返回不完整数据或误报通道不存在。`configure list` 会报告存在性检查错误；覆盖配置确实缺失或为空时仍正常成功。

`configure set` 先验证临时候选配置，再发布，并保留现有文件的权限模式。读取现有路由内容失败、验证程序意外失败或目标通道出现结构错误时，原配置保持不变；可用性警告和其他通道错误仍按既有规则处理。

`configure unset` 先完成读取与筛选，再沿用原本的就地写入方式更新目标文件。读取或筛选失败时原内容不变；写入失败会报告错误，但不保证回滚。

Bash、Zsh 和 Fish 补全包含文档中的顶层命令、目标命令和作业命令组。选择补全只会填入命令文字，不会执行作业操作。

未指定 `--vendor` 时，`benchmark` 从有效路由列表获取供应商，并忽略仅用于显示的 `unavailable` 标记。如果没有可用于 benchmark 的供应商，会以退出码 2 报告未找到已配置供应商；默认仍是干跑，不调用供应商。

作业的 `list` 和 `status` 使用一致的观测状态。`dead` 表示没有记录退出码，且工作进程的 PID 无效或已不存在；它不会出现在 `--status running` 中，可用 `--status dead` 筛选。`result` 会说明未记录退出码，不再误称进程仍在运行。尚无 PID 的启动阶段仍沿用 `running` 状态，不会推测退出码。

后台作业需要 Perl 监督，使取消能终止受监督的进程组。
监督本身不增加整体作业期限；没有适用的作业超时设置时，元数据仍为 `job_timeout: null`。
受监督的单次调用使用 Perl alarm，超时可能返回 142；整体作业期限到期返回 124。
`jobs close` 最多等待 11 秒，包含进程组清理。

`--thread NAME` 可在多次单次派发间延续命名的 Claude、Codex、Grok 或 Gemini
对话。0.33.0 会固定厂商、模型、effort 与实际工作目录；使用
`jobs.sh threads`、`threads show NAME`、`threads rm NAME` 管理本地状态，
删除状态不会删除厂商端会话。

退出码:`2` 用法错误(包括厂商值无效,或指定厂商不在该通道)、`3` 通道已关闭、
`4` 候选链没有可用 CLI,或指定厂商已配置但其 CLI 不可用、
`5` 第一轮成功评审太少、`6` 第二轮没有任何反驳成功、`86` 拒绝嵌套派发、
`87` 等锁超时、`124` 整体任务超时;
其余直接透传工作端自己的退出码。

后台任务需要 Perl 监督程序才能取消整个进程组；只有监督程序不会增加总时限，未设置时 `job_timeout` 仍为 `null`。单次调用另由 `scripts/lib/call-timeout.pl` 计时，超时返回 142；整项任务超时返回 124。`jobs close` 最多等待 11 秒，包括进程组清理。

受监督的任务会继承随机的 `OMNILANE_JOB_TOKEN` 和 `OMNILANE_JOB_ID`。取消或整项任务超时后，监督程序会查找携带完全匹配令牌、且在任务之后启动的进程，处理通过 `setsid` 等方式离开组的残留；正常完成时只计数。`jobs --json status` 增加 `"leftovers":{"reaped":N,"remaining":M}`，文本状态有残留时会附上 `leftovers=M`。macOS 的 `/bin/bash` 等平台程序会隐藏环境，清除环境的进程也无法用此方式找到。

### 在取消或整项任务超时后确认清理

取消命令退出不代表没有残留进程。请针对具体任务逐项检查，不要只凭取消命令的退出码判断所有辅助进程均已停止：

```sh
JOB_ID='<the-job-id>'
omnilane jobs cancel "$JOB_ID"
omnilane jobs --json status "$JOB_ID"
JOB_DIR="${OMNILANE_HOME:-$HOME/.omnilane}/jobs/$JOB_ID"
WORKER_PID="$(cat "$JOB_DIR/pid")"
ps -o pid=,ppid=,pgid=,lstart=,stat= -p "$WORKER_PID"
```

用 `omnilane jobs --json status JOB_ID` 查看实际退出码（通常取消为 143、整项超时为 124）以及 `leftovers.remaining`。若已启用完成收件箱记录，该任务的收件箱收据必须报告同一结果；收据仅记录结果，本身不能作为进程已静止的证明。0 表示监督程序最后一次扫描没有发现残留；缺失、`unknown` 或非零都不能当作 0。清理在两秒窗口内重新扫描，最后一次 KILL 前再次核对 PID 与启动时间。[验证命令及限制](README.md#verify-cleanup-after-cancellation-or-whole-job-timeout)。

`jobs recommend` 只读取已验证的公开元数据与退出码，按成功率、样本数、名称排序；默认至少三个已完成任务，不读任务或结果正文，也不改路由。`doctor --probe V` 才会实际发出一次有时限的 advise 调用，只报告可用性、模型、耗时与响应字节数；不加 `--probe` 就保持离线。`benchmark` 使用 `benchmarks/workloads.tsv`，默认只预演；`--run` 才会调用供应商，成本只按你提供的 `--cost-per-call` 估算。

`arbitrate` 默认关闭，可在 `routing.local.yaml` 设置 `arbitrate: vote codex,claude,grok -`，或通过配置菜单从 codex／claude／grok／gemini 选择 1–4 位投票者。每轮每位投票者各调用一次，调用方负责综合判断；将强度字段设为 `2` 会加入针对分歧的辩论轮。也可设置 `arbitrate: exec /path/to/script -`：脚本接收 `MODE WORKDIR EFFORT PROMPT_FILE OUTPUT_FILE`，将结论写到 `OUTPUT_FILE`，接口见 `scripts/runners/run-exec.sh`。

## 🎭 模式

- **advise（默认）**：本地只读分析；供应商支持时可用原生网页／搜索工具。保留模型连接，限制修改工具；不同供应商的 X／网页搜索能力并不等同。
- **work**：文件与命令操作限于显式 `--workdir`，关闭代理工具网络访问，保留模型连接。不支持的强制边界在调用模型前停止，不会静默切换为 sysops。
- **sysops**：每次派工显式选择，开放代理工具、文件和网络访问；不作为通道默认值，任务必须列明允许的操作。

CLI 省略 `--workdir` 时默认使用调用端当前目录；任务说明仍应明确工作目录。MCP `route`／`dry_run` 的 work 接口则单独要求明确的 `workdir`。

Codex 和 Claude 的三种模式使用不同策略。Agy advise／sysops 使用独立的原生会话设置，不替换订阅认证；Agy 1.1.27 work 已使用四个经过验证的工具及原生终端沙箱完成限定的新建／续接验收：工作目录内读写、修改、编译及越界写入拒绝通过。外部临时文件／缓存读取也受限；每次启动重写明确设置，不宣称设置全程不可变。另一次正式 work 实时／FIFO 两轮验收已通过前轮读回、越界写入拒绝及正常关闭，源文件保持不变。Grok advise 使用原生工具允许／拒绝规则；Grok 1.0.13 的完整单次 `plain` 路径已验证原生关键词搜索、抓取网页及写入拒绝，采用内部网页工具 ID 和每项作业独立的 MCP 就绪状态，不关闭钩子。`CONTEXT_MODE_MCP_SENTINEL_DIR` 已设置为非空值时，会在调用模型前报告冲突，不覆盖原设置。原生子进程网络隔离仅支持 Linux，因此 macOS Grok work (default) 仍保留前置检查；Grok 实时模式仍要求显式 sysops，这次 advise 结果不扩展到其他路径。OpenRouter 仍仅支持 advise；其他供应商不自动纳入这份四供应商契约。证据范围见[日期化运行验收表](docs/model-capabilities-2026-09.md#f-mode-runtime-gate-2026-09-06)。

macOS 上的 Grok work：操作者可以只在 `routing.local.yaml` 中加入 `option.grok-macos-work: unconfined`，启用**没有隔离**的单次 work。默认关闭；关闭时，macOS 的 work 候选链会跳过 Grok。开启时 `doctor --strict` 会失败。详见[选项、风险与 Grok 工作者必须使用的任务书模板](docs/grok-unconfined-work.md)。

## 🔒 内置安全机制

- **禁止嵌套派发** — 工作端不得再往外派(`OMNILANE_DEPTH` 守卫,退出码 86),
  杜绝 AI 叫 AI 的额度连环烧。
- **Codex 排队锁** — 同一目标目录的 codex 派发自动串行化(锁以规范化后的
  workdir 为键);崩溃残留的锁以所有者 PID 检测后安全接管。
- **看门狗** — 每个工作端跑在 `timeout`/`gtimeout` 之下,两者皆无时退到
  perl-alarm 后备(原生 macOS 就是这种情况),卡死的 CLI 不会挂一整晚。
  上限作用于**每次 CLI 调用**,优先级从高到低:`--timeout SECONDS` > 单通道
  `OMNILANE_TIMEOUT_<LANE>`(通道名大写、`-` 换成 `_`,如
  `OMNILANE_TIMEOUT_HARD_JUDGMENT`) > 全局 `OMNILANE_TIMEOUT`(默认 600 秒)。
  它是单次调用的防卡死看门狗,不是整个任务的时间预算:会重试的 vendor(grok)
  或 vote 面板(评审 × 轮次)会发起多次调用,总耗时可能是该值的数倍。
- **整体任务保险丝** — 可选的 `--job-timeout SECONDS` 用同一个进程组监工,
  一次覆盖等锁、重试、所有评审和轮次。优先级为参数 >
  `OMNILANE_JOB_TIMEOUT_<LANE>` > `OMNILANE_JOB_TIMEOUT` > 关闭；唯一的自动例外
  是 Codex 在 Git worktree 外执行 `work` 时，若未设置整体上限，就沿用解析后的
  单次调用看门狗作为整体保险丝，上限为监工支持的 999999999 秒。到期会清理
  受监工的进程组并返回 124。这个自动保险丝需要内置的 Perl 监工；若环境
  无法使用，派发会警告但仍通过原有单次调用看门狗路径执行非 Git 工作；若连
  单次看门狗工具都没有，该路径会另外警告。
  完整深度代码审查建议从 2–4 小时
  (7200–14400 秒)起步,单次调用看门狗可先设 30 分钟;这些只是建议值,
  不会写死为默认值。
- **后台作业生命周期** — `--background` 的工作端跑在自己的 process group,
  调用端退出也不受影响;被杀会落盘退出码,`jobs.sh status` 会报 `dead`
  而不是永远显示 `running`。
- **完整任务传输** — 纯 API 目标接收全文；供应商报告模型上下文超限时退出码为 2。Claude、Codex、Grok、Gemini 和 vote 超过传输上限时，将全文存入工作目录 `.omnilane-tmp/job-<UUID>/`，发送含字节数和 SHA-256 的文件指针。原生交接与 `--inherit` 采用相同字节检查，其余目标超限则拒绝。所有层级均有 1,048,576 字节的失控输入防线，不保证模型能读下全文。预演不创建任务文件，仅在任务会改走文件时列出层级。暂存文件与纯 API 请求正文逐字节保留 stdin 任务，含尾部换行；参数形式的任务照 main：读取任务文件的 runner（Codex、Grok、exec、纯 API）会收到 `task.txt` 补上的那个换行，以单个 CLI 参数传递的 runner（Claude、Gemini、OpenCode、Kimi、Qwen）与实时首条消息则去掉尾部换行。目录权限 0700、文件 0600，工作或讨论串回合结束时清除，即时追加消息文件保留至关闭。投票第二轮仅缩短模型意见。详见[任务传输](docs/task-transport.md)。

## 📬 实时邮箱

单次调用的 `--timeout` 覆盖整个常驻会话，完成一轮不会停止或重置计时。Claude、Gemini 只有在所有已发送轮次都取得供应商 SUCCESS、且有可用输出时，才将已回答后的超时视为成功，输出末尾标记 `closed by per-call timeout after Ns; last turn completed`；Gemini 尾部的取消错误不会推翻已完成轮次。仍有未回答轮次时保留退出码 142，标记 `CALL_TIMEOUT`，`jobs.sh stats` 同时计入 `failed` 与 `call_timed_out`。读完回答请尽快用 `jobs close ID` 关闭；一次性的后台任务可用 `--single-shot`。

实时邮箱是受支持模式的常驻后台派发，不是一次性派发。派发方以 `--background` 打开后，运行中仍可追加指令，并负责用 `jobs.sh close ID` 收尾。即使无人处理，它也不会永久存在：空闲上限或已配置的整个作业超时（`--job-timeout`）到期后都会终止它。

```bash
scripts/dispatch.sh --background --vendor claude hard-judgment "检查超时测试失败的原因"
# 将 dispatch 显示的作业 ID 保存为 $ID
scripts/jobs.sh send "$ID" "再检查重试路径。"
scripts/jobs.sh watch "$ID"
scripts/jobs.sh tail "$ID" --lines 20
scripts/jobs.sh close "$ID"
scripts/jobs.sh retry "$ID" --background
```

前台派发与前台 `jobs retry` 在作业失败时也会打印已保存的公开输出，再返回该作业的非零退出码。后台派发保留原有 job ID 输出。

`watch` 跟随 `$JOB_DIR/events.jsonl`；`tail` 读取 `out.txt`。Claude 和 Gemini 保留受支持模式的后台自动实时行为。Codex／Grok 默认一次性，必须显式 `--background --live`；Grok 的 advise／work 实时请求会在启动前被拒绝，因为 ACP 不强制这些模式的边界。不支持实时模式的供应商立即失败。`--single-shot` 强制一次性执行。`--idle-timeout SECONDS` 默认 900 秒，`0` 禁用空闲上限。

Grok 实时作业要求显式传入 `--mode sysops`；工作目录默认是当前目录，也可以通过 `--workdir DIR` 指定。

空闲时不会发出 API 调用，也不会产生 API 费用。默认若 900 秒内没有新邮箱消息或新结果事件，worker 会自动收尾；整个作业超时仍是外层上限。处理结束可提前执行 `close`。向已结束或不是实时邮箱的作业执行 `jobs.sh send` 会明确报错并失败。即发即忘的工作、没有实时支持的供应商，或需要从干净状态重新运行的情况都不适用；请新建一次派发，或在作业完成后使用 `retry`。

## 🎯 目标编排

`omnilane goal` 是由领班驱动的工作台账。循环由调用方负责，也就是打开目标的代理会话或终端用户：派发一个作业，从完成收件箱或 `omnilane jobs wait` 取回结果，决定下一个作业，再重复执行。作业数量和秒数预算默认均不设上限；只有传入 `--budget-jobs N` 或 `--budget-seconds S` 时，才会启用对应的硬上限。omnilane 只负责记账；每次 goal dispatch 前都会检查调用方设置的上限和默认启用的重复失败熔断器，领班关闭目标时才汇总报告。

```bash
GOAL_ID="$(omnilane goal open "修复不稳定的结账集成" \
  --budget-jobs 4 --budget-seconds 900 --workdir /path/to/repo)"
JOB_ID="$(omnilane goal dispatch "$GOAL_ID" --single-shot --mode work hardest-coding \
  "重现结账失败，完成最小修复并验证")"
omnilane jobs wait "$JOB_ID" --timeout 900
omnilane jobs result "$JOB_ID"
```

记录成功或关闭目标前，请先检查 wait 的退出码、读取 `omnilane jobs result "$JOB_ID"` 并验证改动。

```bash
omnilane goal note "$GOAL_ID" "结账集成测试已通过"
omnilane goal close "$GOAL_ID" --summary "结账集成已稳定"
```

更新中断后，失败次数会从持久化工作记录重建，不会重复计数。`goal close` 只在报告写入成功后关闭目标；若写入失败，修正错误后可重试关闭。

目标忙碌时会显示只读的锁持有者诊断，并保持退出码 75。不会自动移除锁；记录中的 PID 无法证明持有权，因此恢复前仍须人工确认。

目标状态与报告会如实显示 `dead` 和 `missing`，不再误称仍在运行。任务状态证据不可用或不一致时显示 `unknown`，不编造退出码或失败次数。各任务秒数仍是提交后的经过时间，并非实际运行时间；目标预算不变。每个未完成任务各做一次最多两秒的本地状态查询。

正常清理已完成任务的文件后，目标仍保留已验证的退出码、完成时间与截至完成的经过秒数。状态与报告会另行标注 `artifacts=missing`。没有已记录完成结果的任务仍保持缺失或未知，清理不会产生虚构的结束结果。

目标派工会先持久化意图并预留一个任务名额，再以一次性的领取记录，在启动前绑定意图与生成的任务 ID。`spent_jobs` 仍统计已记录任务；`reserved_jobs` 表示尚未确认的提交。未确认或损坏的账本会阻止新派工与结案。对账只修复记录，不启动任务、不编造退出码，也不重试结果不明的提交。

带线程的目标派工，其 stdout 只输出确切的任务 ID；验证 ID 后，对应的线程通知会显示在 stderr。直接后台派工仍保留原有的“通知加任务 ID”stdout 格式。

`goal dispatch` 会启动后台任务，不支持 `--dry-run`；该选项会在目标状态发生变化前被拒绝。要预览路由，请直接使用 `omnilane dispatch --dry-run [options] LANE "TASK"`。 直接预览不会继承目标的工作目录；需要时请传入 `--workdir DIR`。

目标预算记录必须使用 JSON 整数，不接受布尔值或数字字符串。可选上限仍是 `null` 或 1..999999999；计数器必须非负且位于支持的数值范围。无效字段会在更新账本或派工前被拒绝。工作目录路径不支持制表符、回车、换行或 NUL；普通空格与 Unicode 仍受支持。

派工报错或结果丢失时，先查看 `goal status` 再决定是否重新提交：再次执行相同命令仍会创建新意图，因此保证的是每个意图最多启动一次，而不是所有相同命令自动去重。对账需要有效的已有任务 PID／退出码证据；若在对账前清理证据，预留名额会保持未确认。已完成对账的目标历史不受清理任务文件影响。旧目标仍可读取，不会自动回收过期锁或恢复结果不明的意图。

后台任务开始收尾后，HUP/TERM 不会改写已选定的退出状态。完成通知会跳过已消费记录，每次提示最多发送十条，包括无法读取记录的通知。

目标状态保存在 `$OMNILANE_HOME/goals/<goal-id>/`。使用 `goal status` 可以查看预算用量、熔断次数，以及各作业陆续写入的元数据和退出状态。`goal close` 会写入 `report.md` 并打印路径。单个且做法明确的任务直接派发即可；传入预算参数后，对应的上限是硬限制，并不保证任务完成。

## ❓ 常见问题

<details>
<summary><b>这些订阅我全都要有吗?</b></summary>

<br/>

不用。每条通道都是候选链,派工时采用本机实际装了的第一个候选。只有一份订阅时,
整张表会收敛到那一家;整条链都没有的通道自动关闭,不会报错。运行
`omnilane doctor` 可以看到这台机器现在实际接得到什么,`routing.local.yaml.example`
也附了常见情形的起手配置(只有 Claude、以 Codex 为主、没有 Codex)。

</details>

<details>
<summary><b>omnilane 会不会把我的代码送到新的地方?</b></summary>

<br/>

不会多出新的去处。派工是调用你早就装好也登录过的厂商 CLI,所以代码只会到达
你本来就在用的那几家。执行器在调用订阅制 CLI 前会剥掉 API 密钥环境变量,避免
一把残留的密钥把你悄悄切到按 token 计费。唯一的例外是 direct-API vendor 家族
(`openrouter`、`deepseek`、`zai`、`mistral`、`groq`、`cerebras`),它们本来就是
拿你配置的密钥直调该提供商的 API——这几家只做 advise,不会改文件。

</details>

<details>
<summary><b>0.63.0 在困难通道如何排列 Fable 5.2、Carbon、Opus 5.5 与 Sol？</b></summary>

<br/>

快照 `aa-v5.0.1-2026-11-13-v2`（AA Intelligence Index v5.0.1）在六条价值通道前段完整采用 `scripts/aa_rebaseline.py value` 链，其余计分行按原有相对顺序留在备援尾段：

- **`hard-judgment`：** Claude Fable 5.2 xhigh（62 分；需 Claude Code 2.1.321 以上）在 HLE（0.689）、Briefcase analytical Elo（1927）、CritPt（0.357）均为整条链最高，后接 Fable 5.2 medium 与 low；第一个 Codex 行 GPT-6.1 Sol xhigh（第 9 顺位）分别为 0.526、1691、0.317。
- **`hardest-coding`：** Gemini 4 Carbon High（60 分；Terminal-Bench 4.0 0.618，AA 跑一次指数约 $2,020）与 Carbon Low（54 分）排在价值前段最前，第 3 顺位为 Claude Opus 5.5 high（52 分；未验证 Carbon 的主机首选）。Fable 5.2 xhigh（Terminal-Bench 0.616、SciCode 0.656，跑一次指数约 $11,742）排在十个价值行之后的第 11 顺位备援首行，后接第 12 顺位 GPT-6 Astra xhigh（约 $3,746）与第 13 顺位 Opus 5.5 xhigh（约 $4,766）。
- **其余重排价值通道：** GPT-6.1 Sol xhigh（52 分）领头 `bulk-mechanical`，Claude Sonnet 5.5 xhigh（50 分）领头 `taste-final`，Gemini 4 Carbon Medium（58 分，其次 Opus 5.5 high）领头 `ui-draft`，GPT-6 Astra medium（52 分）领头 `long-context`；Astra xhigh（55 分）保持 `consult` 第一。Carbon 与 Hydrogen 均需通过 `omnilane resign` 主机传输验证。各通道重排前后对照与完整测量数值见 [`docs/reports/aa-lane-rerank-2026-11-13.md`](docs/reports/aa-lane-rerank-2026-11-13.md) 与 [`docs/model-capabilities-2026-09.md`](docs/model-capabilities-2026-09.md)。

</details>

<details>
<summary><b>为什么通道都不用 <code>max</code>？</b></summary>

<br/>

推理强度按任务选择，不默认越高越好。2026-11-10 重排之后，包括 `hardest-coding`
在内，没有任何通道的链包含 `max` 行：每条通道都按性价比优先排序，而 `max` 最贵、
提升很小（Fable 5.2 的 max 是 65 分，xhigh 是 62 分）。需要时仍可用 `--effort max`
明确指定；显式的 `--model` 和 `--effort` 始终覆盖这些通道默认值。

</details>

<details>
<summary><b>通道首选的 CLI 没装会怎样?</b></summary>

<br/>

派工会沿着候选链往下走,用你手上有的第一家。不花任何额度就能先看决策:

```bash
scripts/dispatch.sh --explain hardest-coding   # 逐候选解释
scripts/dispatch.sh --list                     # 整张生效表
scripts/dispatch.sh --dry-run hardest-coding "…"   # 完整解析后的计划,不调用模型
```

</details>

<details>
<summary><b>被派工的模型会不会乱改我的文件?</b></summary>

<br/>

除非你明确要求修改。派工默认是 `advise`，通过各厂商的只读沙箱或原生工具权限
保持只读，并保留支持的网页搜索。一般修改使用 `--mode work` 和明确的 `--workdir`，
关闭代理工具网络，但保留模型连接。`--mode sysops` 是 Codex、Claude、Grok、Agy
各自独立的完整权限策略，不是 work 的别名；只有任务明确允许超出 work 边界的
操作，例如服务管理，才逐次选择，永远不作为通道默认值。
工作端也不能再往外派——深度守卫会用退出码 86 拒绝嵌套派工,一道
命令不可能失控变成一整串 AI 烧你的额度。

</details>

<details>
<summary><b>派工被拒了，是哪一种拒绝？</b></summary>

<br/>

三个代码，三种不同的修法。先运行 `omnilane doctor`——它的 `transport-overlay`
检查会直接告诉你问题出在本机配置还是你的请求。

`missing-caller-context`——没有身份送到闸门。真人加上
`OMNILANE_AA_OPERATOR_ASSERTED_HUMAN=1` 或 `--operator-asserted-human`。
模型通常什么都不用做：dispatch 会从启动它的 CLI 读取身份。读不到时运行
`omnilane whoami`，它会打印可以带的 `--caller-context FILE`，或说明读不到的确切原因
（缺 `--effort`、模型别名、查无评分行）。模型不得替自己主张真人豁免。

`runtime-mapping-unverified`——目标没有已验证的本机请求选择器。
`omnilane doctor` 及其 `--json` 输出会将每个未验证行列为 `WARN`，显示标识符、请求和
观察到的模型及强度（如有记录）、失败类别与原因、上次探测时间、
证据路径（不显示内容）以及下一步。环境原因造成的失败会给出
`omnilane resign --retry-failed --vendor VENDOR`；已确认的失败不会
自动重试，需要检查请求、CLI 和供应商映射。
证据损坏时，诊断会指出路径，并说明如何从已知完好的备份
恢复，或明确发起探测、将新证据写入新目录。配额造成的拒绝
会持续到供应商配额恢复。

`invalid-policy-input` 搭配 "transport contract evidence changed"——以上皆非。
是 overlay 本身加载失败，因此**所有厂商**都会被拒。常见成因是厂商 CLI 升级：
overlay 钉住每家的可执行文件与 runner 脚本哈希，而 Codex 与 Claude 的证据路径
内嵌版本目录，升级后是文件消失而非哈希改变。带标签的证据只降级自己那一家；
未标签的证据（例如探测清单）仍会关闭整个闸门。doctor 会指出文件与厂商，
来源已批准时 `omnilane resign` 会以零请求重新钉住（随后由派工逐条确认），重签流程写在派工技能里。

`target-above-effective-ceiling`——没有坏掉的东西。目标的分数高于调用方。
`required_caller_effort` 会写出调用会话需要的推理强度；标有 `caller_degraded`
的调用方，是由没有记录推理强度的工具启动的（Codex 的心跳自动化就是这样），
会按该模型的最低档计算。

</details>

<details>
<summary><b>映射上的证据等级是什么意思？</b></summary>

<br/>

它说明这次探测把「谁回答的」钉到多紧。它**不影响**你能不能派工。

`billed-model`——供应商自己说出它计费的模型。claude 放在 `modelUsage`；
grok 在 `--output-format json` 下也一样。这是供应商开的收据。

`client-echo`——CLI 记下自己送出的模型，而且那笔记录与你的请求相符。
codex 记在 session rollout，agy 写进 `cli.log`。这是 CLI 自己抄的订单，
不是收据：它证明请求照原样送出去了，不能证明是谁接的。

`selector-only`——CLI 收下选择器，其余不表态。v0.42.6 之前探测的每一条映射
都是这一级。它照样能派工，只是三级里最弱的一级；`omnilane doctor` 会点名
哪几家值得重探。

三者都不能证明上游供应商身分，也都不会让任何车道被拒。等级是从探测产出的
东西推导出来的，不是按厂商指定，所以哪支 CLI 开始汇报计费模型，下一次重探
就会自动升级，omnilane 不用改。

</details>

## 📊 默认值与数据来源

0.63.5 已批准的快照为 `aa-v5.0.1-2026-11-19-v2`（88 行实测、22 行衍生分数、68 个别名、3 行比较数据）。[批准依据](docs/reports/aa-rebaseline-2026-11-19-v2.md) · [随包配置](routing.yaml)。

0.63.0 的历史基线：

默认通道配置依据 Artificial Analysis Intelligence Index v5.0.1 快照
`aa-v5.0.1-2026-11-13-v2`（操作者 2026-11-14 批准），由 2026-11-10 的 85 个 AA
模型页加上 2026-11-13 的 4 个 Gemini 4 Hydrogen 模型页合并而成（75 行实测计分，另
23 行仅限显式指定的衍生上限不进入车道）；六条价值通道前段按这些分数和各通道自己的测量采用
`aa_rebaseline.py value` 链，v5.0.1 不再计分的行直接去掉，不沿用旧分数
（[重测报告](docs/reports/aa-rebaseline-2026-11-13-v2.md) ·
[全车道重排报告](docs/reports/aa-lane-rerank-2026-11-13.md)）。这些是意见不是定律——
设置菜单和 `routing.local.yaml` 就是让你不同意用的。评审团(arbitrate)
默认关闭;要用就在 `routing.local.yaml` 写
`arbitrate: vote codex,claude,grok -`(从四家里任选 1-4 个评审),
或改用 `exec` 厂商指向你自己的多模型审查闸脚本。完整工作笔记(含各评测的
但书)见 [`docs/model-capabilities-2026-09.md`](docs/model-capabilities-2026-09.md)。

## ⚠️ 已知限制

- **Antigravity 的 print 模式工具调用在现行 CLI 版本不稳定**(可能被拒或
  返回无效参数)。long-context 通道的设计本来就是"把内容贴进任务"的长文
  整合,不受影响;要*读取仓库*的咨询请用 claude/codex 候选。
- **Grok 推理强度：**显式指定的 `low`、`medium`、`high`、`xhigh` 会通过 `--reasoning-effort` 传给 CLI；`-` 使用 CLI 默认值。请求的组合仍需有完全匹配的评分和本地传输验证。

- **非 Git 的 Codex work 仍受支持。** 部分 Codex CLI 版本可能在 Git worktree
  外卡住，因此上面的自动保险丝会限制这个场景并清理受监工的进程组。Omnilane
  不会自动执行 `git init`，也不要求用户创建仓库。

## ⬆️ 升级注意：旧版本启动的任务

`jobs close` 和 `jobs cancel` 必须先由 `ps` 确认进程启动时间符合 `pid.start` 或 `inbox.holder.pid.start`，才会发送信号。旧版本任务没有这些文件：PID 仍在使用时，两个命令不发送信号并返回 1。用 `ps -o lstart=,command= -p PID` 核对；确认确实是该任务进程后，才由你手动用 `kill -USR1 PID` 关闭，或用 `kill -TERM PID` 取消。如果是其他进程，保留它；原任务已消失时，可手动把任务目录移到回收站。PID 已不存在时沿用原行为；旧任务的 `status`、`wait`、`rm` 仍按 `kill -0` 判断。升级后新启动的任务不受影响。

上述操作与 `jobs wait`、`jobs rm`、`dispatch` 需要可用的 `ps`。macOS 沙箱可能禁止 `/bin/ps`，因此会拒绝运行，派发任务即使有 `--caller-context` 也不会启动；已有退出码或已记录 PID 经 `kill -0` 确认不存在时，仍可回答。请在普通终端运行，或按你的权限机制批准沙箱外运行；无法读取 PID 不代表进程已死。

如果启动时间文件无效且 PID 存在，`status` 显示 `unknown (invalid start time file)`，`wait`、`cancel`、`close`、`rm` 都拒绝操作；先用上述 `ps` 命令核对。如果存活 PID 的启动时间与记录不同，则视为其他进程：`status` 显示 `dead (worker gone, no exit recorded)`，`cancel` 显示 `not running`，不干扰该进程，并在标准错误中提供比对命令。

## 🌱 状态

omnilane 现有 13 个派工 vendor——4 个框架原生(codex、claude、grok、gemini)、3 个聚合/溢流 CLI(kimi、qwen、opencode),加上 6 个免 CLI 的 OpenAI-compatible direct-API vendor(openrouter、deepseek、zai、mistral、groq、cerebras)——全部走统一 runner 契约并附 contract 测试,另有 Claude Code `SessionStart` 自动提醒与 MCP stdio server 介面(`omnilane mcp`)。direct-API 与聚合 runner 皆以假可执行档做过契约测试;欢迎反馈真实模型使用经验。Grok/Antigravity 命令壳行为仍可能随 CLI 版本变动。欢迎提交 issue 与 PR。

项目文档：[贡献指南](CONTRIBUTING.md) · [安全政策](SECURITY.md) ·
[变更记录](CHANGELOG.md)

macOS 从 SSH 重签时，会先试探一个可用选项，再判定会话是否无法探测。详见[非 Aqua 会话与环境变量覆盖](docs/transport-overlay.md#non-aqua-probe-sessions)。
