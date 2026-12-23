<div align="center">

# omnilane

<img src="docs/hero.zh-TW.png" alt="omnilane 把每個子任務派給 Claude Code、Codex、Grok、Antigravity 中最擅長的模型" width="820"/>

[![ci](https://github.com/Seraphim0916/omnilane/actions/workflows/ci.yml/badge.svg)](https://github.com/Seraphim0916/omnilane/actions/workflows/ci.yml)
[![license](https://img.shields.io/github/license/Seraphim0916/omnilane)](LICENSE)
[![version](https://img.shields.io/github/v/tag/Seraphim0916/omnilane?label=version)](https://github.com/Seraphim0916/omnilane/tags)

[English](README.md) · **繁體中文** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

</div>

## omnilane 是什麼？

omnilane 讓 Claude Code、Codex、Grok Build 或 Antigravity 依工作類型，把每個子任務派給最合適的模型——透過單一本機指令整合你既有的模型訂閱或支援的 API，權限清楚、結果可檢查，不需要額外代管服務。

## 三步驟快速上手

需要準備：

- 至少一個已安裝並登入的 CLI：`claude`、`codex`、`grok`、`agy`。`agy` 在這裡的供應商名稱是 `gemini`；Google 的 `gemini` 程式用不到。
- Python 3.9+，以及附 npm 的 Node.js。Mac 上的 Python 若無法使用，請執行 `xcode-select --install`。Linux 還需要 `ps` 與完整的 Perl；精簡版 Debian、Ubuntu 可用 `apt-get install python3 procps perl` 補齊。

請在該 CLI 已登入的終端機執行：

```bash
# 1. 安裝並檢查。doctor 顯示「0 failed」就能繼續，警告暫時不用處理
npm i -g omnilane
omnilane doctor

# 2. 只需設定一次。裝了幾家就在同一行列幾家，例如 --vendor claude --vendor codex
omnilane resign --init --vendor claude

# 3. 先進入一個專案資料夾，再執行第一次唯讀派工
cd path/to/your-project
env OMNILANE_AA_OPERATOR_ASSERTED_HUMAN=1 \
  omnilane route --mode advise --workdir "$PWD" triage "摘要說明這個專案，不要修改檔案"
```

- **應該看到什麼：**第 2 步最後會顯示類似 `omnilane: ready to dispatch: claude (35 rows)` 的一行，數字是通過的模型設定數。第 3 步直接印出答案。若被拒絕，訊息以 `omnilane: refused` 開頭並說明原因；有下一個指令時也會寫出來。若顯示 `no eligible available target`，請查看 `omnilane list`。
- **名詞說明：**「車道」是一類工作，例如 `triage`；`advise` 是唯讀；「傳輸覆蓋檔」是第 2 步在本機產生的證明檔，證明每個 CLI 真的使用指定的模型。
- **費用：**omnilane 免費（MIT 授權），沒有自己的伺服器。每次派工都使用你自己的訂閱或 API 金鑰。
- **第 2 步會用你的訂閱送出真實請求**，並先印出總數：Claude 約 36 個、Codex 22 個、`agy` 21 個、Grok 4 個。加上重試，Claude 最多約三倍，其他家約兩倍；同一行會顯示上限。它逐一確認每種模型設定真的能用，AI 助理之後才能派工。想先試用可以跳過；只要有 `claude` 或 `codex`，第 3 步就能執行。
- **為什麼要寫 `--vendor`？**`omnilane doctor` 印出的 `omnilane resign --init` 沒有帶它。那樣也能用，但會嘗試全部四家。你沒裝的 CLI 會回報 `cli-not-installed`，並讓指令以結束碼 20 結束；其他家仍會設定好，並顯示在最後一行。
- **只裝了 Grok？** `triage` 沒有 Grok 模型，第 3 步請改用 `bulk-mechanical`。`omnilane list` 會列出每條車道在這台電腦上會用什麼。
- **之後再加裝 CLI：**執行 `omnilane resign --vendor codex`，不要再用 `--init`。它會顯示新 CLI 的來源和下一步。同意就照做，再跑一次第一個指令。
- 日常由 AI 助理以自己的呼叫端身分（`omnilane whoami`）呼叫 `omnilane route`；只有**你本人在終端機輸入指令**時，才需加上 `--operator-asserted-human`（或 `OMNILANE_AA_OPERATOR_ASSERTED_HUMAN=1`）。
- 若 `--init` 回傳結束碼 20，請看含有 `Next:` 的各行：每行寫出是哪一家、原因，以及該執行什麼。列在 `ready to dispatch:` 後面的 CLI 已經可用。不能用的候選會自動略過，實際落點依呼叫端分數上限與本機驗證結果決定。

若要從原始碼安裝，用下面兩行取代第 1 步（需要 `git`）：

```bash
git clone https://github.com/Seraphim0916/omnilane.git
cd omnilane && ./install.sh
```

若 `~/.local/bin` 不在 PATH，`install.sh` 會印出一行 `export PATH=…`；請先把它加進殼層設定檔，例如 `~/.zshrc`。接著開新的終端機，執行 `omnilane doctor`，再從第 2 步繼續。

## 平時命令列升級怎麼運作

- **同簽章者與安裝來源（自動更新執行檔紀錄，不花模型額度）：**當供應商 CLI 更新，或 omnilane 的執行器／探測引擎改版時，`omnilane resign`（或 `omnilane resign --daily`）會在既核准的來源下自動重釘新版工具，**不送出任何模型請求**。已驗證條目會繼續派工，並由實際派工回報的模型結果完成確認；只有從未探測、已過期或已變更的條目才花費探測（若要整家重驗可跑 `omnilane resign --vendor VENDOR --full`）。
- **派工時自動重釘（`0.65.0+`）：**`omnilane route`／`omnilane dispatch` 遇到過期的供應商（`cli-changed`／`runner-changed`），只要簽章者與安裝來源仍在已核准範圍，會自己做同樣的就地重釘，**不送任何模型請求**，在 `stderr` 印一行後繼續派工；任一閘門不過仍照樣拒絕，覆蓋檔不動。可用 `--no-auto-repin` 或 `OMNILANE_AUTO_REPIN=0` 關閉。
- **簽章者或安裝來源變更（須人工核准）：**omnilane 會暫停並要求真人在互動式終端機透過 `omnilane doctor` 檢查與核准。完整說明見 [`docs/UPGRADING.md`](docs/UPGRADING.md) 與 [`docs/transport-overlay.md`](docs/transport-overlay.md)。

## 日常使用與車道速查

先執行 `omnilane list` 查看目前生效的車道。車道是本機已驗證候選的優先順序清單，不保證每個模型皆已安裝，也不代表供應商呼叫失敗後會自動換家重試。

| 車道 | 適用情境 | 常用模式 |
|---|---|---|
| `triage` | 初步盤點、風險掃描、快速了解專案 | `--mode advise` |
| `bulk-mechanical` | 重複性實作、例行修改、補修測試 | `--mode work` |
| `hardest-coding` | 高難度程式實作、深度除錯 | `--mode work` |
| `hard-judgment` | 架構審查、第二意見 | `--mode advise` |

完整車道清單見下方參考資料的車道一覽。在終端機直接複製貼上手動執行以下指令時，請加上 `--operator-asserted-human`（由 AI 助理呼叫時免加）：

```bash
omnilane list
omnilane route --mode advise --workdir "$PWD" triage "檢查專案並列出主要風險"
omnilane route --mode work --workdir "$PWD" bulk-mechanical "修正 README.md 中已指出的錯字"
omnilane route --background --single-shot --mode work --workdir "$PWD" bulk-mechanical "執行測試並修正失敗項目"
omnilane jobs list && omnilane jobs wait JOB_ID --timeout 60 && omnilane jobs result JOB_ID
```

`advise` 為唯讀；`work` 允許修改 `--workdir` 內的檔案，並限制代理工具的網路存取（模型連線維持可用）。接受完成結果前，請先檢查輸出、檔案變更與相關測試。

## 遭到拒絕或重簽停止時

拒絕訊息現在先顯示 `omnilane: refused (...)`、白話原因與 `Next:`，接著保留原有 JSON。需要舊輸出格式的程式可設定 `OMNILANE_REFUSAL_JSON_ONLY=1`。先讀 `failed_gate`、`reason`、`next_command` 與 `eligible_lanes`；重簽摘要另有 `attention` 清單，逐一列出需要處理的供應商、原因及下一個指令。`installed: true` 表示已安裝通過驗證的變更，不代表每個項目都已可用。

下表的 `VENDOR`、`MODEL` 請換成診斷訊息中的名稱。`whoami` 必須單獨佔一個工具呼叫，不加管線、`&&` 或其他指令。

| 看到什麼 | 代表什麼 | 下一個指令 |
|---|---|---|
| `missing-caller-context` / `caller-identity` | 無法讀取啟動助理時指定的模型或推理強度。 | `omnilane whoami` |
| 呼叫端模型／強度沒有評分項目 | 一般車道路由需要完全相符的評分組合。支援的原生子代理可繼承呼叫端實際執行環境，但不算達成車道指定的模型目標。 | `omnilane native-context --vendor VENDOR --model MODEL --inherits-caller-runtime --workdir "$PWD"`，再依參考資料使用 `--inherit` 交接 |
| `target-above-effective-ceiling` | 目標超過呼叫端允許的分數；查看拒絕訊息列出的可用車道。 | `omnilane route --explain hardest-coding` |
| `runtime-mapping-unverified` 或 CLI 證據已變更 | 這台主機尚未驗證該選擇參數，或執行檔已更新。 | `omnilane resign --vendor VENDOR` |
| 結束碼 2：未設定覆蓋檔 | 首次設定尚未完成。 | `omnilane resign --init` — 由真人在互動式桌面終端機執行 |
| 結束碼 20：`needs-login-session` | CLI 尚未登入，或目前程序無法讀取桌面登入狀態；先在桌面終端機登入。 | `omnilane resign --vendor VENDOR` — 在該已登入的終端機執行 |
| 結束碼 20：`cli-not-installed` 或 `review-executable-source` | 缺少 CLI，或執行檔來源／簽章需要檢查；核准不能修復無效簽章。 | `omnilane doctor`，再依供應商專屬指引處理 |
| 結束碼 20：`provider-verification-incomplete` 或 `verification-needed` | 驗證未完成；先處理列出的 API、額度、網路或尚未探測項目。 | `omnilane resign --vendor VENDOR` |
| 環境失敗因冷卻期／重設時間暫緩 | 一般失敗項目可明確要求重試；無人值守的待重查項目仍受重試上限與重設時間約束。 | `omnilane resign --retry-failed --vendor VENDOR` — 先排除原因 |
| `deterministic-probe-failure`／模型或強度錯誤 | 請求與觀察結果不符；即使加上 `--retry-failed` 也不會自動重試。 | `omnilane doctor`，修正 CLI／供應商對應後再安排新驗證 |
| 結束碼 60：`partially-re-signed` | 通過的選擇參數已安裝；保留項目待重查，不能派工。需要處理的結束碼 20 優先。 | `omnilane resign --vendor VENDOR` — 待原因解除後執行 |
| 結束碼 20：`operator-or-login-needed`，或下一步包含 `--approve`、`--allow-shrink`、`--record-signers` 或信任／撤銷旗標 | 這是操作者決策，不是助理可自行核准的權限。 | `omnilane doctor` — 由真人檢查證據，再於終端機執行指定動作 |

## v0.67.0 新功能

- **有用 Claude Code 的主機，升級後請執行 `omnilane resign --vendor claude`。**評分快照換成 `aa-v5.1-2026-12-22-v1`。執行前，車道會跳過 Claude Opus 5.6 與 Sonnet 5.6，其他模型照常派工；其他 CLI 不必為這次升級重新探測。先用 `omnilane resign --check --vendor claude` 看會送出幾個請求，這個指令本身不送請求。Claude Code 裝在 `~/.local/share/claude/versions` 時約 11 個（含重試最多 31 個）；用 npm 或 Homebrew 安裝、首次設定後沒更新過時，35 列會全部重測，約 36 個（最多 106 個）。
- **Claude Opus 5.6 與 Sonnet 5.6：**兩款各有五檔評分（`max`／`xhigh`／`high`／`medium`／`low`：Opus 65／62／61／59／59，Sonnet 59／57／54／49／46）。五條車道換首選：`hardest-coding` 改為 Opus 5.6（high）、`hard-judgment` 與 `consult` 改為 Opus 5.6（xhigh）、`fast-agentic` 改為 Opus 5.6（low）、`bulk-mechanical` 改為 GPT-6.2 Sol（high）。`omnilane workload-suite` 新增 16 題 `capability`，另有一份 23 題的較難題庫；以 npm 安裝時執行 `omnilane workload-suite --suite "$(npm root -g)/omnilane/benchmarks/hard-workloads.tsv"`。
- **第一次使用更容易：**快速上手重寫，完成首次設定後也能再加裝第二家 CLI。`resign --init` 送出請求前先檢查工具，Python 不能用時只印一行說明，安裝器會印出 PATH 那行與缺少的工具。npm 套件補上 `subscription detect` 與 `native-context --install` 需要的檔案。
- **`omnilane doctor` 的行為改變：**沒裝任何供應商 CLI 且沒有可用車道時，或缺少 Python 3.9+、`ps`、完整 Perl 時，現在回傳 1。預期回傳 0 的腳本請調整。從未設定的供應商現在合併成一筆，`--json` 也是。
- **CLI 更新與探測：**Claude Code 在 macOS 套件目錄內更新後，不再每一版都要重新核准；先前核准的是舊位置時，請在終端機執行一次 `omnilane resign --trust-origin claude`。Grok 提示掛鉤未載入時，`resign` 不再判為失敗。未設定 `LANG` 與 `LC_ALL` 時，Homebrew Bash 5.3 不再當掉。在 Linux 上，系統時鐘校正後，`jobs cancel`、`close`、`status` 仍認得執行中的工作。
- **退回 0.66.0：**若在 0.67.0 執行過 `omnilane resign`，請把升級後第一次執行留下的備份 `~/.omnilane/transport-contracts.local.json.before-resign-<日期>-<時間>` 複製回 `~/.omnilane/transport-contracts.local.json`；否則 0.66.0 讀不懂新檔，會拒絕所有派工。在 Linux 上，請先讓執行中的工作跑完或取消；舊版讀不懂新的工作紀錄。
- 請在沒有工作執行時升級：`npm i -g omnilane@0.67.0`。自己存的 `--caller-context` 檔案要重新產生，舊檔會被拒絕。

## v0.66.0 新功能

- **升級後請在每台主機執行 `omnilane resign`：**已核准的評分快照換成 `aa-v5.1-2026-12-19-v1`（AA Intelligence Index v5.1），傳輸證明要更新。執行檔沒變的列沿用舊證據，只探測沒有證據的新列。
- **AA v5.1、Gemini Helium 與 GPT-6.3 Astra：**Gemini Helium XHigh／High／Medium／Low（55／50／40／25）加入十一條車道作備援，每台主機都要先有傳輸證明。GPT-6.3 Astra 評分為 61／59／58／54／39（`max`／`xhigh`／`high`／`medium`／`low`）。和 `v0.65.0` 相比有五條車道換首選：`hardest-coding` 改為 Gemini 4 Carbon（High）、`triage` 改為 GPT-6.1 Terra（low）、`consult` 改為 GPT-6.3 Astra（xhigh）、`long-context` 改為 GPT-6.2 Sol（high）、`fast-agentic` 改為 GPT-6.2 Sol（medium）。
- **依訂閱規劃路由：**`omnilane subscription detect|show|set|plan` 偵測各供應商的訂閱方案、記錄你宣告的檔位，並依實際持有的訂閱規劃本機路由。不加 `--apply` 不寫任何檔案。
- **`omnilane workload-suite`：**二十九題真實工作題，分 `smoke` 與 `hard` 兩層，每題有確定性檢查，用來確認車道選擇在實際工作上成立。預設只預演。
- **模型名稱檢查更清楚：**`--validate` 與 `configure set` 遇到不精確的模型名稱會失敗並提示完整寫法，評分表沒有列的模型只給警告。`omnilane list --defaults` 可用，並標出來自 `routing.local.yaml` 的車道。
- 升級：`npm i -g omnilane@0.66.0`。

## v0.65.0 新功能

- **派工時自動重釘：**供應商 CLI 在已核准的簽章者與安裝來源下更新後，`omnilane route`／`omnilane dispatch` 會先就地重釘覆蓋檔再決定是否拒絕：不送任何模型請求、留 `.before-carry-*` 備份、在 `stderr` 印一行，然後繼續派工。任一閘門（鎖、證據完整性、簽章者／來源、`--version` 檢查）不過就照樣拒絕，覆蓋檔不動。唯讀指令（`--dry-run`、`--json`、`--explain`、`--list`、`--validate`、`doctor`、`resign --check`）不會重釘。可用 `--no-auto-repin` 或 `OMNILANE_AUTO_REPIN=0` 關閉。
- **首次設定更好懂：**沒有覆蓋檔時，拒絕訊息直接指向 `omnilane resign --init`；`resign --init` 先印出預計的總請求數，預算行改為中英雙語；`omnilane help` 與 `install.sh` 會顯示首次步驟；第一次信任某家 CLI 時改成兩步驟說明，並印出要信任的簽署者；每次重簽成功最後多一行「可派工／待處理」的白話總結。
- **README 精簡：**`v0.63.4` 以前的版本說明與升級指南移到 [`docs/UPGRADING.md`](docs/UPGRADING.md)。
- 升級：`npm i -g omnilane@0.65.0`。

## v0.64.0 新功能

- **AA Intelligence Index v5.0.2 與 Claude Mythos 5.2：**將評分表重定基準至 AA v5.0.2（9 列整數分數變動，影響 24 組呼叫者／車道首選）、新增 `claude-mythos-5-2`（比照 Fable 5.2 計分），並加入版本化領域強度中繼資料（`g11` T1）。
- **就地重簽與真實派工確認：**工具或執行器改版後 `omnilane resign` 可就地重釘選並以真實派工確認模型；新增 `--reprobe-selector` 局部重驗、fail-closed 確認帳本，以及 Grok 逾時不重試。
- **封裝與 CI：**新增獨立 Antigravity 外掛打包、五語系 README 同步、取消指令硬連結輸出證據與 macOS 並行 CI 閘門。
- 升級：`npm i -g omnilane@0.64.0`。

## v0.63.5 新功能

- 升級後請在各機執行 `omnilane resign`，更新已核准 v2 快照的傳輸證明。
- v2 快照有 88 列實測、22 列推導分數、68 個別名與 3 列比較資料。Gemini 4 Neon high（60）、medium（55）、low（44）仍參與評分；Neon XHigh（61）與 Hydrogen XHigh（54）因 agy 拒絕選取器而僅作比較。
- Neon high 在十一條啟用車道中接在 Hydrogen high 後作備援；十二條車道的首選都不變。
- 升級：`npm i -g omnilane@0.63.5`。

## 較早版本與升級紀錄

`v0.63.4` 至 `v0.5.1` 的歷史版本升級紀錄已移至 [`docs/UPGRADING.md`](docs/UPGRADING.md)。完整依時間排序的變更紀錄請見 [`CHANGELOG.md`](CHANGELOG.md)。

## 參考資料

## 覆蓋檔驗證與重試細節

只換評分表快照時，呼叫參數與執行檔身分沒變的列會自動沿用既有探測證據；分數或日期更新直接套用新上限，不必執行 `omnilane resign`、登入圖形桌面或連網，也不改寫覆蓋檔。只有新增或參數合約、執行檔身分有變的列需要 `omnilane resign --vendor VENDOR`；拒絕訊息會指出列與是否需要圖形終端機。套件內有可信來源快照的舊格式 1 可直接使用；未知的更舊來源請先用 `omnilane resign --check` 查明。首次設定使用 `omnilane resign --init`，簽署者核准規則不變。每日排程改用 `omnilane resign --daily`（或 `bash scripts/resign-daily.sh`）：失敗保留非零結束碼，並留下私有本機紀錄供 `omnilane doctor` 顯示，不依賴 Telegram；不會自動安裝排程。

上次探測因 API 錯誤、逾時、未登入、額度或連線問題失敗時，可執行 `omnilane resign --vendor VENDOR`。先前已驗證的列若因此失敗，通過的列仍會更新執行檔釘選與快照；失敗的列逐一保留在 `unproven[].pending_recheck`，舊對應只供稽核，派工時會以各列自己的失敗原因拒絕。待重驗的列前兩次可直接重試，從連續第三次起，非互動執行（含 `--daily`）才等待 20 小時。其他環境失敗的列，非互動執行一律等待 20 小時。供應商若有提供重置時間，非互動執行會等到那時。互動執行可立即重試；`omnilane resign --retry-failed --vendor VENDOR` 也能略過一般失敗列的等待，但待重驗的列仍受上述限制。這個旗標不會放寬簽署者檢查。失敗證據與時間欄位是否存在都受摘要保護；被修改或刪除時會回報，不會重試。

供應商有已驗證的列、也有待重驗的列時，`resign` 回傳 **60**；全部重簽完成或原本就是最新時回傳 **0**；沒有任何列能重簽，或需要操作者處理時回傳 **20**。需要操作者處理的項目，以及每日執行仍未探測的缺口，優先於部分成功。`resign --check` 對「釘選為最新但只驗證一部分」回傳 **60**，對其他變動回傳 **10**，並列出待重驗的列；`doctor` 與 `resign --daily` 回報相同的數量與名稱。互動重試也會更新既有的每日狀態紀錄，已恢復或確定失敗的列不會留下過時的額度或登入狀態。已驗證的列若發現模型或合約不符，或證據等級下降，該供應商仍維持舊釘選。待重驗的列若確定失敗，就改列為一般未驗證並停止自動重試，其他已恢復的列照常安裝。完整掃描的第一列若未登入，會立即停止、保留該供應商並提示如何登入；該次執行有一列登入成功後，才逐列處理登入問題。`--allow-shrink` 會捨棄失敗列保留的對應，但不會核准較低等級的證據、來源變更或未簽署的執行檔。冒煙派工只從已驗證的對應中選擇。

過期的證據會走只補缺列的流程，不重測健康列。若實測打到的不是宣稱的模型／強度，便是結論類失敗，不會自動重試，加 `--retry-failed` 也一樣。請執行 `omnilane doctor`，核對原始請求與工具／供應端的模型對應，修正原因後再安排驗證。以下各版本紀錄描述的是當時行為；目前安裝版本請依本節操作。

## 🤖 讓你的 AI 助理來開 omnilane

助理（Claude Code、Codex、Grok Build 或 Antigravity）會讀一份技能檔，裡面教它怎麼選車道、怎麼派工。每台機器做一次，共四步。

### 第 1 步：把技能交給助理

在 git 下載的資料夾中，`./install.sh` 找到 Claude Code 與 Codex 時會替它們建好連結；Grok 與 Antigravity 則印出外掛指令，由你自己執行。npm 套件不含 `install.sh`，請改用[安裝](#-安裝)段落的兩行連結指令。要手動的話：

| 助理 | 做法 |
|---|---|
| Claude Code | `claude plugin marketplace add <本專案路徑>`，再 `claude plugin install omnilane@omnilane`（同時附上 `/route`、`/route-jobs` 與完工收件匣）；或把 `skills/omnilane` 連結進 `~/.claude/skills/` |
| Codex | 把 `skills/omnilane` 連結進 `~/.codex/skills/` |
| Grok Build | `grok plugin install <本專案路徑> --trust` |
| Antigravity | [建置、嚴格驗證並安裝獨立外掛](docs/antigravity-plugin.md) |

### 第 2 步：證明一次「每個 CLI 真的會選到你指定的模型」

模型來派工時，只能派給這台機器**證明過**的目標：例如 `codex -m gpt-6.1-sol` 真的跑的是 Sol。這份證明是一個本機檔案，叫**傳輸覆蓋檔（transport overlay）**。安裝包裡不會附。沒有它，每條車道都會用 `runtime-mapping-unverified` 拒絕模型呼叫者，`omnilane doctor` 也會警告 `no overlay configured`。

請在一般的桌面終端機裡建立。（用 ssh 登入的工作階段讀不到 CLI 登入用的鑰匙圈，會把每一家都報成沒登入。）

```bash
omnilane resign --init
```

首次安裝請在互動式終端機執行；已有覆蓋檔或搭配 `--daily` 時會拒絕。這個指令會完成探測與實際派工驗證、記錄首次信任的簽署者，再備份 `local.sh` 並保留原設定、加入覆蓋檔路徑。簽章不安全或簽署者變更仍會被擋下。[手動備用流程](docs/transport-overlay.md#first-installation)。

沒登入的那一家會被標成 `unprobeable`，就只是維持未驗證，其他家照常可用。

### 第 3 步：讓這份證明自己保持最新，不用你動手

覆蓋檔是用雜湊值釘住每個 CLI 執行檔的，而**這些 CLI 會自己更新**，常常一週一次。更新之後，那一家的車道就會被拒，直到覆蓋檔重簽為止。請先執行 `omnilane resign --check --json`，查看下一次執行預計對每家供應商送出多少次請求。來自已核准來源的執行檔更新會以零模型請求就地重釘，既有項目仍維持「待派工確認」並繼續派工，直到真實派工回報模型完成確認；若簽署者或安裝來源變更仍須操作者介入，必要時可執行 `omnilane resign --vendor VENDOR --full` 對該供應商執行全量重探。已核准的登錄表更新可延續有效證明，包含對修訂後分數說明的本機複核回應。新的請求參數或 effort 須各自獨立探測。`omnilane resign` 在發布暫存覆蓋檔前會先以一筆真實派工驗證。遷移中斷後，符合條件的通過證明可在 20 小時內重複使用。[請求次數與重試規則](docs/transport-overlay.md#request-budget-and-resumption)

`--init` 已自動記錄首次信任的簽署者；只有較舊的覆蓋檔需要由操作者另外執行 `omnilane resign --record-signers`。舊有團隊紀錄會形成原廠通道，目前的檔仍須通過 Apple 憑證鏈、團隊、識別名稱與解析後安裝位置的比對。只有自簽紀錄、沒有操作者信任的舊檔，不會因升級而新增信任。

```bash
omnilane resign --record-signers # 只限較舊覆蓋檔，由操作者執行
```

若你會自行修補並自簽，執行 `omnilane resign --trust-adhoc claude`，信任同位置之後的自簽更新。另在**每台主機各自**安裝有效原廠樣本時，執行 `omnilane resign --trust-origin claude`；目前若是自簽，改用 `omnilane resign --trust-origin claude --team TEAMID`，將 `TEAMID` 換成你獨立查明的十碼團隊代號。此指令限終端機，必須輸入畫面指定的明確確認，沒有略過確認的旗標，也沒有預設團隊。原廠更新與後來的自簽更新各自需要補測。同位置信任不能證明替換檔是誰產生的。自簽樣本看不到原廠識別名稱，所以加 `--team` 等於核准該團隊在這個位置的所有程式：在換掉之前，該團隊簽署並放在這裡的任何程式都能通過來源檢查並進入補測，不只這個 CLI。`omnilane resign --check` 和 `omnilane doctor` 會顯示為 `"identifier_family": ""`。要綁定到這個產品，請在安裝有效原廠樣本時，不加 `--team` 再執行一次 `omnilane resign --trust-origin claude`，它會取代團隊層級的那筆核准。

```bash
omnilane resign --trust-adhoc claude   # 只有你自己會把 claude 簽成 adhoc 時才需要
```

已釘住的腳本或非 macOS 原生執行檔可用 `omnilane resign --trust-location VENDOR`。換位置或首次出現腳本時，查明來源後執行 `omnilane resign --approve VENDOR`，補測成功後再信任新位置；核准只限這一次，不建立通道。用 `omnilane resign --revoke-origin VENDOR KIND` 撤銷；`KIND` 可為 `developer-id`、`adhoc`、`script`、`no-platform-signature` 或 `location`（全部位置通道）。撤銷後的空清單仍優先於覆蓋檔舊信任。

`omnilane resign --check` 與 `omnilane doctor` 顯示種類、通道；被擋時也顯示觀察到的團隊與識別名稱。簽章壞了、無法查驗、macOS 原生檔沒簽章、通道檔損壞或屬於別台主機時一律停，核准指令不能修好這些問題。來源與登入失敗會給不同指引；須先還原有效安裝或本機通道備份，再重試。 來源阻擋適用於執行檔已變更的情況。未變更且已釘選的執行檔，沿用既有缺列補測、重試與證據更新規則。

通道存於綁定主機、0600 權限、原子寫入且變更前備份的 `$OMNILANE_HOME/transport-origins.local.json`，不可跨主機複製。`resign --init` 現在會在暫存政策中執行首次信任登錄，以沒有既有身分、路徑或政策項目的供應商為單位。它會檢查符合條件的執行檔來源、拒絕本機 adhoc 自簽樣本，並只在設定與驗證成功後寫入信任。既有信任不會被覆蓋，升級也不會自動信任腳本或非 macOS 執行檔。助理不得自行執行信任、核准、簽署者記錄或撤銷指令。

接著讓它每天跑一次。用什麼排程器都行，但一定要跑在**你的桌面登入工作階段裡**（CLI 需要鑰匙圈）。macOS 可以用 LaunchAgent：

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

上方 LaunchAgent 是選用範例，不會自動安裝排程。請在自己的桌面登入環境執行 `launchctl kickstart gui/$(id -u)/dev.omnilane.resign`，再用 `omnilane doctor` 檢查結果。

`omnilane resign` 的結束碼：

| 結束碼 | 意思 | 你要做的事 |
|---|---|---|
| 0 | 沒有東西變動，或變動的都已重簽 | 不用做 |
| 10 | 只有 `--check` 會出現：有東西變了 | 執行 `omnilane resign` |
| 20 | 來源、登入或驗證需要處理 | 依該類訊息操作；核准不能豁免壞簽章、無簽章或無法查驗 |
| 30 | 候選驗證或派工失敗，或線上檔案在驗證期間遭到修改 | 檢查報告以及是否有並行改動後再重試 |
| 2 | 沒有設定覆蓋檔 | 做第 2 步 |
| 40 (`EXIT_HOST_CONFIG`) | 主機設定載入失敗，或已設定的覆蓋檔無法讀取、JSON 不合法；不做變更 | 修正 stderr 指出的路徑與原因；每日工作的通知方式由負責人決定 |
| 50 (`EXIT_BUSY`) | 這台主機已有另一個 `omnilane resign` 在跑；不讀也不寫 | 等它跑完再執行這一次 |
| 60 | 已安裝通過驗證的選擇器，其餘保留的選擇器待複驗 | 用 `omnilane doctor` 查看原因，排除後執行 `omnilane resign` |

argparse 的用法錯誤也回傳 2；已設定但讀不到的覆蓋檔回傳 40，不是 2。

### 第 4 步：在助理裡面試試看

請你的助理執行 `omnilane whoami`。它應該回報自己是哪個模型、哪個強度，以及一個分數。接著請它派一件小事：「用 omnilane 讓 triage 車道數一數這個專案裡有幾個 TODO 註解」。

如果被拒絕，拒絕訊息會說是哪一關沒過、該怎麼辦：

| `failed_gate` | 白話 | 怎麼修 |
|---|---|---|
| `caller-identity` | omnilane 看不出是哪個模型在問 | 讓它把 `omnilane whoami` 當成那次工具呼叫裡的**唯一一條指令**。Codex 尤其如此：後面接了 `; echo $?`、`&&` 或管線就讀不到 |
| `target-transport` | 這台機器還沒證明過那個目標、CLI 之後更新過（已核准的更新可用 `omnilane resign` 零請求重新釘住），或某次派工由其他模型作答（`dispatch-model-mismatch`） | `omnilane resign`（第 3 步）；若為模型不符，重新探測該條目 |
| `downward-ceiling` | 目標模型的分數比發問的模型高；模型只能平派或往下派 | 從拒絕訊息列出的 `eligible_lanes` 挑一條，或用更高的強度啟動助理 |

Codex 的排程喚醒既有對話串時不會記錄強度。omnilane 這時會把該呼叫者限制在它那個模型的最低分，而不是直接拒絕：便宜的車道照常可用，貴的車道會告訴你要哪個強度才派得動。

完成通知與 `$OMNILANE_HOME/inbox/` 的工作階段綁定及投遞細節，請見[Foreman 完成收件匣](#foreman-完成收件匣)（僅連結技能不會安裝外掛通知流程）。

## 🧭 運作方式

omnilane 讓**任何**一個 agentic CLI 的主迴圈把子任務分類到車道(lane),
再於背景直接呼叫（不開互動畫面），把每條車道派工給該項工作最強的廠商——直接沿用你既有的訂閱登入
(`openrouter` vendor 例外:免裝任何 CLI,一把 API 金鑰直連):

```mermaid
flowchart LR
    M["主迴圈<br/><i>你在用的任一 CLI</i>"] --> T{{"routing.yaml<br/>一張共用路由表"}}
    T -->|hardest-coding| C1["Claude — Opus 5.6 (high)"]
    T -->|bulk-mechanical| C2["Codex — GPT-6.2 Sol (high)"]
    T -->|taste-final| C3["Claude — Sonnet 5.5 (xhigh)"]
    T -->|long-context| C4["Codex — GPT-6.2 Sol (high)"]
    T -->|live-search| C5["Grok — 4.7"]
    T -->|"arbitrate(選配)"| C6["vote — 1-4 模型評審團"]
```

- **`routing.yaml`** — 車道 → 廠商+模型+推理強度。一個檔案,四個執行框架共用。
- **候選鏈** — 一條車道可以列多個候選(`codex … | claude … | off`),
  派工時自動採用本機**實際裝了**的第一個廠商 CLI。只訂一、兩家也能用同一張表。
- **`scripts/dispatch.sh [--vendor V] <車道> "<任務>"`** — 查表後在背景直接呼叫（不開互動畫面），
  呼叫對應廠商的 CLI。`--vendor` 會鎖定點名廠商，不做降級。
- **`skills/omnilane/SKILL.md`** — 一份技能四個框架都能載入:
  先解析車道的目標模型，再透過相符的原生子代理或 CLI 派工。
- **`omnilane mcp`** — 同一套路由改以 MCP stdio server 提供,
  給走 MCP 而非 skill 整合的程式。

<div align="center">

| | | |
|:---:|:---:|:---:|
| 🧭 **一張表**<br/>四個執行框架共用 | 🪂 **候選鏈**<br/>自動降級到你有裝的 CLI | 🗳️ **意見評審團**<br/>重大決定多模型投票 |
| 🔒 **安全機制**<br/>排隊鎖 · 看門狗 · 禁巢狀 | 🌏 **五種語言**<br/>安裝器說你的母語 | ↩️ **完全可逆**<br/>`--uninstall` 一鍵還原 |

</div>

## 🛤️ 車道一覽(預設值;實際生效值跑 `scripts/dispatch.sh --list` 看)

AA `aa-v5.0.1-2026-11-17-v1`：**2026-11-17 經操作者核准**；76 列實測加上 22 列僅限明確指定的衍生上限。Gemini 4 Argon Medium 新增 AA 實測分數 48（`score_raw` 47.60，Argon Low 上限同步收緊為 48），由 `aa_rebaseline.py value` 排入 `ui-draft` 第 2 順位並置於 `hardest-coding` Gemini 尾段 Hydrogen High 正後方（須通過主機傳輸證明）；Carbon 與 Argon API 單價下調 50%（`$2/$10`），Hydrogen xhigh 補上 `mlcrOverall` `0.211`。

AA `aa-v5.0.1-2026-11-13-v2`：**已核准（操作者 2026-11-14 核准）**；75 列實測計分加 23 列只限明確指定的衍生上限。以下是這份快照對應的 0.63.0 歷史重排：六條價值車道（`hardest-coding`、`bulk-mechanical`、`hard-judgment`、`taste-final`、`ui-draft`、`long-context`）前段完整採用 `scripts/aa_rebaseline.py value` 鏈，備援尾段保留未入選計分列的原本相對順序（`bulk-mechanical` 首選由 GPT-6.1 Sol medium 升為 GPT-6.1 Sol xhigh；`hardest-coding` 與 `ui-draft` 在 Carbon 之後緊接 Claude Opus 5.5 high），`coding-overflow` 移除未計分的 Kimi／Qwen／OpenCode，`fast-agentic` 因 AA v5.0.1 未公布首字延遲維持原順序。`gemini-pro-orchestrator-g1-pro`（代理上限 54）與 22 列低強度上限列只限明確指定、不進任何車道、不可授權呼叫端上限，且即使在真人豁免下也必須有 `omnilane resign` 的主機傳輸證明。[重定基準報告](docs/reports/aa-rebaseline-2026-11-13-v2.md) · [Orchestrator 設計](docs/reports/aa-orchestrator-2026-11-13.md) · [全車道重排報告](docs/reports/aa-lane-rerank-2026-11-13.md)。

AA `aa-v5.0.1-2026-11-13-v1` 於 2026-11-13 核准，當時有 75 列計分。就原始版本而言，Gemini 4 Hydrogen（xhigh 54、high 51、medium 41、low 27）列入計分；當時建置該快照的主機上，agy 1.5.7 列得出四個選擇代號，包括 `gemini-4-hydrogen-xhigh`。價值規則當時沒有選出任何 Hydrogen 列。Hydrogen High 當時加在每條含 Argon High 的車道，排在 Argon 後面；當時由 Argon 處理的 `--vendor gemini` 呼叫仍會選到 Argon；Hydrogen 只服務無法使用 Argon 的主機（限 Google AI Ultra）。以上僅描述 2026-11-13 的歷史狀態：自 `aa-v5.0.1-2026-11-19-v2` 起，Gemini 4 Hydrogen XHigh 與 Gemini 4 Neon XHigh 僅供比較、不可派工，歷史分數保留。和 Carbon 一樣，Hydrogen 當時需要 `omnilane resign` 的主機證明才會派出；未證明的主機會跳過它。

AA `aa-v5.0.1-2026-11-12-v1`：**approved（操作者 2026-11-12 核准）**；沿用同一份 AA v5.0.1 擷取，71 列計分。Gemini 4 Carbon（high 60、medium 58、low 54；Google AI Ultra 在 Antigravity 可用，agy 1.5.5）由僅供比較改為計分列，可用 `gemini-4-carbon-high`／`-medium`／`-low` 指定。這三個選擇子字串是依 agy 把強度寫進型號的慣例推得，Google 沒有公布、也還沒有主機實測；要由有 Ultra（ADC）權限的主機跑 `omnilane resign` 確認。價值規則把 Carbon high（其次 low）排在 hardest-coding 首位、Carbon medium 排在 ui-draft 首位；其他順位不變，尚未用 `omnilane resign` 證明 Carbon 的主機會跳過它，選到的與先前相同。[證據](docs/reports/aa-rebaseline-2026-11-12.md)。

AA `aa-v5.0.1-2026-11-10-v1`：**approved（操作者 2026-11-10 核准）**；改用 AA Intelligence Index v5.0.1，68 列計分。新增 Claude Fable 5.2（max 65、xhigh 62、high 62、medium 56、low 54；需要 Claude Code 2.1.321 以上），並拿掉 v5.0.1 已不計分的列。該版快照當時由 Fable 5.2 xhigh 成為 hardest-coding 與 hard-judgment 的首選；Claude Opus 5 失去分數，long-context 改由 GPT-6 Astra（medium）領頭；Gemini 4 Carbon 當時僅列參考、沒有可派工代號，不在任何車道。每台主機都要跑一次 `omnilane resign`，讓 overlay 對新評分表重新驗證。[證據](docs/reports/aa-rebaseline-2026-11-10.md)。取代 `aa-v4.3.2-2026-10-28-v1`（2026-10-28 核准）。

AA `aa-v4.3.2-2026-10-27-v1`：**approved（2026-10-27 由主控依操作者當天「把新模型收進去」的指示核准）**；130 列計分、9 列未知。新增 GPT-6.1 Terra（六列，max 48），依價值規則放進 hardest-coding、bulk-mechanical、ui-draft、fast-agentic，各車道首選不變。仍待主機傳輸驗證。[證據](docs/reports/aa-rebaseline-2026-10-27.md)。取代 `aa-v4.3.2-2026-10-18-v1`（2026-10-19 核准）。

AA `aa-v4.3.2-2026-10-08-v1`：**approved（操作者已於 2026-10-08 核准）**；2026-10-08 已由官方確認 Haiku 5.5 的 `claude-haiku-5-5` 代號與五種強度，仍待主機傳輸探測。[證據](docs/reports/aa-haiku-5-5-evidence-2026-10-08.md)。

AA 快照 `aa-v5.1-2026-12-22-v1` 已於 2026-12-22 核准（`approved`）。Claude Opus 5.6 與 Sonnet 5.6 各有五檔評分（max、xhigh、high、medium、low）。兩款模型和 Neon 都需要各主機的傳輸證明。Hydrogen XHigh 與 Neon XHigh 僅供比較、不可派工；歷史分數保留。`gemini-pro-orchestrator-neon` 已列入選單，目前沒有可供模型派工的 AA 分數。 [Claude 5.6 評分](docs/reports/aa-rebaseline-2026-12-22.md) · [Mythos 5.2 分數來源](docs/reports/claude-mythos-5-2-scores.md) Helium XHigh / High / Medium / Low (每台主機都要先驗證). [AA v5.1](docs/reports/aa-rebaseline-2026-12-19.md).
下表採用 AA v5.1 隨附的 [routing.yaml](routing.yaml) 候選順序，不是上方的歷史快照。

| 車道 | 首選模型 | 備選模型 | 用途 |
|---|---|---|---|
| 🔥 hardest-coding | Claude Opus 5.6 (high) | Claude Opus 5.6 (medium) → Gemini 4 Carbon (High) → GPT-6.3 Astra (medium) → Gemini 4 Carbon (Medium) → Gemini 4 Carbon (Low) → Gemini 4 Hydrogen (High) → Claude Sonnet 5.5 (xhigh) → Claude Opus 5.5 (medium) → GPT-6.3 Astra (low) → Claude Opus 5.5 (high) → GPT-6.1 Terra (xhigh) → Claude Sonnet 5.5 (high) → Claude Fable 5.2 (xhigh) → GPT-6.3 Astra (xhigh) → GPT-6.3 Astra (high) → GPT-6.2 Sol (high) → GPT-6.2 Sol (xhigh) → GPT-6.2 Sol (medium) → Claude Opus 5.5 (xhigh) → GPT-6.1 Terra (high) → GPT-6.1 Terra (medium) → GPT-6.2 Sol (low) → Claude Opus 5.5 (low) → Claude Sonnet 5.5 (medium) → Claude Haiku 5.5 (high) → Claude Sonnet 5.5 (low) → GPT-6.1 Terra (low) → Claude Haiku 5.5 (medium) → Claude Haiku 5.5 (low) → GPT-6 Luna (xhigh) → GPT-6 Luna (high) → GPT-6 Luna (medium) → GPT-6 Luna (low) → Gemini Helium (High) → Gemini 4 Neon (High) → Grok 4.7 (high) → Grok 4.7 (low) | 最難的實作、深度除錯、正確性攸關的修改 |
| 🏗️ bulk-mechanical | GPT-6.2 Sol (high) | GPT-6.2 Sol (medium) → GPT-6.3 Astra (low) → GPT-6.1 Terra (high) → GPT-6.2 Sol (low) → GPT-6.1 Terra (xhigh) → GPT-6.1 Terra (medium) → GPT-6.2 Sol (xhigh) → Claude Opus 5.5 (medium) → Claude Sonnet 5.5 (high) → Claude Sonnet 5.5 (medium) → Claude Haiku 5.5 (low) → GPT-6.1 Terra (low) → GPT-6 Luna (low) → Gemini Helium (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → Grok 4.7 (low) | 重構、搬遷、測試、大面積掃描等耐力工作 |
| 🧹 triage | GPT-6.1 Terra (low) | GPT-6 Luna (high) → GPT-6 Luna (medium) → Claude Haiku 5.5 (low) → Claude Haiku 5.5 (medium) → Gemini Helium (Low) → Gemini 4 Hydrogen (Low) → Gemini 4 Neon (Low) | 大量掃描、第一輪篩選 |
| ⚖️ hard-judgment | Claude Opus 5.6 (xhigh) | Claude Fable 5.2 (xhigh) → Claude Fable 5.2 (high) → Gemini 4 Neon (High) → Gemini 4 Carbon (Medium) → Claude Fable 5.2 (medium) → GPT-6.2 Sol (xhigh) → Gemini 4 Neon (Medium) → Gemini 4 Carbon (Low) → Claude Opus 5.5 (high) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (Low) → Claude Fable 5.2 (low) → Claude Opus 5.5 (medium) → Claude Opus 5.5 (low) → Gemini Helium (High) → GPT-6.3 Astra (xhigh) → GPT-6.3 Astra (high) → GPT-6.3 Astra (medium) → GPT-6.2 Sol (high) → GPT-6.2 Sol (medium) → GPT-6.3 Astra (low) → GPT-6.2 Sol (low) → Claude Sonnet 5.5 (medium) → Claude Haiku 5.5 (high) → Claude Sonnet 5.5 (low) → GPT-6 Luna (high) → GPT-6 Luna (medium) → GPT-6 Luna (low) → Claude Haiku 5.5 (medium) → Claude Haiku 5.5 (low) → Grok 4.7 (high) → Grok 4.7 (low) | 架構裁決、深度推理、第二意見 |
| ✒️ taste-final | Claude Sonnet 5.5 (xhigh) | Claude Sonnet 5.5 (high) → Grok 4.7 (high) → GPT-6.3 Astra (xhigh) → GPT-6.2 Sol (xhigh) → GPT-6.3 Astra (high) → GPT-6.2 Sol (high) → GPT-6.2 Sol (medium) → GPT-6.3 Astra (medium) → GPT-6.1 Terra (xhigh) → GPT-6.3 Astra (low) → GPT-6.2 Sol (low) → Claude Haiku 5.5 (xhigh) → Grok 4.7 (low) → Claude Haiku 5.5 (high) → Claude Haiku 5.5 (medium) → GPT-6 Luna (xhigh) → GPT-6 Luna (high) → GPT-6 Luna (medium) → GPT-6 Luna (low) → Claude Haiku 5.5 (low) → Gemini Helium (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) | 對外文字與風格裁決；評測不等於審美證明 |
| 💬 consult | Claude Opus 5.6 (xhigh) | GPT-6.3 Astra (xhigh) → GPT-6.3 Astra (high) → GPT-6.2 Sol (xhigh) → Claude Fable 5.2 (xhigh) → Claude Opus 5.5 (xhigh) → Grok 4.7 (high) → Gemini 4 Neon (High) → Gemini 4 Carbon (High) → Gemini Helium (Xhigh) → Gemini Helium (High) → Gemini 4 Hydrogen (High) | 直接點名模型諮詢；保留 `--vendor` 避免降級 |
| 🎨 ui-draft | Gemini 4 Carbon (Medium) | Claude Opus 5.5 (medium) → GPT-6.3 Astra (low) → Claude Opus 5.5 (high) → GPT-6.1 Terra (high) → Claude Opus 5.5 (low) → GPT-6.3 Astra (xhigh) → GPT-6.3 Astra (high) → GPT-6.3 Astra (medium) → GPT-6.1 Terra (medium) → Gemini Helium (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → GPT-6.1 Terra (low) → GPT-6 Luna (xhigh) → GPT-6 Luna (low) → Grok 4.7 (low) | 只有附設計系統／參考圖時做 UI 草稿；不把評測誇大成審美證明 |
| 📚 long-context | GPT-6.2 Sol (high) | GPT-6.2 Sol (low) → GPT-6 Luna (xhigh) → GPT-6 Luna (high) → GPT-6 Luna (low) → GPT-6.3 Astra (xhigh) → GPT-6.3 Astra (high) → GPT-6.2 Sol (xhigh) → GPT-6.3 Astra (medium) → GPT-6.2 Sol (medium) → GPT-6.3 Astra (low) → Claude Opus 5.5 (xhigh) → Claude Opus 5.5 (medium) → Claude Sonnet 5.5 (low) → Claude Haiku 5.5 (medium) → Claude Haiku 5.5 (low) → Gemini Helium (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → Grok 4.7 (low) | 長文件整合；上下文容量本身不證明任務品質 |
| ⚡ fast-agentic | Claude Opus 5.6 (low) | Claude Sonnet 5.6 (low) → Gemini Helium (Medium) → Gemini Helium (Low) → GPT-6.2 Sol (medium) → GPT-6.3 Astra (low) → GPT-6.2 Sol (low) → GPT-6.1 Terra (low) → Gemini 4 Hydrogen (Medium) → GPT-6.1 Terra (medium) → GPT-6.3 Astra (medium) → Gemini Helium (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → Claude Sonnet 5.5 (medium) → Claude Opus 5.5 (low) | 高速多步驟工具迴圈、多模態檢查 |
| 📡 live-search | Grok 4.7 (high) | Gemini 4 Neon (High) → Gemini 4 Carbon (High) → Gemini Helium (Xhigh) → Gemini Helium (High) → Gemini 4 Hydrogen (High) → Claude Opus 5.5 (low) → off | 即時 X／網頁搜尋；備援只有一般網搜，不等同 X 脈絡 |
| 🚰 coding-overflow | Grok 4.7 (high) | Gemini 4 Carbon (High) → Gemini 4 Neon (High) → Gemini Helium (High) → Gemini 4 Hydrogen (High) → off | 明確指定時，把工作從 Codex 分出去以節省額度；供應商失敗後不自動跨家重試 |
| 🗳️ arbitrate | `off`（選配模型評審團） | — | 重大決定的內建意見評審團；預設停用，在 `routing.local.yaml` 啟用，每位評審每輪一次呼叫 |

此表為目前版本的內容。`omnilane list` 會顯示你安裝的版本實際採用什麼。

[2026-12-22 排序](docs/reports/aa-rebaseline-2026-12-22.md)：Opus 5.6 xhigh 在 HLE Diamond 比 Fable 5.2 xhigh 低一個百分點，但成本較低，因此排在 `hard-judgment` 首位。AA 尚未公布兩款 5.6 模型在 max 以下各檔的 MMMU-Pro 與 mlcrOverall 數據，因此 `ui-draft` 與 `long-context` 維持原順序。Gemini 需要本機傳輸驗證。`consult --vendor gemini` 不會跨供應商，但可能跳過未驗證或超出上限的候選。

表中的備援是已設定的候選，不是主機實際選到的結果。`omnilane list` 依可用性顯示每條車道的一個結果；`omnilane route --explain LANE` 顯示候選順序。用 `omnilane route --dry-run [flags] LANE "TASK"` 確認呼叫端、模式與傳輸條件，不會呼叫供應商。

> **0.63.0 全車道價值重排（`aa-v5.0.1-2026-11-13-v2`）：** Gemini 4 Carbon（High）領頭 `hardest-coding`（未驗證 Carbon 的主機首選為 Claude Opus 5.5（high）），Claude Fable 5.2（xhigh）領頭 `hard-judgment`，GPT-6.1 Sol（xhigh）領頭 `bulk-mechanical`，Gemini 4 Carbon（Medium）領頭 `ui-draft`。改前改後完整鏈與分數見[全車道重排報告](docs/reports/aa-lane-rerank-2026-11-13.md)與 [`docs/model-capabilities-2026-09.md`](docs/model-capabilities-2026-09.md)；各車道取捨見[常見問題](#-常見問題)。

### 自然語言諮詢

透過 `omnilane` 技能或 `/route`,你可以直接說: **「請 Opus 挑戰這個架構。」**
自然語言是由 Agent Skill 判讀,不是在 `dispatch.sh` 裡做自由文字 shell 解析。

- 只問「哪個模型適合」時,回答相符車道目前第一個可用模型,不發出模型呼叫。
- 只點廠商名時,使用該廠商在 `consult` 車道裡設定的候選模型。
- 點標準模型別名(例如 Opus)時,會鎖定技能表裡的確切模型家族。明確目標
  不存在或 CLI 不可用時會清楚失敗,不會暗中換廠商或模型家族。

## 用助理自己的子代理

omnilane 預設把工作交給廠商的命令列工具。當該做這件事的模型就是助理**自己那一家**的時候，再繞出去叫另一個 CLI 是多走一趟：多一次登入、多一個程序，那個 CLI 一更新又多一個會壞的地方。多數助理自己就能開子代理，omnilane 可以改成替它規劃這種工作。有兩種做法。

**跟助理跑一模一樣東西的工人（`--inherit`）。** 助理開子代理時*不指定模型、也不指定強度*，工人就是呼叫者的分身。分身不可能比本尊強，而 omnilane 的分數檢查要防的就只有這件事，所以這條路不需要廠商 CLI、不需要傳輸覆蓋檔；呼叫者的強度讀不到、或覆蓋檔過期時，它照樣能用。

```sh
omnilane native-context --workdir /absolute/repo --inherits-caller-runtime   # prints a capability file
omnilane route --inherit --native-context /path/printed/above --workdir /absolute/repo triage "Count the TODO comments"
# -> a PENDING handoff (JSON). The assistant now starts its own sub-agent with no
#    model argument, checks the result, and records it:
omnilane jobs --json complete-native JOB_ID /absolute/completion.json
omnilane jobs --json status JOB_ID
```

老實的部分：交接單上標著 `satisfies_lane_target: false`。車道在這裡只是「這是哪一類工作」的標籤。這樣做出來的結果是「助理自己的子代理」做的，絕不是「hardest-coding 那個模型」做的；需要比呼叫者更強模型的車道，照樣會被拒。`--inherits-caller-runtime` 是助理自己聲明「我的子代理工具就是這樣運作」，omnilane 觀察不到。各家目前已知的狀況：

| 助理 | 不帶模型參數的子代理 |
|---|---|
| Claude Code | 官方文件寫明會用主對話的模型，強度沿用工作階段（除非代理定義另有設定）。內建 general-purpose 代理、且沒設 `CLAUDE_CODE_SUBAGENT_MODEL` 時成立。請在自己的主機驗證繼承行為 |
| Codex | `collaboration.spawn_agent` 不帶模型、不帶強度。請在自己的主機驗證繼承行為 |
| Grok Build | 文件寫明沿用上層的模型（內建 `general-purpose` 代理是 `model: inherit`）；強度沒有文件說明。請在自己的主機確認支援情形 |
| Antigravity | `agy` 1.2.7 找不到子代理工具。不適用 |

**助理的工具能指定的特定模型。** 把工具真正接受的東西寫進能力聲明檔（從 `omnilane native-context` 產生的檔開始，每組確切的模型與強度加一列），再用一般的 `omnilane route` 帶上 `--native-context FILE`。只有某一列完全相符時 omnilane 才會用子代理：模型、強度、模式、工作目錄、工具、隔離方式、生命週期都要對上。同一家廠商不等於同一個模型，也不會從你裝了哪些 CLI 去猜。`--executor native` 不符就失敗、不回退；`--executor cli` 強制走外部 CLI。如果同廠商的目標只因為沒給檔案而走了 CLI，派工現在會明說。

不管哪一種，子代理都共用助理的工具與檔案系統：沒有作業系統層級的沙箱，`advise`／`work` 是意圖，不是強制。背景、常駐、具名對話串、多輪、投票與 `sysops` 工作仍走 CLI。協定處理需要 Python 3.9 以上。結構定義、完成檔、代理重用與取消：見 [docs/native-executor.md](docs/native-executor.md)。

<details>
<summary><b>模型角色指引：仍須派工</b></summary>

<br/>

車道的最佳模型不因主控是誰而改變。以下是角色指引，不是親自執行的豁免：
即使模型相同，也要委派給子代理。呼叫端明示模型、推理強度、任務模式與工作目錄，
並以空工具陣列及 `shared-inherited` 隔離和生命週期能力同列相符時，才採原生代理；否則走 CLI。
主控負責編排與驗收，工作代理執行任務且不得再派工。

候選順序請看上方車道表，這台主機各車道目前可用的選擇請用 `omnilane list` 查看，呼叫端分數上限請看[技能](skills/omnilane/SKILL.md#notes-for-your-main-model)。Fable 5.2 需要 Claude Code 2.1.321 以上版本；Hydrogen XHigh 和 Neon XHigh 僅供比較，不能派工。

</details>

## 🖥️ Live Board

每一次派工——不論前景或 `--background`——都會寫入磁碟成為一筆工作（job）。Live Board
是架在這個 job 儲存上、選配且唯讀的本機工作台:每個模型被問了什麼、答了
什麼、怎麼路由、是否還在執行,一眼看完。

<div align="center">

<img src="docs/live-board.png" alt="Omnilane Live Board 桌面版——左側為工作清單,右側為選定工作的任務、公開結果與模型路徑" width="820"/>

<img src="docs/live-board-mobile.png" alt="Omnilane Live Board 手機版——可搜尋的工作清單與狀態篩選" width="280"/>

</div>

```bash
omnilane ui start    # 啟動或沿用伺服器，印出通過驗證的網址
omnilane ui status   # 查看本機伺服器狀態
omnilane ui url      # 印出目前通過驗證的網址
omnilane ui stop     # 正常停止
```

桌機版的工作清單與詳細內容可各自捲動;手機版使用清單／詳細內容切換，支援返回
鍵與 Esc。伺服器傳送事件(SSE)會即時更新，又不會重建目前聚焦的工作列;短暫
斷線時保留最後畫面並自動重連。可把任何已載入的工作釘成參考，再選另一筆工作，
並排比較模型路徑與公開結果;參考快照只留在瀏覽器記憶體，關頁即消失。服務只綁
`127.0.0.1`、用隨機 token 保護、全程唯讀。畫面只顯示 `task.txt` 與公開的
`out.txt`，不顯示工作端或廠商原始 log。

搜尋與狀態篩選會套用到最近保留的 50 筆工作歷史。按「匯出目前結果」只會把畫面上
目前可見的公開中繼資料下載成 JSON；不含 token、任務本文、結果本文、工作目錄與原始 log。

畫面提供英文、日文、韓文、繁體中文與簡體中文。首次載入依瀏覽器語言決定，可用標題列
的切換器覆寫，選擇會記在本機。

Live Board、呼叫端身分辨識與傳輸重簽都需要 Python 3.9 以上。一般安裝與派工不能只靠 Bash 入口。

### Foreman 完成收件匣

已完成的派工會在 `$OMNILANE_HOME/inbox/` 寫入私有完成紀錄。Claude Code 的 `SessionStart` 掛鉤會將各 Foreman 由掛鉤提供的工作階段 ID 綁定至其執行中行程樹，隨附的 `UserPromptSubmit` 掛鉤則會在 Foreman 下一次輸入提示時，原子投遞最多十筆屬於該工作階段的紀錄。不含工作階段 ID 的舊紀錄仍沿用原派工的 `workdir` 範圍；已認領的紀錄會移至 `inbox/consumed/`。派工時設定 `OMNILANE_INBOX=0` 可停用紀錄建立，預設為啟用。

## 📦 安裝

前置需求:想路由到的廠商 CLI(`codex`、`claude`、`grok`、`agy`,另可選
`kimi`、`qwen`、`opencode`)已登入且在 `PATH` 上——**有幾家裝幾家就好**,
缺的車道會自動降級。`openrouter` vendor 是例外:不需要任何 CLI,只要
`curl` 和環境變數裡的 `OPENROUTER_API_KEY`。

最快:`./install.sh` — 自動偵測本機的 CLI、接好技能、列出其餘的外掛安裝指令、
印出這台機器的生效路由表,最後問你要不要進入互動設定選單(`--uninstall` 可逆)。
安裝介面依系統語言自動切換(英/繁中/簡中/日/韓,可用 `OMNILANE_LANG=zh-TW`
強制)。另提供選配的各 CLI **常駐路由提示**:在各 CLI 指令檔加入一段短版、有
標記、可逆的區塊(`~/.claude/CLAUDE.md`、`~/.codex/AGENTS.md`、
`~/.grok/Agents.md`、`~/.gemini/GEMINI.md`——路徑可能隨 CLI 版本不同),
讓主迴圈記得查路由表;非互動安裝可帶 `OMNILANE_HOOKS=all|none|claude,codex`。

Foreman 完工通知需要安裝 Claude Code 外掛；只用技能符號連結的方式不會投遞完工通知。從這份版本庫檢出目錄安裝外掛：

```bash
claude plugin marketplace add <本專案資料夾路徑>
claude plugin install omnilane@omnilane
```

npm 套件不含 `install.sh`。用 npm 安裝後，若要讓 Claude Code 讀到技能，請自行建立連結（Codex 請改用 `~/.codex/skills`）：

```bash
mkdir -p ~/.claude/skills
ln -s "$(npm root -g)/omnilane/skills/omnilane" ~/.claude/skills/omnilane
```

重裝時會在原位置替換既有標記區塊，保留前後位元組；沒有區塊才附加到檔尾。
短版提示只在需要委派時引導讀取 `SKILL.md`，生效路由則查 `omnilane list`。

`./install.sh --check` 可唯讀檢查漂移；安裝或 `--uninstall` 加上
`--dry-run`，可先預覽每個由這份 checkout 擁有的檔案動作。
要還原安裝器擁有的連結與標記提示，執行 `./install.sh --uninstall`。

若用 npm 安裝，`npm uninstall -g omnilane` 會移除程式。設定與工作紀錄仍留在 `~/.omnilane`（或 `$OMNILANE_HOME`）；不再需要時，把該資料夾移到垃圾桶即可。若曾加上技能連結、助理外掛或 LaunchAgent，也請一併移除。

手動設定：

- **Claude Code**:以外掛安裝(附 `/route`、`/route-jobs` 指令,並內建
  `SessionStart` hook,開場自動注入路由提醒,不必修改 CLAUDE.md),
  或把 `skills/omnilane` 放進 `~/.claude/skills/`。
- **Codex**:把 `skills/omnilane` 放進或連結到 `~/.codex/skills/`。
- **Grok Build**:`grok plugin install <本 repo 路徑> --trust`
- **Antigravity**：[建置、嚴格驗證並安裝獨立外掛](docs/antigravity-plugin.md)。

### MCP server

`omnilane mcp` 會啟動零依賴、跑在本機的 MCP stdio server,讓任何支援 MCP
的程式不必安裝 skill、也不用加路由提醒,就能發現並呼叫 omnilane。在該程式的
設定裡指向已安裝的 CLI 即可:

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

Server 提供 `route`,以及一組唯讀查詢工具:`list_lanes`、`explain`、`validate`、`dry_run`、`jobs_list`、`jobs_status`、`jobs_result`、`jobs_stats`、`jobs_recommend`、`jobs_audit`、`doctor`,以及必須明確選用的 `provider_probe`。
`route` 預設唯讀 `advise` 模式;選 `work` 的呼叫必須同時提供明確的
`workdir`。

MCP 伺服器本身只需要 Node.js(不裝任何 npm 套件);設定與派工還需要 Python 3.9+ 和 Bash。也可以直接
`npm install -g omnilane`,CLI 連同 MCP server 一起裝好。

## ⚙️ 自訂設定

三層,全部選用:

1. **互動選單** — `scripts/configure.sh` 列出可設定的車道,讓你逐條選
   廠商 → 模型 → 推理強度(有建議清單,也可自由輸入未來的新模型名),
   寫進 `~/.omnilane/routing.local.yaml`。多廠商 `consult` 會刻意略過,
   要改請手動編輯。`install.sh` 裝完會主動問要不要跑。
2. **`~/.omnilane/routing.local.yaml`** — 手改覆寫檔,格式同 `routing.yaml`,
   本機優先。參考 `routing.local.yaml.example`。
3. **`~/.omnilane/local.sh`** — 機器專屬的執行檔路徑、proxy、認證包裝;
   每個執行器都會載入,永不進版控。參考 `local.sh.example`。

隨時檢查結果:

```
scripts/dispatch.sh --list     # 生效表,標出候選鏈降級與關閉的車道
```

## 📖 指令參考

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

`configure diff` 在兩份檢視中保留 `local.sh` 的相同本機可用性設定，因此比較的是路由覆寫，而不是本機程式設定遺失造成的差異。 任一檢查失敗時，會回傳該結束碼並說明失敗階段，而不會輸出比較結果。

`configure get` 會傳遞檢查失敗的結束碼，不會回傳不完整資料或誤報車道不存在。`configure list` 會回報存在性檢查錯誤；覆寫設定確實缺失或為空時仍正常成功。

`configure set` 先驗證暫存候選設定，再發布，並保留既有檔案的權限模式。讀取既有路由內容失敗、驗證程式意外失敗或目標車道出現結構錯誤時，原設定保持不變；可用性警告與其他車道錯誤仍按既有規則處理。

`configure set`、互動選單與 `dispatch.sh --validate` 都會用 AA 登錄表檢查模型名稱。登錄表認得的完整名稱（`claude-sonnet-5-5`、`gemini-4-neon-high`）會接受。型錄別名（`sonnet`、`opus`、`grok-4.3-official`），或強度寫在名稱裡卻只給主名（`gemini-4-neon`）時，會以 `FAIL <lane> candidate=<n> inexact-model=<vendor>/<model>` 拒絕，並提示完整名稱。登錄表完全沒有的名稱（例如快照之後才推出的模型）會接受，並顯示 `WARN <lane> candidate=<n> unregistered-model=<vendor>/<model>`：登錄表更新前，模型呼叫端派工會被拒絕（`unknown-model-name`），真人操作者仍可用 `--operator-asserted-human` 派工。`configure set` 會寫入並在 stderr 重複警告；選單會確認一次（預設為否）。名稱與已登錄者相近時，提示會列出最接近的選項。

`configure unset` 先完成讀取與篩選，再沿用原本的就地寫入方式更新目標檔案。讀取或篩選失敗時原內容不變；寫入失敗會回報錯誤，但不保證回復。

Bash、Zsh 與 Fish 補全包含文件中的頂層命令、目標命令與工作命令群組。選擇補全只會填入命令文字，不會執行工作操作。

未指定 `--vendor` 時，`benchmark` 從有效路由清單取得供應商，並略過顯示用的 `unavailable` 標記。若沒有可供 benchmark 使用的供應商，會以結束代碼 2 回報未找到設定的供應商；預設仍只預演，不呼叫供應商。

工作的 `list` 與 `status` 使用一致的觀測狀態。`dead` 表示沒有記錄結束碼，且工作程序的 PID 無效或已不存在；它不會出現在 `--status running` 中，可用 `--status dead` 篩選。`result` 會說明未記錄結束碼，不再誤稱程序仍在執行。尚無 PID 的啟動階段仍沿用 `running` 狀態，不會推測結束碼。

`--thread NAME` 會在多次單次派工間延續命名的 Claude、Codex、Grok 或 Gemini
對話。0.33.0 會固定供應商、模型、effort 與實體工作目錄；可用
`jobs.sh threads`、`threads show NAME`、`threads rm NAME` 管理本機狀態，
移除狀態不會刪除供應商端工作階段。

`jobs recommend` 只讀取通過驗證的公開中繼資料與結束碼。候選達到最低樣本數後，
依成功率、樣本數、廠商名稱排序；預設至少三筆已完成工作。它不讀任務／結果本文，
也不修改路由。

`doctor --probe V` 只會做一次有逾時上限的 advise 模式供應商呼叫，回傳可用性、
選到的模型、耗時與回應位元組數，不回傳回答本文；未帶 `--probe` 時仍完全離線。
`benchmark` 使用 `benchmarks/workloads.tsv` 的固定題組，預設只解析路由、不呼叫供應商；
`--run` 才是實際呼叫閘門，成本總額也只依 `--cost-per-call` 明確提供的估值計算。

**重大決定可以開評審團,不是問一個人。**`arbitrate` 車道**預設關閉**——
評審團每評審每輪燒一次額度,所以做成選配。要用就在 `routing.local.yaml`
寫 `arbitrate: vote codex,claude,grok -`,或跑設定選單,從
codex/claude/grok/gemini 自選 1-4 個評審。開了之後,同一個問題丟給每個
評審,意見並排回來,由發問的主控模型當主席下裁決。強度欄填 `2` 開辯論輪
——每個評審看完整個評審團的意見,只針對分歧互駁。進階使用者可用
`exec` 廠商換成自己的閘門:`arbitrate: exec /路徑/腳本 -`,腳本收
`MODE WORKDIR EFFORT PROMPT_FILE OUTPUT_FILE`、把裁決寫進 `OUTPUT_FILE`
(見 `scripts/runners/run-exec.sh`)。

結束碼:`2` 用法錯誤(包含廠商值不合法,或指定廠商不在該車道)、`3` 車道已關閉、
`4` 候選鏈沒有可用 CLI,或指定廠商已設定但其 CLI 不可用、
`5` 第一輪成功評審太少、`6` 第二輪沒有任何反駁成功、`86` 拒絕巢狀派工、
`87` 等鎖逾時、`124` 整體任務逾時;
其餘直接透傳工作端自己的結束碼。

背景工作需要 Perl 監督程序，才能取消整個程序群組；單有監督程序不會新增總時限，未設定時 `job_timeout` 仍為 `null`。單次呼叫另由 `scripts/lib/call-timeout.pl` 計時，逾時回傳 142；整份工作逾時回傳 124。`jobs close` 最多等待 11 秒，包含程序群組清理。

受監督的工作會繼承隨機的 `OMNILANE_JOB_TOKEN` 與 `OMNILANE_JOB_ID`。取消或整份工作逾時後，監督程序會找出帶有完全相符權杖、且在工作之後啟動的程序，處理透過 `setsid` 等方式離開群組的殘留；正常完成時只計數。`jobs --json status` 增加 `"leftovers":{"reaped":N,"remaining":M}`，文字狀態有殘留時會附上 `leftovers=M`。macOS 的 `/bin/bash` 等平台執行檔會隱藏環境，清除環境的程序也無法用此方式找到。

### 確認取消或整份工作逾時後的收尾

取消指令結束不代表沒有殘留行程。請針對個別工作逐項確認，不要只憑取消指令的結束碼判斷所有輔助行程皆已停止：

```sh
JOB_ID='<the-job-id>'
omnilane jobs cancel "$JOB_ID"
omnilane jobs --json status "$JOB_ID"
JOB_DIR="${OMNILANE_HOME:-$HOME/.omnilane}/jobs/$JOB_ID"
WORKER_PID="$(cat "$JOB_DIR/pid")"
ps -o pid=,ppid=,pgid=,lstart=,stat= -p "$WORKER_PID"
```

用 `omnilane jobs --json status JOB_ID` 檢查實際結束碼（通常取消是 143、整份工作逾時是 124）與 `leftovers.remaining`。若已啟用完成收件匣紀錄，該工作的收件匣收據必須回報同一個結果；收據只記錄結果，不能單獨當成行程已靜止的證明。0 代表監督行程最後一次掃描時沒有殘留；缺值、`unknown` 或非零都不能當成 0。收尾會在兩秒內重新掃描，最後一次 KILL 前會再次核對 PID 與啟動時間。[驗證指令與限制](README.md#verify-cleanup-after-cancellation-or-whole-job-timeout)。

## 🎭 模式

- **advise（預設）**：本機唯讀分析；供應商支援時可用原生網頁／搜尋工具。模型連線保留，修改工具受限；不同供應商的 X／網搜能力不視為等同。
- **work**：檔案與命令操作限制在明示的 `--workdir`，關閉代理工具對外連線，但保留模型連線。尚未支援的強制邊界會在呼叫模型前停止，不偷偷變成 sysops。
- **sysops**：每次派工明示選用，開放代理工具、檔案與網路存取；永遠不是車道預設值，任務須列明可執行操作。

CLI 省略 `--workdir` 時預設為呼叫端目前目錄；任務書仍應明示工作目錄。MCP `route`／`dry_run` 的 work 介面則另行要求明示 `workdir`。

Codex 與 Claude 的三種模式使用不同政策。Agy advise／sysops 使用獨立的每工作階段原生設定，不替換訂閱認證；Agy 1.1.27 work 已以四個經驗證工具及原生終端沙箱完成限定的新建／續接驗收：工作目錄內讀寫、修改、編譯及越界寫入拒絕通過。外部暫存／快取讀取也受限；每次啟動重寫明示設定，不宣稱設定全程不可變。另一次正式 work 即時／FIFO 兩輪驗收已通過前輪讀回、越界寫入拒絕及正常關閉，來源保持不變。Grok advise 使用原生工具允許／拒絕規則；Grok 1.0.13 的完整一次性 `plain` 路徑已驗證原生關鍵字搜尋、抓頁及寫入拒絕，使用內部網頁工具 ID 與每筆工作的 MCP 就緒狀態隔離，不關閉掛鉤。若 `CONTEXT_MODE_MCP_SENTINEL_DIR` 已設為非空值，會在呼叫模型前明確回報衝突，不覆寫原設定。原生子程序網路隔離僅支援 Linux，因此 macOS Grok work 預設仍保留閘門；Grok 即時模式仍須明示 sysops，此次 advise 結果不擴張到其他路徑。OpenRouter 維持僅 advise；其餘供應商不自動納入這份四供應商契約。證據範圍見[日期化執行驗收表](docs/model-capabilities-2026-09.md#f-mode-runtime-gate-2026-09-06)。

macOS 上的 Grok work：操作者可以只在 `routing.local.yaml` 加上 `option.grok-macos-work: unconfined`，啟用**沒有隔離**的單次 work。預設關閉；關閉時，macOS 的 work 候選鏈會略過 Grok。開啟時 `doctor --strict` 會失敗。詳見[選項、風險與 Grok 工人必用的任務書範本](docs/grok-unconfined-work.md)。

## 🔒 內建安全機制

- **禁止巢狀派工** — 工作端不得再往外派(`OMNILANE_DEPTH` 守衛,結束碼 86),
  杜絕 AI 叫 AI 的額度連環燒。
- **Codex 排隊鎖** — 同一目標目錄的 codex 派工自動序列化(鎖以正規化後的
  workdir 為鍵);崩潰殘留的鎖以擁有者 PID 偵測後安全接管。
- **看門狗** — 每個工作端跑在 `timeout`/`gtimeout` 之下,兩者皆無時退到
  perl-alarm 後備(原生 macOS 就是這情況),卡死的 CLI 不會掛整晚。
  上限作用於**每次 CLI 呼叫**,優先序由高到低:`--timeout SECONDS` > 單一車道
  `OMNILANE_TIMEOUT_<LANE>`(車道名大寫、`-` 換成 `_`,如
  `OMNILANE_TIMEOUT_HARD_JUDGMENT`) > 全域 `OMNILANE_TIMEOUT`(預設 600 秒)。
  它是單次呼叫的防卡死看門狗,不是整個任務的時間預算:會重試的 vendor(grok)
  或 vote 面板(評審 × 輪次)會發起多次呼叫,總耗時可能是該值的數倍。
- **整體任務保險絲** — 選配的 `--job-timeout SECONDS` 用同一個程序群組監工,
  一次涵蓋等鎖、重試、所有評審與輪次。優先序為旗標 >
  `OMNILANE_JOB_TIMEOUT_<LANE>` > `OMNILANE_JOB_TIMEOUT` > 關閉；唯一的自動例外
  是 Codex 在 Git worktree 外執行 `work` 時，若未設定整體上限，就沿用解析後的
  單次呼叫看門狗作為整體保險絲，上限為監工支援的 999999999 秒。到期會清掉
  受監工的程序群組並回傳 124。這個自動保險絲需要內附的 Perl 監工；若環境
  無法使用，派工會警告但仍透過原有單次呼叫看門狗路徑執行非 Git 工作；若連
  單次看門狗工具都沒有，該路徑會另外警告。
  大型程式碼庫的完整深度審查，建議先從
  2–4 小時(7200–14400 秒)起跳,單次呼叫看門狗可先設 30 分鐘;這只是建議值,
  不會寫死成預設。
- **背景工作生命週期** — `--background` 的工作端跑在自己的 process group,
  呼叫端退出也不受影響;被中止會將結束碼寫入磁碟,`jobs.sh status` 會報 `dead`
  而不是永遠顯示 `running`。
- **完整任務傳輸** — 純 API 目標收到全文；供應商回報模型上下文超限時，結束碼為 2。Claude、Codex、Grok、Gemini 與 vote 超過傳輸上限時，將全文存入工作目錄的 `.omnilane-tmp/job-<UUID>/`，改送含位元組數與 SHA-256 的檔案指標。原生交接與 `--inherit` 使用相同位元組檢查，其餘目標超限則拒絕。所有層級都有 1,048,576 位元組的失控輸入防線，這不保證模型讀得下全文。預演不建立任務檔，只在任務會改走檔案時列出層級。暫存檔與純 API 請求內文逐位元組保留 stdin 任務，含尾端換行；參數形式的任務照 main：讀任務檔的 runner（Codex、Grok、exec、純 API）會收到 `task.txt` 補上的那個換行，以單一 CLI 參數傳送的 runner（Claude、Gemini、OpenCode、Kimi、Qwen）與即時首訊息則去掉尾端換行。目錄權限 0700、檔案 0600，每個工作或討論串回合結束即清除，即時追訊檔保留至關閉。投票第二輪只有模型意見可縮短。詳見[任務傳輸](docs/task-transport.md)。

## 📬 即時信箱

單次呼叫的 `--timeout` 涵蓋整個常駐工作階段，完成一輪不會停止或重設計時。Claude、Gemini 只有在所有已送出輪次都取得供應商 SUCCESS、且有可用輸出時，才將已回答後的逾時視為成功，輸出末尾標示 `closed by per-call timeout after Ns; last turn completed`；Gemini 尾端的取消錯誤不會推翻已完成輪次。仍有未回答輪次時保留結束碼 142，標示 `CALL_TIMEOUT`，`jobs.sh stats` 同時計入 `failed` 與 `call_timed_out`。讀完回答請儘快用 `jobs close ID` 關閉；一次性的背景工作可用 `--single-shot`。

即時信箱是常駐背景派工，不是一次性派工。Claude 與 Gemini 保留 `--background` 自動使用即時信箱的既有行為；Codex 與 Grok 預設維持一次性派工，只有明示 `--background --live` 才啟用。派工者能補傳指示，並負責用 `jobs.sh close ID` 收尾；閒置上限或設定的整體工作逾時（`--job-timeout`）仍會使工作結束。

```bash
scripts/dispatch.sh --background --vendor claude hard-judgment "檢查逾時失敗的原因"
# 將 dispatch 顯示的工作 ID 存成 $ID
scripts/jobs.sh send "$ID" "再確認重試路徑。"
scripts/jobs.sh watch "$ID"
scripts/jobs.sh tail "$ID" --lines 20
scripts/jobs.sh close "$ID"
scripts/jobs.sh retry "$ID" --background
```

前景派工與前景 `jobs retry` 在工作失敗時也會印出已儲存的公開輸出，再回傳該工作的非零結束代碼。背景派工保留原有 job ID 輸出。

`watch` 追隨 `$JOB_DIR/events.jsonl`；`tail` 讀取公開的 `out.txt`。Claude、Gemini、Codex 與 Grok 都支援即時信箱，但 Codex／Grok 自動選擇時仍是一次性派工，必須明示 `--live`。Grok 的 advise／work 即時請求會在啟動前停止，因為 ACP 未強制這些受限模式的邊界；一般 advise 採用一次性原生工具允許／拒絕規則。供應商不支援 `--live` 時立即失敗。`--single-shot` 對所有供應商強制一次性派工。`--idle-timeout SECONDS` 設定閒置上限，預設 900 秒，設為 `0` 則停用。

Grok 即時工作需要明確指定 `--mode sysops`。工作目錄預設是目前目錄，也可以用 `--workdir DIR` 指定。

閒置時不會發出 API 呼叫，也不會增加 API 費用。預設若 900 秒內沒有新信箱訊息或新結果事件，工作程序會自動收尾；整體工作逾時仍是外層上限。處理完成可提早執行 `close`。對已結束或不是即時信箱的工作使用 `jobs.sh send`，會明確報錯並失敗。送出後不需追蹤的工作、沒有即時支援的供應商，或必須從乾淨狀態重跑的情況都不適用；請使用新的派工，或在工作完成後使用 `retry`。

## 🎯 目標編排

`omnilane goal` 是由呼叫端（Foreman）管理的工作紀錄。迴圈由呼叫端負責，也就是開啟目標的代理工作階段或終端機前的人：派出一份工作，從完成信箱或 `omnilane jobs wait` 收回結果，判斷下一份工作，再重複執行。工作數與秒數預算預設都不設上限；只有傳入 `--budget-jobs N` 或 `--budget-seconds S` 時，才會啟用對應的硬上限。omnilane 只負責記帳；每次 goal dispatch 前會檢查呼叫端設定的上限與預設啟用的重複失敗熔斷器，Foreman 關閉目標時才彙整報告。

```bash
GOAL_ID="$(omnilane goal open "修好不穩定的結帳整合" \
  --budget-jobs 4 --budget-seconds 900 --workdir /path/to/repo)"
JOB_ID="$(omnilane goal dispatch "$GOAL_ID" --single-shot --mode work hardest-coding \
  "重現結帳失敗，完成最小修正並驗證")"
omnilane jobs wait "$JOB_ID" --timeout 900
omnilane jobs result "$JOB_ID"
```

記錄成功或關閉目標前，請先確認 wait 的結束碼、讀取 `omnilane jobs result "$JOB_ID"`，並驗證改動。

```bash
omnilane goal note "$GOAL_ID" "已用結帳整合測試驗證修正"
omnilane goal close "$GOAL_ID" --summary "結帳整合已穩定"
```

更新中斷後，失敗次數會從持久化工作紀錄重建，不會重複計數。`goal close` 只在報告寫入成功後關閉目標；若寫入失敗，修正錯誤後可重試關閉。

目標忙碌時會顯示唯讀的鎖定擁有者診斷，並維持結束碼 75。不會自動移除鎖定；紀錄中的 PID 無法證明擁有權，因此復原前仍須人工確認。

目標狀態與報告會如實顯示 `dead` 和 `missing`，不再誤稱仍在執行。工作狀態證據不可用或不一致時顯示 `unknown`，不捏造結束碼或失敗次數。各工作秒數仍是派出後的經過時間，並非實際執行時間；目標預算不變。每份未完成工作各做一次最多兩秒的本機狀態查詢。

正常清理已完成工作的檔案後，目標仍保留已驗證的結束碼、完成時間與截至完成的經過秒數。狀態與報告會另標示 `artifacts=missing`。沒有已記錄完成結果的工作仍維持遺失或未知，清理不會產生虛構的結束結果。

目標派工會先持久化意圖並預留一個工作名額，再以一次性的領取紀錄，在啟動前綁定意圖與產生的工作 ID。`spent_jobs` 仍計算已記錄工作；`reserved_jobs` 表示尚未釐清的提交。未釐清或損壞的台帳會阻擋新派工與結案。對帳只修復紀錄，不啟動工作、不捏造結束碼，也不重試結果不明的提交。

使用具名對話串的目標派工，其 stdout 只輸出確切的工作 ID；驗證 ID 後，對應的對話串通知會顯示在 stderr。直接背景派工仍保留原有的「通知加工作 ID」stdout 格式。

`goal dispatch` 會啟動背景工作，不支援 `--dry-run`；該選項會在目標狀態變更前被拒絕。若要預覽路由，請直接使用 `omnilane dispatch --dry-run [options] LANE "TASK"`。 直接預覽不會繼承目標的工作目錄；需要時請傳入 `--workdir DIR`。

目標預算紀錄必須使用 JSON 整數，不接受布林值或數字字串。選用上限仍是 `null` 或 1..999999999；計數器必須非負且位於支援的數值範圍。無效欄位會在更新台帳或派工前被拒絕。工作目錄路徑不支援定位字元、歸位字元（CR）、換行或 NUL；一般空白與 Unicode 仍受支援。

派工報錯或結果遺失時，先查看 `goal status` 再決定是否重新提交：再次執行相同指令仍會建立新意圖，因此保證的是每個意圖最多啟動一次，而不是所有相同指令自動去重。對帳需要有效的既有工作 PID／結束碼證據；若在對帳前清掉證據，預留名額會保持未釐清。已完成對帳的目標歷史不受清理工作檔案影響。舊目標仍可讀取，不會自動回收過期鎖定或恢復結果不明的意圖。

背景工作開始收尾後，HUP/TERM 不會改寫已選定的結束狀態。完成通知會略過已消費紀錄，每次提示最多傳送十筆，包含無法讀取紀錄的通知。

目標狀態存放在 `$OMNILANE_HOME/goals/<goal-id>/`。用 `goal status` 可查看預算用量、熔斷次數，以及每份工作陸續寫入的中繼資料與結束狀態。`goal close` 會寫入 `report.md` 並印出路徑。單一而且作法明確的工作直接派工即可；有傳入預算旗標時，該上限是硬限制，不代表保證完成。

## ❓ 常見問題

<details>
<summary><b>這些訂閱我全都要有嗎?</b></summary>

<br/>

不用。每條車道都是候選鏈,派工時採用本機實際裝了的第一個候選。只有一份訂閱時,
整張表會收斂到那一家;整條鏈都沒有的車道自動關閉,不會報錯。跑
`omnilane doctor` 可以看到這台機器現在實際接得到什麼,`routing.local.yaml.example`
也附了常見情境的起手設定檔(只有 Claude、以 Codex 為主、沒有 Codex)。

</details>

<details>
<summary><b>omnilane 會不會把我的程式碼送到新的地方?</b></summary>

<br/>

不會多出新的去處。派工是呼叫你早就裝好也登入過的廠商 CLI,所以程式碼只會到達
你本來就在用的那幾家。執行器在呼叫訂閱制 CLI 前會剝掉 API 金鑰環境變數,避免
一把殘留的金鑰把你悄悄切到按 token 計費。唯一的例外是 direct-API vendor 家族
(`openrouter`、`deepseek`、`zai`、`mistral`、`groq`、`cerebras`),它們本來就是
拿你設定的金鑰直呼該供應商的 API——這幾家只做 advise,不會改檔。

</details>

<details>
<summary><b>0.63.0 在困難車道怎麼排 Fable 5.2、Carbon、Opus 5.5 與 Sol？</b></summary>

<br/>

快照 `aa-v5.0.1-2026-11-13-v2`（AA Intelligence Index v5.0.1）在六條價值車道前段完整採用 `scripts/aa_rebaseline.py value` 鏈，未入選的計分列則依原本相對順序留在備援尾段：

- **`hard-judgment`：** Claude Fable 5.2 xhigh（62 分；需 Claude Code 2.1.321 以上）在 HLE（0.689）、Briefcase analytical Elo（1927）、CritPt（0.357）皆為整條鏈最高，後接 Fable 5.2 medium 與 low；第一個 Codex 列 GPT-6.1 Sol xhigh（第 9 順位）分別為 0.526、1691、0.317。
- **`hardest-coding`：** Gemini 4 Carbon（High）（60 分；Terminal-Bench 4.0 0.618，AA 跑一次指數約 $2,020）與 Carbon（Low）（54 分）排在價值前段最前，第 3 順位為 Claude Opus 5.5（high）（52 分；未驗證 Carbon 的主機首選）。Fable 5.2 xhigh（Terminal-Bench 0.616、SciCode 0.656，跑一次指數約 $11,742）排在十個價值列之後的第 11 順位備援首列，後接第 12 順位 GPT-6 Astra xhigh（約 $3,746）與第 13 順位 Opus 5.5 xhigh（約 $4,766）。
- **其餘重排價值車道：** GPT-6.1 Sol（xhigh）（52 分）領頭 `bulk-mechanical`，Claude Sonnet 5.5（xhigh）（50 分）領頭 `taste-final`，Gemini 4 Carbon（Medium）（58 分，其次 Opus 5.5 high）領頭 `ui-draft`，GPT-6 Astra（medium）（52 分）領頭 `long-context`；Astra xhigh（55 分）維持 `consult` 第一。Carbon 與 Hydrogen 均須通過 `omnilane resign` 主機傳輸驗證。各車道改前改後對照與完整量測數值見 [`docs/reports/aa-lane-rerank-2026-11-13.md`](docs/reports/aa-lane-rerank-2026-11-13.md) 與 [`docs/model-capabilities-2026-09.md`](docs/model-capabilities-2026-09.md)。

</details>

<details>
<summary><b>為什麼車道都不用 <code>max</code>？</b></summary>

<br/>

推理強度依任務選，不預設越高一定越好。2026-11-10 重排後，包括
`hardest-coding` 在內，沒有任何車道的鏈放 `max` 列：每條車道都以價值優先排序，
而 `max` 最貴、增益很小（Fable 5.2 的 max 是 65 分，xhigh 是 62 分）。要用
`max` 仍可用 `--effort max` 明確指定；顯式 `--model`／`--effort` 永遠覆蓋這些
車道路由預設。

</details>

<details>
<summary><b>車道首選的 CLI 沒裝會怎樣?</b></summary>

<br/>

派工會沿著候選鏈往下走,用你手上有的第一家。不花任何額度就能先看決策:

```bash
scripts/dispatch.sh --explain hardest-coding   # 逐候選解釋
scripts/dispatch.sh --list                     # 整張生效表
scripts/dispatch.sh --dry-run hardest-coding "…"   # 完整解析後的計畫,不呼叫模型
```

</details>

<details>
<summary><b>被派工的模型會不會亂改我的檔案?</b></summary>

<br/>

除非你明講要它改。派工預設是 `advise`，以各廠商的唯讀沙箱或原生工具權限
維持唯讀，並保留支援的網搜。一般修改使用 `--mode work` 與明確的 `--workdir`，
關閉代理工具網路，但保留模型連線。`--mode sysops` 是 Codex、Claude、Grok、Agy
各自獨立的完整權限政策，不是 work 的別名；只有任務明示允許超出 work 邊界的
操作，例如服務管理，才逐次選用，永遠不是車道預設值。
工作端也不能再往外派——深度守衛會用結束碼 86 拒絕巢狀派工,一道
指令不可能失控變成一整串 AI 燒你的額度。

</details>

<details>
<summary><b>派工被拒了，是哪一種拒絕？</b></summary>

<br/>

三個代碼，三種不同的修法。先跑 `omnilane doctor`——它的 `transport-overlay`
檢查會直接告訴你問題出在本機設定還是你的請求。

`missing-caller-context`——沒有身分送到閘門。真人加上
`OMNILANE_AA_OPERATOR_ASSERTED_HUMAN=1` 或 `--operator-asserted-human`。
模型通常什麼都不用做：dispatch 會從啟動它的 CLI 讀取身分。讀不到時跑
`omnilane whoami`，它會印出可以帶的 `--caller-context FILE`，或說明讀不到的確切原因
（缺 `--effort`、模型別名、查無評分列）。模型不得替自己主張真人豁免。

`runtime-mapping-unverified`——你的身分沒問題，但**目標**沒有已驗證的本機請求
選擇器。可能從未探測過，也可能探測失敗；`omnilane doctor` 與 `--json` 會以 `WARN`
逐列顯示代號、請求與實測模型／強度（有紀錄時）、失敗類別與原因、最後探測時間、
證據路徑（不印內容）及下一步。環境類失敗會列出
`omnilane resign --retry-failed --vendor VENDOR`；結論類不會自動重試，會提示核對原始
請求、工具參數及供應端模型對應。證據損壞時會指出位置，並說明從已知良好備份還原，
或明確執行探測、在新目錄建立證據的方式。因額度上限造成的拒絕，仍須等額度恢復。

`invalid-policy-input` 搭配 "transport contract evidence changed"——以上皆非。
是 overlay 本身載不起來，因此**所有廠商**都會被拒。常見成因是廠商 CLI 升級：
overlay 釘住每家的執行檔與 runner 腳本雜湊，而 Codex 與 Claude 的證據路徑內嵌
版本目錄，升級後是檔案消失而非雜湊改變。帶標籤的證據只降級自己那一家；
未標籤的證據（例如探測清單）仍會關閉整個閘門。doctor 會指名檔案與廠商，
來源已核准時 `omnilane resign` 會以零請求重新釘住（接著由派工逐條確認），重簽流程寫在派工技能裡。

`target-above-effective-ceiling`——沒有東西壞掉，只是目標的分數高於呼叫端。
`required_caller_effort` 會寫出呼叫端這個對話需要的推理強度；標有 `caller_degraded`
的呼叫端，是由沒有記錄推理強度的工具啟動的（Codex 的心跳自動化就是這樣），
會以該模型的最低檔計算。

</details>

<details>
<summary><b>映射上的證據等級是什麼意思？</b></summary>

<br/>

它說明這次探測把「誰回答的」釘到多緊。它**不影響**你能不能派工。

`billed-model`——供應商自己說出它計費的模型。claude 放在 `modelUsage`；
grok 在 `--output-format json` 下也一樣。這是供應商開的收據。

`client-echo`——CLI 記下自己送出的模型，而且那筆紀錄與你的請求相符。
codex 記在 session rollout，agy 寫進 `cli.log`。這是 CLI 自己抄的訂單，
不是收據：它證明請求照原樣送出去了，不能證明是誰接的。

`selector-only`——CLI 收下選擇器，其餘不表態。v0.42.6 之前探測的每一條映射
都是這一級。它照樣能派工，只是三級裡最弱的一級；`omnilane doctor` 會點名
哪幾家值得重探。

三者都不能證明上游供應商身分，也都不會讓任何車道被拒。等級是從探測產出的
東西推導出來的，不是按廠商指定，所以哪支 CLI 開始回報計費模型，下一次重探
就會自動升級，omnilane 不用改。

</details>

## 📊 預設值與資料來源

0.63.5 核准的快照為 `aa-v5.0.1-2026-11-19-v2`（88 列實測、22 列衍生分數、68 個別名、3 列比較資料）。[核准依據](docs/reports/aa-rebaseline-2026-11-19-v2.md) · [隨附車道設定](routing.yaml)。

0.63.0 的歷史基準：

預設車道配置依據 Artificial Analysis Intelligence Index v5.0.1 快照
`aa-v5.0.1-2026-11-13-v2`（操作者 2026-11-14 核准），由 2026-11-10 的 85 個 AA
模型頁加上 2026-11-13 的 4 個 Gemini 4 Hydrogen 模型頁合併而成（75 列實測計分，另
23 列只限明確指定的衍生上限不進車道）；六條價值車道前段依這些分數與各車道自己的量測採用
`aa_rebaseline.py value` 鏈，v5.0.1 不再計分的列直接拿掉，不沿用舊分數
（[重定基準報告](docs/reports/aa-rebaseline-2026-11-13-v2.md) ·
[全車道重排報告](docs/reports/aa-lane-rerank-2026-11-13.md)）。這些是意見不是定律——
設定選單和 `routing.local.yaml` 就是讓你不同意用的。完整工作筆記(含各評測的
但書)見 [`docs/model-capabilities-2026-09.md`](docs/model-capabilities-2026-09.md)。

## ⚠️ 已知限制

- **Antigravity 的 print 模式工具呼叫在現行 CLI 版本不穩定**(可能被拒或
  回無效引數)。long-context 車道的設計本來就是「把內容貼進任務」的長文
  整合,不受影響;要*讀取 repo* 的諮詢請用 claude/codex 候選。
- **Grok 推理強度：**明確指定的 `low`、`medium`、`high`、`xhigh` 會透過 `--reasoning-effort` 傳給 CLI；`-` 使用 CLI 預設值。請求的組合仍須有完全相符的評分與本機傳輸驗證。

- **非 Git 的 Codex work 仍受支援。** 部分 Codex CLI 版本可能在 Git worktree
  外卡住，因此上面的自動保險絲會限制這個情境並清掉受監工的程序群組。Omnilane
  不會自動執行 `git init`，也不要求使用者建立 repo。

## ⬆️ 升級注意：舊版本啟動的工作

`jobs close` 與 `jobs cancel` 必須先確認程序啟動時間符合 `pid.start` 或 `inbox.holder.pid.start`，才會傳送訊號。Linux 的紀錄另含開機識別碼與 `/proc` 的啟動刻度，並以這兩項為準，因為系統時鐘校正後 `ps` 顯示的秒數可能不同。舊版本的工作沒有這些檔案：PID 仍在使用時，兩個指令不傳訊號並回傳 1。用 `ps -o lstart=,command= -p PID` 核對；確認確實是該工作程序後，才由你手動用 `kill -USR1 PID` 關閉，或用 `kill -TERM PID` 取消。若是其他程序，保留它；原工作已消失時，可手動把工作目錄移到垃圾桶。PID 已不存在時沿用原行為；舊工作的 `status`、`wait`、`rm` 仍依 `kill -0` 判斷。升級後新啟動的工作不受影響。

上述操作與 `jobs wait`、`jobs rm`、`dispatch` 需要可用的 `ps`。macOS 沙箱可能禁止 `/bin/ps`，因此會拒絕執行，派工即使有 `--caller-context` 也不會啟動；已有結束碼或已記錄 PID 經 `kill -0` 確認不存在時，仍可回答。請在一般終端機執行，或依你的權限機制核准沙箱外執行；不能讀取 PID 不代表程序已死。

若啟動時間檔無效且 PID 存在，`status` 顯示 `unknown (invalid start time file)`，`wait`、`cancel`、`close`、`rm` 都拒絕操作；先用上述 `ps` 指令核對。若活著的 PID 啟動時間與紀錄不同，視為其他程序：`status` 顯示 `dead (worker gone, no exit recorded)`，`cancel` 顯示 `not running`，不干擾該程序，並在標準錯誤提供比對指令。在 Linux 上，沒有啟動刻度的紀錄若差一秒，無法確定是不是同一個程序：`status` 顯示 `unknown (start time one second off)`，`wait`、`cancel`、`close`、`rm` 都拒絕操作。

## 🌱 狀態

omnilane 現有十三個派工 vendor——四個框架原生(codex、claude、grok、gemini)、
三個聚合/溢流 CLI(kimi、qwen、opencode),加上六個免 CLI 的 OpenAI-compatible
直連 API vendor(openrouter、deepseek、zai、mistral、groq、cerebras)——全部走
統一 runner 契約並附 contract 測試,另有 Claude Code `SessionStart` 自動提醒與
MCP stdio server 介面(`omnilane mcp`)。直連 API 與聚合 runner 皆以假
執行檔做過契約測試;歡迎回報真實模型使用經驗。Grok/Antigravity 指令殼行為
仍可能隨 CLI 版本變動。歡迎回報 issue 與 PR。

專案文件：[貢獻指南](CONTRIBUTING.md) · [安全政策](SECURITY.md) ·
[變更紀錄](CHANGELOG.md)

macOS 從 SSH 重簽時，會先試探一個可用選項，再判定工作階段是否無法探測。詳見[非 Aqua 工作階段與環境變數覆寫](docs/transport-overlay.md#non-aqua-probe-sessions)。
