<div align="center">

# omnilane

<img src="docs/hero.zh-CN.png" alt="omnilane 把每个子任务派给 Claude Code、Codex、Grok、Antigravity 中最擅长的模型" width="820"/>

[![ci](https://github.com/Seraphim0916/omnilane/actions/workflows/ci.yml/badge.svg)](https://github.com/Seraphim0916/omnilane/actions/workflows/ci.yml)
[![license](https://img.shields.io/github/license/Seraphim0916/omnilane)](LICENSE)
[![version](https://img.shields.io/github/v/tag/Seraphim0916/omnilane?label=version)](https://github.com/Seraphim0916/omnilane/tags)

[English](README.md) · [繁體中文](README.zh-TW.md) · **简体中文** · [日本語](README.ja.md) · [한국어](README.ko.md)

</div>

## omnilane 是什么？

omnilane 让 Claude Code、Codex、Grok Build 或 Antigravity 按工作类型，把每个子任务派发给最合适的模型——通过同一套本地命令整合你现有的模型订阅或支持的 API，权限明确、结果可查，无需额外托管服务。

## 三步快速上手

需要准备：

- 至少一个已安装并登录的 CLI：`claude`、`codex`、`grok`、`agy`。`agy` 在这里的供应商名称是 `gemini`；用不到 Google 的 `gemini` 程序。
- Python 3.9+，以及附带 npm 的 Node.js。Mac 上的 Python 若无法使用，请执行 `xcode-select --install`。Linux 还需要 `ps` 和完整的 Perl；精简版 Debian、Ubuntu 可用 `apt-get install python3 procps perl` 补齐。

请在该 CLI 已登录的终端中执行：

```bash
# 1. 安装并检查。doctor 显示“0 failed”就能继续，警告暂时不用处理
npm i -g omnilane
omnilane doctor

# 2. 只需设置一次。装了几家就在同一行列几家，例如 --vendor claude --vendor codex
omnilane resign --init --vendor claude

# 3. 先进入一个项目文件夹，再执行首次只读派发
cd path/to/your-project
env OMNILANE_AA_OPERATOR_ASSERTED_HUMAN=1 \
  omnilane route --mode advise --workdir "$PWD" triage "概述这个项目，不要修改文件"
```

- **应该看到什么：**第 2 步最后会显示类似 `omnilane: ready to dispatch: claude (35 rows)` 的一行，数字是通过的模型设置数。第 3 步直接打印答案。若被拒绝，信息以 `omnilane: refused` 开头并说明原因；有下一条命令时也会写出来。若显示 `no eligible available target`，请查看 `omnilane list`。
- **名词说明：**“通道”是一类工作，例如 `triage`；`advise` 是只读；“传输覆盖文件”是第 2 步在本地生成的证明文件，证明每个 CLI 真的使用指定的模型。
- **费用：**omnilane 免费（MIT 许可），没有自己的服务器。每次派发都使用你自己的订阅或 API 密钥。
- **第 2 步会用你的订阅发送真实请求**，并先打印总数：Claude 约 36 个、Codex 22 个、`agy` 21 个、Grok 4 个。加上重试，Claude 最多约三倍，其他家约两倍；同一行会显示上限。它逐一确认每种模型设置确实可用，AI 助手之后才能派发。想先试用可以跳过；只要有 `claude` 或 `codex`，第 3 步就能执行。
- **为什么要写 `--vendor`？**`omnilane doctor` 打印的 `omnilane resign --init` 没有带它。那样也能用，但会尝试全部四家。你没装的 CLI 会报告 `cli-not-installed`，并让命令以退出码 20 结束；其他家仍会设置好，并显示在最后一行。
- **只装了 Grok？** `triage` 没有 Grok 模型，第 3 步请改用 `bulk-mechanical`。`omnilane list` 会列出每条通道在这台电脑上会用什么。
- **以后再加装 CLI：**执行 `omnilane resign --vendor codex`，不要再用 `--init`。它会显示新 CLI 的来源和下一步。同意就照做，再运行一次第一条命令。
- 日常由 AI 助手以自身的调用方身份（`omnilane whoami`）调用 `omnilane route`；仅当**你本人在终端输入命令**时，才需加上 `--operator-asserted-human`（或 `OMNILANE_AA_OPERATOR_ASSERTED_HUMAN=1`）。
- 若 `--init` 返回退出码 20，请看含有 `Next:` 的各行：每行写出是哪一家、原因，以及该执行什么。列在 `ready to dispatch:` 后面的 CLI 已经可用。不能用的候选会自动跳过，实际路由按调用方分数上限与本地验证结果决定。

若要从源码安装，用下面两行代替第 1 步（需要 `git`）：

```bash
git clone https://github.com/Seraphim0916/omnilane.git
cd omnilane && ./install.sh
```

若 `~/.local/bin` 不在 PATH，`install.sh` 会打印一行 `export PATH=…`；请先把它加进 shell 配置文件，例如 `~/.zshrc`。然后打开新的终端，执行 `omnilane doctor`，再从第 2 步继续。

## 平时命令行升级如何运作

- **同一签名者与安装来源（无感重钉、不耗额度）：**当供应商 CLI 更新，或 omnilane 的执行器／探测引擎变更时，`omnilane resign`（或 `omnilane resign --daily`）会在已批准的来源下自动重钉新版工具，**不发送任何模型请求**。已验证条目可继续派发，并在实际派发时根据 CLI 回报的模型完成确认；只有从未探测、已过期或已变更的条目才消耗探测（如需整家重验可执行 `omnilane resign --vendor VENDOR --full`）。
- **派发时自动重钉（`0.65.0+`）：**`omnilane route`／`omnilane dispatch` 遇到过期的供应商（`cli-changed`／`runner-changed`）时，只要签名者与安装来源仍在已批准范围，会自行执行同样的就地重钉，**不发送任何模型请求**，在 `stderr` 打印一行后继续派发；任一闸门未通过仍照常拒绝，覆盖文件不变。可用 `--no-auto-repin` 或 `OMNILANE_AUTO_REPIN=0` 关闭。
- **签名者或安装来源变更（需人工批准）：**omnilane 会暂停并要求人工在交互式终端通过 `omnilane doctor` 检查和批准。完整说明见 [`docs/UPGRADING.md`](docs/UPGRADING.md) 与 [`docs/transport-overlay.md`](docs/transport-overlay.md)。

## 日常使用与通道速查

先运行 `omnilane list` 查看当前生效的通道。通道是本地已验证候选的优先顺序列表，不保证每个模型均已安装，也不代表供应商调用失败后会自动换家重试。

| 通道 | 适用场景 | 常用模式 |
|---|---|---|
| `triage` | 初步检查、风险扫描、快速了解项目 | `--mode advise` |
| `bulk-mechanical` | 重复性实现、例行修改、修复测试 | `--mode work` |
| `hardest-coding` | 高难度代码实现、深度调试 | `--mode work` |
| `hard-judgment` | 架构审查、第二意见 | `--mode advise` |

完整通道表见下方参考资料的通道一览。直接在终端复制粘贴以下命令手动运行时，请加上 `--operator-asserted-human`（由 AI 助手调用时免加）：

```bash
omnilane list
omnilane route --mode advise --workdir "$PWD" triage "检查项目并列出主要风险"
omnilane route --mode work --workdir "$PWD" bulk-mechanical "修正 README.md 中已指出的错字"
omnilane route --background --single-shot --mode work --workdir "$PWD" bulk-mechanical "运行测试并修复失败项"
omnilane jobs list && omnilane jobs wait JOB_ID --timeout 60 && omnilane jobs result JOB_ID
```

`advise` 为只读；`work` 允许修改 `--workdir` 内的文件，并限制代理工具的网络访问（模型连接保持可用）。接受完成结果前，请检查输出、文件变更与相关测试。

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

## v0.67.0 新功能

- **使用 Claude Code 的主机，升级后请执行 `omnilane resign --vendor claude`。**评分快照换成 `aa-v5.1-2026-12-22-v1`。执行前，通道会跳过 Claude Opus 5.6 与 Sonnet 5.6，其他模型照常派发；其他 CLI 不必为这次升级重新探测。先用 `omnilane resign --check --vendor claude` 查看会发送几个请求，这个命令本身不发送请求。Claude Code 装在 `~/.local/share/claude/versions` 时约 11 个（含重试最多 31 个）；用 npm 或 Homebrew 安装、首次设置后没更新过时，35 行会全部重测，约 36 个（最多 106 个）。
- **Claude Opus 5.6 与 Sonnet 5.6：**两款各有五档评分（`max`／`xhigh`／`high`／`medium`／`low`：Opus 65／62／61／59／59，Sonnet 59／57／54／49／46）。五条通道更换首选：`hardest-coding` 改为 Opus 5.6（high）、`hard-judgment` 与 `consult` 改为 Opus 5.6（xhigh）、`fast-agentic` 改为 Opus 5.6（low）、`bulk-mechanical` 改为 GPT-6.2 Sol（high）。`omnilane workload-suite` 新增 16 道 `capability` 题，另有一份 23 道的较难题库；用 npm 安装时执行 `omnilane workload-suite --suite "$(npm root -g)/omnilane/benchmarks/hard-workloads.tsv"`。
- **首次使用更容易：**快速上手重写，完成首次设置后也能再加装第二家 CLI。`resign --init` 发送请求前先检查工具，Python 不能用时只打印一行说明，安装器会打印 PATH 那行与缺少的工具。npm 包补上 `subscription detect` 与 `native-context --install` 需要的文件。
- **`omnilane doctor` 的行为改变：**没有安装任何供应商 CLI 且没有可用通道时，或缺少 Python 3.9+、`ps`、完整 Perl 时，现在返回 1。预期返回 0 的脚本请调整。从未设置的供应商现在合并成一条，`--json` 也是。
- **CLI 更新与探测：**Claude Code 在 macOS 套件目录内更新后，不再每一版都要重新批准；此前批准的是旧位置时，请在终端执行一次 `omnilane resign --trust-origin claude`。Grok 提示钩子未加载时，`resign` 不再判为失败。未设置 `LANG` 与 `LC_ALL` 时，Homebrew Bash 5.3 不再崩溃。在 Linux 上，系统时钟校正后，`jobs cancel`、`close`、`status` 仍能识别运行中的任务。
- **退回 0.66.0：**若在 0.67.0 执行过 `omnilane resign`，请把升级后第一次执行留下的备份 `~/.omnilane/transport-contracts.local.json.before-resign-<日期>-<时间>` 复制回 `~/.omnilane/transport-contracts.local.json`；否则 0.66.0 读不懂新文件，会拒绝所有派发。在 Linux 上，请先让运行中的任务完成或取消；旧版读不懂新的任务记录。
- 请在没有任务运行时升级：`npm i -g omnilane@0.67.0`。自己保存的 `--caller-context` 文件要重新生成，旧文件会被拒绝。

## v0.66.0 新功能

- **升级后请在每台主机执行 `omnilane resign`：**已批准的评分快照换成 `aa-v5.1-2026-12-19-v1`（AA Intelligence Index v5.1），需要更新传输证明。可执行文件未变的行沿用旧证据，只探测没有证据的新行。
- **AA v5.1、Gemini Helium 与 GPT-6.3 Astra：**Gemini Helium XHigh／High／Medium／Low（55／50／40／25）加入 11 条车道作备援，每台主机都需要先有传输证明。GPT-6.3 Astra 评分为 61／59／58／54／39（`max`／`xhigh`／`high`／`medium`／`low`）。与 `v0.65.0` 相比有 5 条车道更换首选：`hardest-coding` 改为 Gemini 4 Carbon（High）、`triage` 改为 GPT-6.1 Terra（low）、`consult` 改为 GPT-6.3 Astra（xhigh）、`long-context` 改为 GPT-6.2 Sol（high）、`fast-agentic` 改为 GPT-6.2 Sol（medium）。
- **按订阅规划路由：**`omnilane subscription detect|show|set|plan` 检测各供应商的订阅方案、记录你声明的档位，并按实际持有的订阅规划本机路由。不加 `--apply` 不写入任何文件。
- **`omnilane workload-suite`：**29 道真实工作题，分 `smoke` 与 `hard` 两层，每题都有确定性检查，用来确认车道选择在实际工作中成立。默认只预演。
- **模型名称检查更清晰：**`--validate` 与 `configure set` 遇到不精确的模型名称会失败并提示完整写法，评分表未列出的模型只给警告。`omnilane list --defaults` 可用，并标出来自 `routing.local.yaml` 的车道。
- 升级：`npm i -g omnilane@0.66.0`。

## v0.65.0 新功能

- **派发时自动重钉：**供应商 CLI 在已批准的签名者与安装来源下更新后，`omnilane route`／`omnilane dispatch` 会先就地重钉覆盖文件再决定是否拒绝：不发送任何模型请求、保留 `.before-carry-*` 备份、在 `stderr` 打印一行，然后继续派发。任一闸门（锁、证据完整性、签名者／来源、`--version` 检查）未通过就照常拒绝，覆盖文件不变。只读命令（`--dry-run`、`--json`、`--explain`、`--list`、`--validate`、`doctor`、`resign --check`）不会重钉。可用 `--no-auto-repin` 或 `OMNILANE_AUTO_REPIN=0` 关闭。
- **首次设置更易懂：**没有覆盖文件时，拒绝信息直接指向 `omnilane resign --init`；`resign --init` 先打印预计的总请求数，预算行改为中英双语；`omnilane help` 与 `install.sh` 会显示首次步骤；首次信任某家 CLI 时改为两步说明，并打印要信任的签名者；每次重签成功后多一行“可派发／待处理”的总结。
- **README 精简：**`v0.63.4` 及更早的版本说明与升级指南移至 [`docs/UPGRADING.md`](docs/UPGRADING.md)。
- 升级：`npm i -g omnilane@0.65.0`。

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

## 更早版本与升级记录

`v0.63.4` 至 `v0.5.1` 的历史版本升级记录已移至 [`docs/UPGRADING.md`](docs/UPGRADING.md)。完整按时间排序的变更记录请见 [`CHANGELOG.md`](CHANGELOG.md)。

## 参考资料

## 覆盖文件验证与重试细节

仅更新评分表快照时，调用参数和可执行文件身份未变的行会自动沿用探测证据；分数或日期变化立即使用新上限，无需运行 `omnilane resign`、图形登录或联网，也不改写覆盖文件。只有新增或参数合约、可执行文件身份变化的行需要 `omnilane resign --vendor VENDOR`；拒绝消息指出行及是否需要图形终端。软件包包含可信来源快照时，旧格式 1 可直接使用；未知的更早来源先用 `omnilane resign --check` 检查。首次配置使用 `omnilane resign --init`，签名者审批规则不变。每日任务使用 `omnilane resign --daily`（或 `bash scripts/resign-daily.sh`）：失败保留非零退出码，本机私有记录由 `omnilane doctor` 显示，不依赖 Telegram，也不会自动安装定时任务。

环境原因（API 错误、超时、登录、配额或连接问题）造成的失败，可用 `omnilane resign --vendor VENDOR` 重试。此前已验证的行若因此失败，通过的行仍会更新可执行文件的钉住版本与快照；失败的行逐一保留在 `unproven[].pending_recheck`，旧映射只供审计，派发时会以各行自己的失败原因拒绝。待重验的行前两次可直接重试，从连续第三次起，非交互运行（含 `--daily`）才等待 20 小时。其他环境失败的行，非交互运行一律等待 20 小时。供应商若提供重置时间，非交互运行会等到那时。交互运行可立即重试；`omnilane resign --retry-failed --vendor VENDOR` 也能略过一般失败行的等待，但待重验的行仍受上述限制。重试标志不会批准签名者变更。失败证据及时间戳是否存在都受完整性保护；记录被修改或删除时会报告问题，不会重试。

供应商既有已验证的行、也有待重验的行时，`resign` 返回 **60**；全部重签完成或本来就是最新时返回 **0**；没有任何行能重签，或需要操作者处理时返回 **20**。需要操作者处理的项目，以及每日运行仍未探测的缺口，优先于部分成功。`resign --check` 对“钉住版本为最新但只验证一部分”返回 **60**，对其他变动返回 **10**，并列出待重验的行；`doctor` 与 `resign --daily` 报告相同的数量与名称。交互重试也会更新已有的每日状态记录，已恢复或确定失败的行不会留下过时的配额或登录状态。已验证的行若发现模型或合约不符，或证据等级下降，该供应商仍保持旧的钉住版本。待重验的行若确定失败，就改列为一般未验证并停止自动重试，其他已恢复的行照常安装。完整扫描的第一行若未登录，会立即停止、保留该供应商并提示如何登录；该次运行有一行登录成功后，才逐行处理登录问题。`--allow-shrink` 会舍弃失败行保留的映射，但不会批准较低等级的证据、来源变更或未签名的可执行文件。冒烟派发只从已验证的映射中选择。

过期证据通过同一套缺失行补测流程刷新，不会重新探测正常的行。模型或强度不符属于已确认的问题，即使加上 `--retry-failed` 也不会自动重试。请运行 `omnilane doctor`，检查记录的请求以及 CLI 和供应商路由，修正原因后再安排新的验证。下方版本说明描述各次发布时的行为；当前安装以本节为准。

## 🤖 让你的 AI 助手来驾驶 omnilane

助手（Claude Code、Codex、Grok Build 或 Antigravity）会读取一份技能文件，里面教它怎么选通道、怎么派工。每台机器做一次，共四步。

### 第 1 步：把技能交给助手

在 git 克隆的文件夹中，`./install.sh` 找到 Claude Code 和 Codex 时会为它们建好链接；Grok 和 Antigravity 则打印插件命令，由你自己执行。npm 包不含 `install.sh`，请改用[安装](#-安装)部分的两行链接命令。手动做法：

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
    T -->|hardest-coding| C1["Claude — Opus 5.6 (high)"]
    T -->|bulk-mechanical| C2["Codex — GPT-6.2 Sol (high)"]
    T -->|taste-final| C3["Claude — Sonnet 5.5 (xhigh)"]
    T -->|long-context| C4["Codex — GPT-6.2 Sol (high)"]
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

AA 快照 `aa-v5.1-2026-12-22-v1` 已于 2026-12-22 批准（`approved`）。Claude Opus 5.6 与 Sonnet 5.6 各有五档评分（max、xhigh、high、medium、low）。两款模型和 Neon 都需要各主机的传输证明。Hydrogen XHigh 与 Neon XHigh 仅供比较、不可派工；历史分数保留。菜单中可以选择 `gemini-pro-orchestrator-neon`，但它没有可供模型调度使用的 AA 分数。 [Claude 5.6 评分](docs/reports/aa-rebaseline-2026-12-22.md) · [Mythos 5.2](docs/reports/claude-mythos-5-2-scores.md) Helium XHigh / High / Medium / Low (host proof required). [AA v5.1](docs/reports/aa-rebaseline-2026-12-19.md).
下表使用 AA v5.1 随包提供的 [routing.yaml](routing.yaml) 候选顺序，不是上面的历史快照。

| 通道 | 首选模型 | 备选模型 | 用途 |
|---|---|---|---|
| 🔥 hardest-coding | Claude Opus 5.6 (high) | Claude Opus 5.6 (medium) → Gemini 4 Carbon (High) → GPT-6.3 Astra (medium) → Gemini 4 Carbon (Medium) → Gemini 4 Carbon (Low) → Gemini 4 Hydrogen (High) → Claude Sonnet 5.5 (xhigh) → Claude Opus 5.5 (medium) → GPT-6.3 Astra (low) → Claude Opus 5.5 (high) → GPT-6.1 Terra (xhigh) → Claude Sonnet 5.5 (high) → Claude Fable 5.2 (xhigh) → GPT-6.3 Astra (xhigh) → GPT-6.3 Astra (high) → GPT-6.2 Sol (high) → GPT-6.2 Sol (xhigh) → GPT-6.2 Sol (medium) → Claude Opus 5.5 (xhigh) → GPT-6.1 Terra (high) → GPT-6.1 Terra (medium) → GPT-6.2 Sol (low) → Claude Opus 5.5 (low) → Claude Sonnet 5.5 (medium) → Claude Haiku 5.5 (high) → Claude Sonnet 5.5 (low) → GPT-6.1 Terra (low) → Claude Haiku 5.5 (medium) → Claude Haiku 5.5 (low) → GPT-6 Luna (xhigh) → GPT-6 Luna (high) → GPT-6 Luna (medium) → GPT-6 Luna (low) → Gemini Helium (High) → Gemini 4 Neon (High) → Grok 4.7 (high) → Grok 4.7 (low) | 最难的实现、深度调试、正确性关键的修改 |
| 🏗️ bulk-mechanical | GPT-6.2 Sol (high) | GPT-6.2 Sol (medium) → GPT-6.3 Astra (low) → GPT-6.1 Terra (high) → GPT-6.2 Sol (low) → GPT-6.1 Terra (xhigh) → GPT-6.1 Terra (medium) → GPT-6.2 Sol (xhigh) → Claude Opus 5.5 (medium) → Claude Sonnet 5.5 (high) → Claude Sonnet 5.5 (medium) → Claude Haiku 5.5 (low) → GPT-6.1 Terra (low) → GPT-6 Luna (low) → Gemini Helium (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → Grok 4.7 (low) | 重构、迁移、测试、大范围扫描——机械耐力活 |
| 🧹 triage | GPT-6.1 Terra (low) | GPT-6 Luna (high) → GPT-6 Luna (medium) → Claude Haiku 5.5 (low) → Claude Haiku 5.5 (medium) → Gemini Helium (Low) → Gemini 4 Hydrogen (Low) → Gemini 4 Neon (Low) | 大量扫描、第一轮筛选 |
| ⚖️ hard-judgment | Claude Opus 5.6 (xhigh) | Claude Fable 5.2 (xhigh) → Claude Fable 5.2 (high) → Gemini 4 Neon (High) → Gemini 4 Carbon (Medium) → Claude Fable 5.2 (medium) → GPT-6.2 Sol (xhigh) → Gemini 4 Neon (Medium) → Gemini 4 Carbon (Low) → Claude Opus 5.5 (high) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (Low) → Claude Fable 5.2 (low) → Claude Opus 5.5 (medium) → Claude Opus 5.5 (low) → Gemini Helium (High) → GPT-6.3 Astra (xhigh) → GPT-6.3 Astra (high) → GPT-6.3 Astra (medium) → GPT-6.2 Sol (high) → GPT-6.2 Sol (medium) → GPT-6.3 Astra (low) → GPT-6.2 Sol (low) → Claude Sonnet 5.5 (medium) → Claude Haiku 5.5 (high) → Claude Sonnet 5.5 (low) → GPT-6 Luna (high) → GPT-6 Luna (medium) → GPT-6 Luna (low) → Claude Haiku 5.5 (medium) → Claude Haiku 5.5 (low) → Grok 4.7 (high) → Grok 4.7 (low) | 架构裁决、深度推理、第二意见 |
| ✒️ taste-final | Claude Sonnet 5.5 (xhigh) | Claude Sonnet 5.5 (high) → Grok 4.7 (high) → GPT-6.3 Astra (xhigh) → GPT-6.2 Sol (xhigh) → GPT-6.3 Astra (high) → GPT-6.2 Sol (high) → GPT-6.2 Sol (medium) → GPT-6.3 Astra (medium) → GPT-6.1 Terra (xhigh) → GPT-6.3 Astra (low) → GPT-6.2 Sol (low) → Claude Haiku 5.5 (xhigh) → Grok 4.7 (low) → Claude Haiku 5.5 (high) → Claude Haiku 5.5 (medium) → GPT-6 Luna (xhigh) → GPT-6 Luna (high) → GPT-6 Luna (medium) → GPT-6 Luna (low) → Claude Haiku 5.5 (low) → Gemini Helium (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) | 对外文字、提示词／文档润色、风格裁决 |
| 💬 consult | Claude Opus 5.6 (xhigh) | GPT-6.3 Astra (xhigh) → GPT-6.3 Astra (high) → GPT-6.2 Sol (xhigh) → Claude Fable 5.2 (xhigh) → Claude Opus 5.5 (xhigh) → Grok 4.7 (high) → Gemini 4 Neon (High) → Gemini 4 Carbon (High) → Gemini Helium (Xhigh) → Gemini Helium (High) → Gemini 4 Hydrogen (High) | 直接指定模型咨询；保留 `--vendor` 避免降级 |
| 🎨 ui-draft | Gemini 4 Carbon (Medium) | Claude Opus 5.5 (medium) → GPT-6.3 Astra (low) → Claude Opus 5.5 (high) → GPT-6.1 Terra (high) → Claude Opus 5.5 (low) → GPT-6.3 Astra (xhigh) → GPT-6.3 Astra (high) → GPT-6.3 Astra (medium) → GPT-6.1 Terra (medium) → Gemini Helium (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → GPT-6.1 Terra (low) → GPT-6 Luna (xhigh) → GPT-6 Luna (low) → Grok 4.7 (low) | 仅在提供设计系统／参考图时生成 UI 草稿 |
| 📚 long-context | GPT-6.2 Sol (high) | GPT-6.2 Sol (low) → GPT-6 Luna (xhigh) → GPT-6 Luna (high) → GPT-6 Luna (low) → GPT-6.3 Astra (xhigh) → GPT-6.3 Astra (high) → GPT-6.2 Sol (xhigh) → GPT-6.3 Astra (medium) → GPT-6.2 Sol (medium) → GPT-6.3 Astra (low) → Claude Opus 5.5 (xhigh) → Claude Opus 5.5 (medium) → Claude Sonnet 5.5 (low) → Claude Haiku 5.5 (medium) → Claude Haiku 5.5 (low) → Gemini Helium (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → Grok 4.7 (low) | 长文档提取与综合，按 AA-LCR、成本和吞吐排序 |
| ⚡ fast-agentic | Claude Opus 5.6 (low) | Claude Sonnet 5.6 (low) → Gemini Helium (Medium) → Gemini Helium (Low) → GPT-6.2 Sol (medium) → GPT-6.3 Astra (low) → GPT-6.2 Sol (low) → GPT-6.1 Terra (low) → Gemini 4 Hydrogen (Medium) → GPT-6.1 Terra (medium) → GPT-6.3 Astra (medium) → Gemini Helium (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → Claude Sonnet 5.5 (medium) → Claude Opus 5.5 (low) | 高速多步骤工具循环、多模态检查 |
| 📡 live-search | Grok 4.7 (high) | Gemini 4 Neon (High) → Gemini 4 Carbon (High) → Gemini Helium (Xhigh) → Gemini Helium (High) → Gemini 4 Hydrogen (High) → Claude Opus 5.5 (low) → off | 实时 X／网页搜索与社交上下文 |
| 🚰 coding-overflow | Grok 4.7 (high) | Gemini 4 Carbon (High) → Gemini 4 Neon (High) → Gemini Helium (High) → Gemini 4 Hydrogen (High) → off | Codex 配额耗尽时的中量级编码安全阀 |
| 🗳️ arbitrate | off (opt-in vote panel) | — | 重大决定的内置意见评审团；默认禁用，在 `routing.local.yaml` 启用，每位评审每轮调用一次 |

此表为当前版本的内容。`omnilane list` 会显示你安装的版本实际采用什么。

[2026-12-22 排序](docs/reports/aa-rebaseline-2026-12-22.md)：Opus 5.6 xhigh 在 HLE Diamond 上比 Fable 5.2 xhigh 低一个百分点，但成本更低，因此排在 `hard-judgment` 首位。AA 尚未公布两款 5.6 模型在 max 以下各档的 MMMU-Pro 和 mlcrOverall 数据，因此 `ui-draft` 和 `long-context` 保持原顺序。Gemini 需要本机传输验证。`consult --vendor gemini` 不跨供应商，但可能跳过未验证或超出上限的候选。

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

候选顺序见上方通道表，用 `omnilane list` 查看本机各通道当前可用的选择，调用方分数上限见[技能](skills/omnilane/SKILL.md#notes-for-your-main-model)。Fable 5.2 需要 Claude Code 2.1.321 或更高版本；Hydrogen XHigh 和 Neon XHigh 仅供比较，不能派发任务。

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
claude plugin marketplace add <本项目文件夹路径>
claude plugin install omnilane@omnilane
```

npm 包不含 `install.sh`。用 npm 安装后，若要让 Claude Code 读到技能，请自行创建链接（Codex 请改用 `~/.codex/skills`）：

```bash
mkdir -p ~/.claude/skills
ln -s "$(npm root -g)/omnilane/skills/omnilane" ~/.claude/skills/omnilane
```

重新安装会原位替换已有标记区块，保留前后字节；没有区块时才追加到文件末尾。
简短提示仅在需要委派时指引读取 `SKILL.md`，生效路由通过 `omnilane list` 查询。

`./install.sh --check` 可只读检查漂移；安装或 `--uninstall` 加上
`--dry-run`，可先预览每个由这份 checkout 拥有的文件动作。
要回滚安装器拥有的链接与标记提示，执行 `./install.sh --uninstall`。

若用 npm 安装，`npm uninstall -g omnilane` 会移除程序。设置与任务记录仍留在 `~/.omnilane`（或 `$OMNILANE_HOME`）；不再需要时，把该文件夹移到废纸篓即可。若曾添加技能链接、助手插件或 LaunchAgent，也请一并移除。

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

MCP 服务器本身只需要 Node.js(不装任何 npm 包);设置与派发还需要 Python 3.9+ 和 Bash。也可以直接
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

`configure set`、交互菜单与 `dispatch.sh --validate` 都会用 AA 登记表检查模型名称。登记表认得的完整名称（`claude-sonnet-5-5`、`gemini-4-neon-high`）会接受。目录别名（`sonnet`、`opus`、`grok-4.3-official`），或强度写在名称里却只给主名（`gemini-4-neon`）时，会以 `FAIL <lane> candidate=<n> inexact-model=<vendor>/<model>` 拒绝，并提示完整名称。登记表完全没有的名称（例如快照之后才推出的模型）会接受，并显示 `WARN <lane> candidate=<n> unregistered-model=<vendor>/<model>`：登记表更新前，模型调用方派发会被拒绝（`unknown-model-name`），真人操作者仍可用 `--operator-asserted-human` 派发。`configure set` 会写入并在 stderr 重复警告；菜单会确认一次（默认为否）。名称与已登记者相近时，提示会列出最接近的选项。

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
scripts/dispatch.sh --background --vendor claude hard-judgment "检查超时失败的原因"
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
omnilane goal note "$GOAL_ID" "已用结账集成测试验证修复"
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

`jobs close` 和 `jobs cancel` 必须先确认进程启动时间符合 `pid.start` 或 `inbox.holder.pid.start`，才会发送信号。Linux 的记录还包含启动标识（boot ID）与 `/proc` 的启动刻度，并以这两项为准，因为系统时钟校正后 `ps` 显示的秒数可能不同。旧版本任务没有这些文件：PID 仍在使用时，两个命令不发送信号并返回 1。用 `ps -o lstart=,command= -p PID` 核对；确认确实是该任务进程后，才由你手动用 `kill -USR1 PID` 关闭，或用 `kill -TERM PID` 取消。如果是其他进程，保留它；原任务已消失时，可手动把任务目录移到回收站。PID 已不存在时沿用原行为；旧任务的 `status`、`wait`、`rm` 仍按 `kill -0` 判断。升级后新启动的任务不受影响。

上述操作与 `jobs wait`、`jobs rm`、`dispatch` 需要可用的 `ps`。macOS 沙箱可能禁止 `/bin/ps`，因此会拒绝运行，派发任务即使有 `--caller-context` 也不会启动；已有退出码或已记录 PID 经 `kill -0` 确认不存在时，仍可回答。请在普通终端运行，或按你的权限机制批准沙箱外运行；无法读取 PID 不代表进程已死。

如果启动时间文件无效且 PID 存在，`status` 显示 `unknown (invalid start time file)`，`wait`、`cancel`、`close`、`rm` 都拒绝操作；先用上述 `ps` 命令核对。如果存活 PID 的启动时间与记录不同，则视为其他进程：`status` 显示 `dead (worker gone, no exit recorded)`，`cancel` 显示 `not running`，不干扰该进程，并在标准错误中提供比对命令。在 Linux 上，没有启动刻度的记录若差一秒，无法确定是不是同一个进程：`status` 显示 `unknown (start time one second off)`，`wait`、`cancel`、`close`、`rm` 都拒绝操作。

## 🌱 状态

omnilane 现有 13 个派工 vendor——4 个框架原生(codex、claude、grok、gemini)、3 个聚合/溢流 CLI(kimi、qwen、opencode),加上 6 个免 CLI 的 OpenAI-compatible direct-API vendor(openrouter、deepseek、zai、mistral、groq、cerebras)——全部走统一 runner 契约并附 contract 测试,另有 Claude Code `SessionStart` 自动提醒与 MCP stdio server 介面(`omnilane mcp`)。direct-API 与聚合 runner 皆以假可执行档做过契约测试;欢迎反馈真实模型使用经验。Grok/Antigravity 命令壳行为仍可能随 CLI 版本变动。欢迎提交 issue 与 PR。

项目文档：[贡献指南](CONTRIBUTING.md) · [安全政策](SECURITY.md) ·
[变更记录](CHANGELOG.md)

macOS 从 SSH 重签时，会先试探一个可用选项，再判定会话是否无法探测。详见[非 Aqua 会话与环境变量覆盖](docs/transport-overlay.md#non-aqua-probe-sessions)。
