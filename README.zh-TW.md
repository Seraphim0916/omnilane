<div align="center">

# omnilane

<img src="docs/hero.zh-TW.png" alt="omnilane 把每個子任務派給 Claude Code、Codex、Grok、Antigravity 中最擅長的模型" width="820"/>

[![ci](https://github.com/Seraphim0916/omnilane/actions/workflows/ci.yml/badge.svg)](https://github.com/Seraphim0916/omnilane/actions/workflows/ci.yml)
[![license](https://img.shields.io/github/license/Seraphim0916/omnilane)](LICENSE)
[![version](https://img.shields.io/github/v/tag/Seraphim0916/omnilane?label=version)](https://github.com/Seraphim0916/omnilane/tags)

[English](README.md) · **繁體中文** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

</div>

## omnilane 是什麼？

omnilane 讓 Claude Code、Codex、Grok Build 或 Antigravity 依工作類型，把任務交給通道指定的模型。它適合想用同一套指令整合既有模型訂閱或支援的 API，並明確掌握權限、查看結果的人與 AI 助理。它透過本機路由表與已驗證的模型選擇參數，啟動相容的原生子代理或供應商 CLI，不需要另一個代管服務。

## 安裝與第一次執行

先安裝並登入至少一個支援的供應商 CLI（`codex`、`claude`、`grok` 或 `agy`），並備妥 Python 3.9+ 與 npm。請由你本人在能讀取登入狀態的桌面終端機執行以下整段；初始化會探測供應商並實際派工驗證，因此會使用供應商額度。任務文字可自行替換；第一個任務只讀取資料。

```bash
npm i -g omnilane &&
omnilane resign --init &&
omnilane doctor &&
env OMNILANE_AA_OPERATOR_ASSERTED_HUMAN=1 \
  omnilane route --mode advise --workdir "$PWD" consult "整理這個專案的用途，不要修改檔案"
```

初始化成功、doctor 顯示所需目標可用後，再繼續派工。`--init` 會建立第一份本機覆蓋檔（記錄 CLI 選擇參數實際對應哪個模型的驗證證據），完成驗證、記錄首次信任的簽署者，並先備份 `local.sh` 再登錄；已有覆蓋檔時會拒絕執行。面對 CLI 更新、runner 變更或探測引擎變更，`omnilane resign`（或每日排程作業）會在已核准的來源下重新釘住新工具，**不送出任何模型請求**；已驗證條目會以「待派工確認」狀態繼續派工，每次實際派工再依 CLI 回報的模型確認或拒絕該條目（見 `docs/transport-overlay.md` 的 "After a tool change"）。只有從未探測、已過期或已變更的條目才需要花費探測請求。若仍要重新驗證整家供應商，可執行 `omnilane resign --vendor VENDOR --full`。簽署者或安裝來源變更時仍須由你核准。初始化需要互動式終端機，不能核准已變更或不安全的簽署者；本機自簽 CLI 仍須另由真人檢查。

這個環境變數代表**你本人在終端機操作**。AI 助理必須使用自己的呼叫端身分，不能自行設定它或使用 `--operator-asserted-human`；設定方式見後方參考資料。不必安裝所有供應商：系統會略過不可用的候選，並繼續檢查呼叫端分數上限與本機驗證。 這個範例的環境變數只套用到該行指令。

## 日常使用

先用 `omnilane list` 查看目前生效的通道。初步盤點用 `triage`、重複性實作用 `bulk-mechanical`、困難程式問題用 `hardest-coding`、第二意見用 `hard-judgment`；完整通道表在參考資料中。通道是一串候選順序，不保證每個模型都已安裝，也不代表供應商呼叫失敗後會自動換家重試。

```bash
omnilane list
omnilane route --mode advise --workdir "$PWD" triage "檢查專案並列出主要風險"
omnilane route --mode work --workdir "$PWD" bulk-mechanical "修正 README.md 中已指出的錯字"
omnilane route --background --single-shot --mode work --workdir "$PWD" bulk-mechanical "執行測試並修正失敗項目"
omnilane jobs list
omnilane jobs wait JOB_ID --timeout 60
omnilane jobs result JOB_ID
```

把 `JOB_ID` 換成背景派工回傳的工作編號。`advise` 為唯讀；`work` 允許修改指定工作目錄並限制代理工具的網路存取，模型連線仍可使用。`jobs wait` 等待工作結束，`jobs result` 讀取回答；接受結果前，仍應檢查輸出、檔案變更及相關測試。助理自己的原生子代理採用另一套交接與完成回報流程，詳見參考資料。

## 遭到拒絕或重簽停止時

拒絕訊息現在先顯示 `omnilane: refused (...)`、白話原因與 `Next:`，接著保留原有 JSON。需要舊輸出格式的程式可設定 `OMNILANE_REFUSAL_JSON_ONLY=1`。先讀 `failed_gate`、`reason`、`next_command` 與 `eligible_lanes`；重簽摘要另有 `attention` 清單，逐一列出需要處理的供應商、原因及下一個指令。`installed: true` 表示已安裝通過驗證的變更，不代表每個項目都已可用。

下表的 `VENDOR`、`MODEL` 請換成診斷訊息中的名稱。`whoami` 必須單獨佔一個工具呼叫，不加管線、`&&` 或其他指令。

| 看到什麼 | 代表什麼 | 下一個指令 |
|---|---|---|
| `missing-caller-context` / `caller-identity` | 無法讀取啟動助理時指定的模型或推理強度。 | `omnilane whoami` |
| 呼叫端模型／強度沒有評分項目 | 一般通道路由需要完全相符的評分組合。支援的原生子代理可繼承呼叫端實際執行環境，但不算達成通道指定的模型目標。 | `omnilane native-context --vendor VENDOR --model MODEL --inherits-caller-runtime --workdir "$PWD"`，再依參考資料使用 `--inherit` 交接 |
| `target-above-effective-ceiling` | 目標超過呼叫端允許的分數；查看拒絕訊息列出的可用通道。 | `omnilane route --explain hardest-coding` |
| `runtime-mapping-unverified` 或 CLI 證據已變更 | 這台主機尚未驗證該選擇參數，或執行檔已更新。 | `omnilane resign --vendor VENDOR` |
| 結束碼 2：未設定覆蓋檔 | 首次設定尚未完成。 | `omnilane resign --init` — 由真人在互動式桌面終端機執行 |
| 結束碼 20：`needs-login-session` | CLI 尚未登入，或目前程序無法讀取桌面登入狀態；先在桌面終端機登入。 | `omnilane resign --vendor VENDOR` — 在該已登入的終端機執行 |
| 結束碼 20：`cli-not-installed` 或 `review-executable-source` | 缺少 CLI，或執行檔來源／簽章需要檢查；核准不能修復無效簽章。 | `omnilane doctor`，再依供應商專屬指引處理 |
| 結束碼 20：`provider-verification-incomplete` 或 `verification-needed` | 驗證未完成；先處理列出的 API、額度、網路或尚未探測項目。 | `omnilane resign --vendor VENDOR` |
| 環境失敗因冷卻期／重設時間暫緩 | 一般失敗項目可明確要求重試；無人值守的待重查項目仍受重試上限與重設時間約束。 | `omnilane resign --retry-failed --vendor VENDOR` — 先排除原因 |
| `deterministic-probe-failure`／模型或強度錯誤 | 請求與觀察結果不符；即使加上 `--retry-failed` 也不會自動重試。 | `omnilane doctor`，修正 CLI／供應商對應後再安排新驗證 |
| 結束碼 60：`partially-re-signed` | 通過的選擇參數已安裝；保留項目待重查，不能派工。需要處理的結束碼 20 優先。 | `omnilane resign --vendor VENDOR` — 待原因解除後執行 |
| 結束碼 20：`operator-or-login-needed`，或下一步包含 `--approve`、`--allow-shrink`、`--record-signers` 或信任／撤銷旗標 | 這是操作者決策，不是助理可自行核准的權限。 | `omnilane doctor` — 由真人檢查證據，再於終端機執行指定動作 |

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

## v0.63.4 新功能

- **升級後請執行 `omnilane resign`：**核准的評分政策快照已換成 `aa-v5.0.1-2026-11-18-v1`（新增 10 筆 `gpt-6.2-astra` 與 `gpt-6.2-sol` 實測列），派工前須更新主機傳輸證明（未變動的既有證明會自動沿用，新增的 10 筆 `codex` 列須完成探測）。
- **新增 GPT-6.2 Astra 與 GPT-6.2 Sol（0.63.4）：**`aa-v5.0.1-2026-11-18-v1` 收錄 OpenAI `gpt-6.2-astra` 實測分數 **62／62／60／57／46**（`max`／`xhigh`／`high`／`medium`／`low`，每百萬輸入／輸出 token 為 `$8/$40`）與 `gpt-6.2-sol` 實測分數 **57／56／55／53／41**（每百萬輸入／輸出 token 為 `$2/$10`；兩款皆拒絕 `none` 推理強度），並完整保留既有 GPT-6 與 GPT-6.1 型號列。
- **升級四條車道首選與 CI 強化（0.63.4）：**`hardest-coding`、`long-context` 與 `consult` 首選升為 `codex gpt-6.2-astra xhigh`（Gemini 4 Carbon High／Low 維持 `hardest-coding` 第 2、3 順位），`bulk-mechanical` 首選升為 `codex gpt-6.2-sol medium`（53 分、每題 3.1 分鐘、指數成本 `$405`），並將非 `max` 的 GPT-6.2 列補入 `hard-judgment`、`taste-final`、`ui-draft` 與 `fast-agentic` 備援鏈；CI 同步改為平行執行 Python 矩陣，並強制瀏覽器測試實際跑過才算通過（#202）。
- 升級：`npm i -g omnilane@0.63.4`。

## v0.63.3 新功能

- **升級後請執行 `omnilane resign`：**核准的評分政策快照已換成 `aa-v5.0.1-2026-11-17-v1`，派工前須更新主機傳輸證明。
- **AA 快照更新（0.63.3）：**Gemini 4 Argon Medium 新增實測分數 48（原始分數 47.60），取代原先的保守上限 50；Argon Low 僅限明確指定的上限同步改為 48。Carbon 與 Argon API 單價下調 50%，每百萬輸入／輸出 token 為 `$2/$10`；Hydrogen xhigh 補上 `mlcrOverall` 0.211。
- **更新兩條車道的順序（0.63.3）：**Argon Medium 排在 `ui-draft` 第 2 順位，並接在 `hardest-coding` Gemini 尾段的 Hydrogen High 後方。各車道首選不變，仍須通過主機傳輸證明及呼叫者分數上限檢查。
- 升級：`npm i -g omnilane@0.63.3`。

## v0.63.2 新功能

- **取消與逾時收尾會停掉替身輔助程序（0.63.2）：** 輔助程序在處理 TERM 時啟動替身，現在會在兩秒視窗內依該工作的專屬標記重新掃描，最後再補一次 KILL；KILL 必須在新掃描中看到相同的 PID 與啟動時間才會送出。`reaped` 計的是收尾期間看過的不同程序身分，`remaining` 是最後一次觀察。車道與政策都沒變，不需要重簽。
- **收尾中斷狀態（0.63.2）：** 監督程序收尾前會先記錄 `reaped=unknown remaining=unknown`；若收尾途中遭終止，狀態會保留 `unknown`，不會顯示過期數字，`unknown` 也不代表零。
- 升級：`npm i -g omnilane@0.63.2`。

## v0.63.1 新功能

- **Antigravity 桌面版身分來源標示（0.63.1）：** 在 Antigravity 桌面版對話裡呼叫時，仍由該對話最新一筆已存的型號列辨識；`omnilane whoami` 與派工輸出現在會標明「當輪綁定未驗證」。呼叫者情境檔會記錄 `identity_source` 區塊，並依對話分檔，不會蓋掉命令列的情境檔。車道與政策都沒變，不需要重簽。
- 升級：`npm i -g omnilane@0.63.1`。

## v0.63.0 新功能

- **只能明確指定的型號（0.63.0）：** `--vendor gemini --model gemini-pro-orchestrator-g1-pro` 的派工代理分數為 **54 = max(Argon high 50, Hydrogen xhigh 54)**，不是 AA 實測。沒分數的低強度列取同廠商、同型號較高強度中最低的計分列當上限（Argon medium/low：50）。兩類都不進車道或效益排序，真人豁免也需要主機傳輸證明。快照 `aa-v5.0.1-2026-11-13-v2` 有 75 列實測與 23 列衍生分數。見[設計與限制](docs/reports/aa-orchestrator-2026-11-13.md)。
- **全車道依 AA v5.0.1 重排（0.63.0）：** 六條價值車道（`hardest-coding`、`bulk-mechanical`、`hard-judgment`、`taste-final`、`ui-draft`、`long-context`）前段完整採用 `scripts/aa_rebaseline.py value` 輸出，備援尾段保留未入選計分列原本的相對順序；**`bulk-mechanical` 首選由 GPT-6.1 Sol（medium）改為 GPT-6.1 Sol（xhigh）**，`coding-overflow` 移除未計分的 Kimi／Qwen／OpenCode，`fast-agentic` 因尚未公布首字延遲維持原順序。見[全車道重排報告](docs/reports/aa-lane-rerank-2026-11-13.md)。
- **辨識 Antigravity 桌面版呼叫端：** 在 Antigravity 桌面版對話裡，`omnilane whoami` 與 `native-context` 會從該對話的本機資料庫讀出呼叫端的 Gemini 型號（harness `antigravity-desktop`），委派不必再靠自行宣告。只接受有實測分數、可授權的 Gemini 列；非 Gemini 型號一律拒絕，身分可信度與 Codex 的對話串代號相同，屬主機自述。工具呼叫裡只放 `omnilane` 這一條指令。解析有長度上限，錯誤訊息不回顯不可信的欄位內容。見 [`docs/native-executor.md`](docs/native-executor.md)。
- **升級後，每台主機先執行一次 `omnilane resign`。** 評分快照換成 `aa-v5.0.1-2026-11-13-v2`；75 列實測分數與執行器都沒變，既有選擇參數證據可沿用。Orchestrator 與低強度上限選擇參數是新項目，本機證明前（`omnilane resign --vendor gemini`）一律拒絕，真人豁免也一樣。
- 重簽探測保留 `USER`／`LOGNAME`，修正 Claude Code 2.1.323 以後在探測環境誤判未登入的問題。
- 升級：`npm i -g omnilane@0.63.0`。

## 📜 版本歷程

## v0.62.0 新功能

- **升級後，每台主機先執行一次 `omnilane resign`。** 評分快照換成 `aa-v5.0.1-2026-11-13-v1`；未變更的選擇參數證據可沿用，但新增的 Gemini 4 Carbon、Gemini 4 Hydrogen 選擇參數與改過的兩支執行器（`run-openai-compat.sh`、`run-vote.sh`）需要重新取得主機證明；有 Google AI Ultra 的主機請執行 `omnilane resign --vendor gemini`。結束碼 **60** 表示通過項目已安裝，其他項目待重查。
- **Gemini 4 Carbon**（high 60、medium 58、low 54；Antigravity 的 Google AI Ultra）列入計分：high、low 依序領頭 `hardest-coding`，medium 領頭 `ui-draft`。**Gemini 4 Hydrogen**（xhigh 54、high 51、medium 41、low 27）列入計分；在每條含 Argon 的車道，Hydrogen high 排在 Argon high 正後方。兩者沒有傳輸證明都不會派出，真人豁免也一樣；在那之前車道會跳過它們，沒指定 `--model` 的 `--vendor gemini` 也一樣：本機沒有證明、或分數超過呼叫端上限的同家列會跳過（每跳一列在 stderr 印一行），改查車道裡下一個 Gemini 列，所以 `hardest-coding`、`ui-draft` 會選到 Argon high，不再被拒。鎖定廠商不會跨到別家；明確指定 `--model` 而沒有證明時仍會被拒。
- **三層無損任務傳送。** 純 API 供應商送出完整任務，供應商回報超出上下文長度時以結束碼 2 加一行說明結束；可讀檔的工人超過位元組上限時，改收經驗證的工作目錄檔案指標；其他目標在建立工作、對話串或目標狀態之前就拒絕。詳見 `docs/task-transport.md`。
- 安裝程式只寫入簡短的路由區塊，已有標記區塊時就地取代；`--dry-run` 維持唯讀。
- Codex 的 `upstream_eof`／`upstream_error` 連線中斷與任務失敗分開分類（結束碼 75），不會自動續跑。收據會印出該工作專用的 `omnilane jobs resume ID` 指令，沿用原本的工作階段、路由與模式繼續。
- 升級：`npm i -g omnilane@0.62.0`。

## v0.61.0 新功能

- **升級後，每台主機先執行一次 `omnilane resign`。** 未變更的選擇參數證據可沿用，新增或變更項目需要驗證。結束碼 **60** 表示通過項目已安裝，其他項目待重查；用 `omnilane doctor` 查看，排除原因後再重試。
- 已核准的 AA Intelligence Index **v5.0.1** 快照加入 **Claude Fable 5.2**（需要 Claude Code **2.1.321+**），並讓它成為 `hardest-coding`、`hard-judgment` 首選；`long-context` 首選改為 GPT-6 Astra medium。明確指定的原生模型／強度也必須仍有評分；請從 `native-rows.json` 移除已撤回的組合，或使用支援的繼承子代理。
- 首次設定改用 `omnilane resign --init`。拒絕訊息用白話說明下一步，結束碼 20 提供各供應商的 `attention` 指引，doctor／overlay-health 顯示沿用與新增／尚未探測項目數量。
- 部分供應商驗證失敗時，重簽仍保留通過項目的可用性；無人值守的待重查有重試上限，遵守重設時間，模型不符則視為確定失敗。整批未登入時，第一個探測失敗就停止，不重複相同登入失敗。
- 升級：`npm i -g omnilane@0.61.0`。

## v0.60.1 新功能

- 這一版不需要執行 `omnilane resign`：AA 快照、政策檔與車道都沒變。SKILL.md 有改（說明如何在 Claude Code 背景執行 `jobs wait`），請重新部署技能到每個執行面。
- 提示截斷不再切斷 UTF-8 字元：頭尾兩個切點都移到字元邊界，大型中文任務仍是合法的 UTF-8。截斷標記改列出 `original`、`cap`、`dropped` 位元組數，截斷時 stderr 會出警告。上限不變。
- `jobs wait --json` 會說明 wait 沒有 JSON 模式並列出支援的寫法；等待程序被 SIGTERM、SIGHUP、SIGINT 中斷時會說明是等待被中斷、工作仍在執行。結束碼不變。
- `jobs close` 等待結束回執改用單調時鐘計時，系統時鐘跳動不會讓等待提早結束或拉長。
- origin 政策讀取明確自己管理檔案描述子：只關閉一次，關閉錯誤不會蓋掉原本的失敗。
- 升級：`npm i -g omnilane@0.60.1`。

## v0.60.0 新功能

- 這一版本身不需要執行 `omnilane resign`：AA 快照與車道都沒變。請重新部署技能，讓每個執行面讀到新的 SKILL.md。
- `jobs cancel` 與整件工作的 `--job-timeout` 也會收掉離開程序群組的工作程序（例如經 `setsid` 啟動的），以環境變數 `OMNILANE_JOB_TOKEN` 逐項比對；`jobs --json status` 會回報 `leftovers`。在工作內啟動的派工不再帶著該工作的標記。
- 所有 JSON 讀取都以明確檢查拒絕超過 256 層的巢狀，Python 3.9 到 3.14 的結果一致；`aa_retry` 遇到過深輸入不再當掉。
- Runner 修正：單次呼叫的監看程序只有在看到子程序超過期限仍在跑時才回 142，否則保留子程序自己的結束碼；Gemini（agy）呼叫受 `--timeout` 限制；Grok 遇到結束碼 125 不再重試。
- SKILL.md 說明查看車道候選時以本機覆寫為準。CI 釘住 ShellCheck 0.11.0，並測 Python 3.9、3.12、3.14。
- 升級：`npm i -g omnilane@0.60.0`。

## v0.59.0 新功能

- 升級後，每台主機都要執行 `omnilane resign`，因為 AA 快照已換版。
- AA 快照 `aa-v4.3.2-2026-10-28-v1` 新增 Antigravity 代管的 Claude Opus／Sonnet 5.5 六組評分設定，合計 136 筆。既有分數與車道不變；新增設定仍須通過各主機的探測。
- 工作在傳送訊號前核對程序身分與群組，拒絕不安全的取消；`ps` 被擋時回報狀態未知。缺少新版監督資料的舊工作無法用此方式取消。即時關閉在期限內等待，並修正完成／移除競態與結束碼檔案寫入。
- 工人禁止巢狀派工、保留原始 `task.txt`，並清理有追蹤的提示副本。Codex 寫入模式使用工作目錄內的獨立暫存目錄，可選用經驗證的供應者標頭；另修正即時收件匣與 Bash 3.2 失敗結束碼。
- `goal status` 在完成通知送達後仍能讀取完成時間與結果尾段；已消費紀錄保留 14 天，不再只留最新 200 筆。
- 加速長文字 JSON 跳脫並保留語系相關輸出；另修正 Python 3.9／3.10 主機設定解析、重試診斷、自行執行統計、完成紀錄格式檢查與重簽登入錯誤判定，詳見 CHANGELOG。
- 來源核准保留帶註記的簽署識別碼，整個團隊的核准提示明說涵蓋範圍；原生工作讀取結果時不再持鎖列印。
- 升級：`npm i -g omnilane@0.59.0`。

## v0.58.0 新功能

- 升級後，每台主機都必須執行 `omnilane resign`，因為 AA 快照已換版。
- AA 快照 `aa-v4.3.2-2026-10-27-v1` 新增 GPT-6.1 Terra 的六個推理檔位評分，評分列合計 130 筆。Terra 加入部分車道的備選順序；既有分數與各車道首選維持不變。
- 修正派工拒絕訊息、Codex 即時工作階段、主控身分讀取、結果正規化，以及狀態檔與 overlay 檔解析的多項問題；清單見 CHANGELOG。
- 升級：`npm i -g omnilane@0.58.0`。

## v0.57.0 新功能

- 升級後，每台主機都要在終端機跑一次 `omnilane native-context --install`；從 0.56.0 升級的主機，因為 AA 快照換版，還要在圖形終端機跑一次 `omnilane resign`。
- `omnilane native-context --install` 會記下各執行環境自己設定的起始模型；派工讀不到呼叫端身分時（例如 Codex 唯讀沙箱），不用加任何旗標就能退回繼承式工人。
- 只因讀不到呼叫端身分而被拒的車道派工，只要 `--native-context` 檔寫明呼叫端模型，就會退回 `--inherit` 交接；不會猜測身分。
- 每次車道拒絕都會印一行 `omnilane refusal:` 摘要，並把證據存到 `$OMNILANE_HOME/refusals/`。
- `omnilane self-exec record` 與 `omnilane stats self-exec` 記錄並統計主控在拒絕之後自己做的工作。
- `codex/gpt-5-4-mini` 回到評分表（沒有車道使用）；`routing.yaml` 沒有改。
- `omnilane resign` 在啟用 advisor 工具時，不再把正常的 Claude 選擇器誤報成 `model-mismatch`，也會保留被擱置廠商的失敗探測輸出。
- 升級：`npm i -g omnilane@0.57.0`。

## v0.56.0 新功能

- 從 0.55.0 升級後，請在圖形終端機跑一次 `omnilane resign --vendor gemini`，因為 `run-gemini.sh` 已更新。
- Gemini 任務不再被靜默截斷：macOS 與其他非 Linux 平台超過 180,000 位元組、Linux 超過 130,000 位元組時，會在啟動 agy 前以 rc=2 明確失敗，`task.txt` 保留完整輸入。
- 配額預檢會在最新的 Codex 每週用量達到預設 90% 門檻時，替符合條件的車道派工改道，明確指定的目標與既有對話續接則維持原路由。
- 未知模型名稱會列出已登錄的別名，並提示執行 `omnilane list`。
- 即時對話的單次呼叫逾時，只有在所有回合都已完成、最後輸出可用，且沒有待處理輸入、後續活動或轉送失敗時，才會改判成功。
- Grok 4.6 從路由退役，Gemini 3.6/3.7 Flash 選項從 configure 移除。
- 修正即時對話的關閉期限處理，讓關閉期限測試可在乾淨的工作副本中單獨執行。
- Gemini 的 advise 模式現在可以讀取派工目錄以外的檔案，私密的憑證與工作階段路徑除外。
- 升級：`npm i -g omnilane@0.56.0`。

## v0.55.0 新功能

- 從 0.54.0 升級要在圖形終端機跑一次 `omnilane resign`（AA 快照換版）。
- Gemini 4 Argon（High）加入評分表與車道，排在 Gemini 3.8 Flash 前；只用 Antigravity 的主機會先用到，既有預設與其他模型順序保持不變。
- AA 快照 `aa-v4.3.2-2026-10-14-v1` 已於 2026-10-18 獲操作者核准，各主機仍需各自取得傳輸驗證。
- 修正背景工作逾時回條與程序退出的競態；`which-bin` 維持唯讀，不寫入 Python 位元組碼快取。
- 升級：`npm i -g omnilane@0.55.0`。

## v0.54.0 新功能

- 之後評分表換新快照時，請求參數與執行檔身分沒變的列會自動沿用舊的驗證；只有新增或有變的列需要 `omnilane resign`。這版沿用 0.53.0 的評分表快照。
- API 錯誤、逾時、登入、額度或連線等環境原因造成的探測失敗，可用 `omnilane resign --vendor VENDOR` 重試。非互動執行會對每個失敗列等候 20 小時；互動執行或加上 `--retry-failed` 可立即重試，不會因此核准簽署者變更。已確認的模型或強度不符不會自動重試。
- 派工被擋時，訊息會指出廠商與設定列，附上下一步的完整指令，並說明是否需要圖形終端機。
- `omnilane doctor` 與 `omnilane doctor --json` 逐列列出未驗證設定的請求與觀察身分、失敗原因、探測時間、證據路徑及下一步；證據損壞時也會說明如何還原備份或重新探測。
- `omnilane resign --daily` 把失敗的非零退出碼與執行中斷留在本機私有狀態，由 `omnilane doctor` 顯示，不依賴 Telegram，也不會自動安裝排程。
- 升級：`npm i -g omnilane@0.54.0`。從 0.53.0 升級不用重簽；從更早的版本升級，仍要在圖形終端機跑一次 `omnilane resign`。

## v0.53.0 新功能

- 升級後每台主機在圖形終端機跑一次 `omnilane resign`：評分表快照換成 `aa-v4.3.2-2026-10-08-v1`，重簽前所有派工都會被擋，錯誤訊息為 `transport overlay snapshot mismatch`。
- Claude Haiku 5.5 新增五列評分：max 43、xhigh 41、high 38、medium 34、low 29；Claude Sonnet 5.5（low）以 36 分回到表內，共有 120 列已評分設定。Haiku 的模型識別碼與強度已確認，但主機傳輸仍待探測。
- `taste-final` 首選改為 Claude Sonnet 5.5（xhigh，52 分）。Haiku 5.5 加入較低分數上限的編碼、批次、初篩與風格裁決候選；未提升為 `fast-agentic` 候選。
- `resign` 改用新的三位數加法驗證回應，不再要求逐字照抄；同時重簽的第二個程序以 50 結束；覆寫設定檔不存在或無法讀取時以 40 結束，不留下鎖定檔。
- 前景 Claude 與 Gemini 派工改為單次執行，答案完成後不再等常駐工作階段逾時而以 124 結束；背景派工保留常駐工作階段。
- `jobs close` 會等滿 11 秒；工人關閉期間再收到關閉訊號，不再被終止而以 158 結束。
- `jobs rm` 與 `jobs prune --apply` 把工作移到 `${OMNILANE_TRASH_DIR:-~/.Trash}` 下每次執行專屬的垃圾桶目錄，以 `manifest.tsv` 記錄工作識別碼與原路徑；永久刪除留給操作者決定。
- 升級：`npm i -g omnilane@0.53.0`，接著 `omnilane resign`。

## v0.52.0 新功能

- 升級後每台主機在圖形終端機跑一次 `omnilane resign`：評分表快照換成 `aa-v4.3.2-2026-10-02-v2`，runner 腳本也改了，重簽前派工會被拒。
- 這份快照撤下三列 `gpt-5.4-mini` 的 Codex 設定（Codex 在 ChatGPT 帳號下拒用），重新評分 GPT-6 Sol 與 Luna 共十二列；`fast-agentic` 改成 GPT-6.1 Sol low 排在 GPT-6 Sol low 之前。
- 新增只限操作者設定的 `option.grok-macos-work: unconfined`，讓 macOS 上的單次 Grok 工作不經隔離執行。預設關閉，開啟後各處都會標示。
- `resign` 探測不到某家時，把它已驗證的對映保留並標 `pending_recheck`；主機設定壞掉時以 40 結束；錨定派工實際執行的那個執行檔。`doctor` 在派工解析到的執行檔與 overlay 釘的不同時回報失敗，並比對已安裝的技能檔與 checkout。
- 工作新增 `dead` 狀態；`jobs close` 最多等 11 秒；被閒置上限關掉的 live 工作保留結果；runner 的檔案一建立就是私有權限。
- CI 除了 Linux，也在 macOS 上跑行為檢查。
- 升級：`npm i -g omnilane@0.52.0`，接著 `omnilane resign`。

## v0.51.1 新功能

- 升級後每台主機跑一次 `omnilane resign`；先前漏測新模型的主機（例如經 ssh 重簽後的 Sonnet 5.5）只會補測那幾列。請在圖形終端機執行，才讀得到 Claude、Gemini、Grok 的登入。
- `resign` 把「這台主機從沒探測過的設定」視為漂移，即使執行檔沒變也一樣。`--check` 會列出這些設定並以 10 結束。測過但失敗的設定不重測；簽署者檢查、`--approve`、`--trust-adhoc` 不變。
- 安裝後仍有未探測的設定時會發出警告並列出名稱。
- 升級：`npm i -g omnilane@0.51.1`，接著 `omnilane resign`。

## v0.51.0 新功能

- **升級後每台機器都要跑一次 `omnilane resign`。** 政策檔快照換成
  `aa-v4.3.2-2026-09-30-v1`；舊的傳輸覆蓋檔不再載入，重簽前所有派工都會被拒絕。
- Claude Sonnet 5.5 與 GPT-6.1 Sol 已評分；依 2026-09-30 的 AA 資料，通道以性價比優先重新排序。
- Claude 呼叫端的身分改從它的工作階段紀錄讀取（目前的模型與強度；啟動旗標作為備援；
  `OMNILANE_AA_CLAUDE_TRANSCRIPT=0` 可關閉）。桌面版工作階段中途換過模型或強度，
  或用 `--model default` 啟動的排程工作，都能正確讀出。
- 主機宣告的原生列：`$OMNILANE_HOME/native-rows.json` 補上主機子代理工具能跑的
  模型／強度組合；`native-context --host-rows FILE`／`--no-host-rows`。
- 升級：`npm i -g omnilane@0.51.0`，接著 `omnilane resign`。

## v0.50.0 新功能

- **升級後每台機器都要跑一次 `omnilane resign`。** 政策檔快照換成
  `aa-v4.3.2-2026-09-27-v1`。
- 依 2026-09-27 的 AA 資料更新政策檔：所有分數不變，AA 重新量測了速度，通道都不動。
  GPT-6 Sol 與 Luna（medium）被 AA 在 2026-09-26 撤掉的速度數字，用新的
  `scripts/aa_rebaseline.py fill` 沿用舊值。
- GPT-6 Sol 與 Luna 已驗證：Codex 額度重置後，模型代號 `gpt-6-sol`、`gpt-6-luna`
  通過 `resign` 探測。
- 版號從 0.47 直接跳到 0.50，作為里程碑。
- 升級：`npm i -g omnilane@0.50.0`，接著 `omnilane resign`。

## v0.47.0 新功能

- **升級後每台機器都要跑一次 `omnilane resign`。** 政策檔快照換成
  `aa-v4.3.2-2026-09-23-v2`；overlay 重建之前，模型主控在每條通道都會被拒
  （`transport overlay snapshot mismatch`）。GPT-6 Sol 與 Luna 要等 `resign`
  能連到 Codex 才驗得到；在那之前，各條鏈會改派排在它們後面的那一列。
- **GPT-6 Sol 與 GPT-6 Luna 加入政策檔**（Sol 從最高 48 到低 34，Luna 從 37
  到 21），`omnilane configure` 選單加入兩者，另有別名 `GPT-6 Sol`、`GPT-6 Luna`。
- **每條通道改以性價比排序。** 對每個主控上限，鏈會給出品質接近該上限所能拿到
  的最好一列、而且最便宜的那一列。品質攸關的通道只在幾乎打平時才換便宜的；
  吞吐量通道的容許範圍較寬。所有鏈都不再放最高（max）等級。現在
  `hardest-coding` 由 Astra xhigh 領頭、`bulk-mechanical` 由 Opus 5.5 medium、
  `triage` 由 GPT-6 Luna high、`fast-agentic` 由 GPT-6 Sol high 領頭。
  `scripts/aa_rebaseline.py value` 可以看每條鏈背後的選擇。
- 升級：`npm i -g omnilane@0.47.0`，接著 `omnilane resign`。

## v0.46.0 新功能

- **升級後請跑一次 `omnilane resign`。** 政策檔快照換成 `aa-v4.3.2-2026-09-23-v1`，而傳輸覆蓋檔綁的是快照；覆蓋檔重建之前，模型身分的派工在每條車道都會被拒，訊息是 `transport overlay snapshot mismatch`。在 `resign` 於本機探測過 Opus 5.5 之前，車道會跳過 Opus 5.5 各列，由下一個候選服務。
- **Claude Opus 5.5 加入政策檔與車道**（AA v4.3.2：max 58、xhigh 56、high 54、medium 51、low 42），依各車道自己的量測排入。`hardest-coding` 與 `ui-draft` 由它的 xhigh 領先，`hard-judgment` 與 `taste-final` 由它的 max 領先，後面接它的 xhigh、high；max 進這兩條鏈是因為在那裡明顯勝過 xhigh，`hardest-coding` 上 max 沒有更高，所以不放。`consult` 的 Claude 格改用它的 xhigh，`live-search` 的 Claude 備援改用它的 medium。以 medium 執行的 Opus 5.5 主控上限是 51，搆不到鏈首那幾列。新增別名 `Opus 5.5`；`Opus` 仍指 Opus 5。數字都在 `docs/model-capabilities-2026-09.md`。
- **另外補上 7 個 AA 列的分數**（gpt-5.3-codex、gpt-5.5-instant、gemini-3.5-flash-lite、gpt-oss-120b、gpt-oss-20b），讓以這些模型執行的主控有上限可查；它們不進任何車道。
- 升級：`npm i -g omnilane@0.46.0`，接著 `omnilane resign`。

## v0.45.0 新功能

- **升級後請跑一次 `omnilane resign`。** 分數政策檔換了新快照，而傳輸覆蓋檔綁的是快照；覆蓋檔重建之前，模型身分的派工在每條車道都會被拒，訊息是 `transport overlay snapshot mismatch`。
- **分數改採 Artificial Analysis Intelligence Index v4.3.2。** v4.2 與 v4.3.2 是不同的量尺，各家落差也不一樣（Fable 5.1 max 57 → 53、Grok 4.6 high 51 → 44、Sol high 48 → 42），所以是整份重新計分，不是只加一列。上限跟著變：Fable 5.1 max、Fable 5.1 xhigh、Astra max 現在同為 53 分；以前在 `hard-judgment` 什麼都派不到的中階主控，現在派得到了。`scripts/aa_rebaseline.py` 會從存下來的 AA 抽取檔重建政策檔，下次指數改版重跑即可。
- **車道表是重寫，不是修補。** 每條車道先講明「這類工作該看哪些量測」，候選再依那些量測由強到弱排：`hardest-coding` 看高難度終端編碼（Terminal-Bench 4.0，頂尖模型還沒把它做滿的那個編碼評測），`hard-judgment` 看專家級推理與文件的分析品質評分，`taste-final` 看文件呈現品質評分，`fast-agentic` 看自動化正確率與每步耗時，`long-context` 看較難的那個長上下文評測，`ui-draft` 看圖像理解。有八條車道換了首選：`hardest-coding` 由 Astra（xhigh）領先，`bulk-mechanical` 與 `fast-agentic` 由 Astra（low）領先，`ui-draft` 由 Astra（high）領先，`taste-final` 由 Opus 5（max）領先，`long-context` 由 Opus 5（high）領先，`coding-overflow` 和 `live-search` 一樣由 Grok 4.7 領先。每條車道鏈同時沿著分數往下排，所以不論主控的上限在哪，它第一個派得到的就是它派得到的最好的。Fable max 與 Astra max 不在任何車道鏈裡：xhigh 與它們持平或更好，花費少得多。數字都在 `docs/model-capabilities-2026-09.md`。
- **Grok 服務的每條車道都加入 Grok 4.7**，排在 Grok 4.6 前面，4.6 留在後面：車道會跳過本機尚未驗證的候選，所以在 `resign` 探測過 4.7 之前仍由 4.6 服務。帶 `--vendor grok` 時不會往下找；在那之前請指定 `--model grok-4.6`。
- **修掉一個失效的備援。** `claude claude-sonnet-5 high` 在舊政策檔下永遠派不出去；現在探測通過後就能解析。
- 升級：`npm i -g omnilane@0.45.0`，接著 `omnilane resign`。要用 Grok 4.7，重簽時 `grok` CLI 必須是登入狀態。

## v0.44.0 新功能

- **你自己修補過的 CLI 也能無人值守重簽。** 如果本機有個步驟會在每次更新後修補某家 CLI、再用 adhoc 重新簽署，以前簽署者檢查會把每一次這種更新都擋下來等 `--approve`。現在對該家跑一次 `omnilane resign --trust-adhoc VENDOR`，同一個安裝目錄裡的 adhoc 新版就會跟同簽署者的更新一樣，走每日 `omnilane resign` 自動重簽。未簽章的執行檔、換了目錄的 adhoc、其他廠商，仍然會停下來等你。信任記在覆蓋檔上，之後任何一家重簽都會保留，而且是操作者動作，模型不會執行。四家都適用。
- **登入過期會叫你「先登入」，不再說「稍後重試」。** `Failed to authenticate`、`OAuth session expired`、`Invalid API key`、`Unauthorized`、`401` 現在都會把該家標成無法探測，被擋下來的訊息會叫你先登入。
- 升級：`npm i -g omnilane@0.44.0`。若是從 0.42.x 升上來，另外跑一次 `omnilane resign --record-signers`（見 0.43.0 說明）。

## v0.43.1 新功能

請裝這一版，不要裝 0.43.0。0.43.0 的 `build_overlay.py` 與 `probe.py` 在 Python 3.9 上一匯入就會出錯，導致該版本上首次安裝的覆蓋檔建立步驟與 `omnilane resign` 無法執行。其餘沒有變動，下面 0.43.0 的說明全部適用。升級：`npm i -g omnilane@0.43.1`，然後執行一次 `omnilane resign --record-signers`。

## v0.43.0 新功能

十天之內，0.42.x 有四次把所有模型呼叫者全部拒絕，每一次都是因為 omnilane 管不到的事實：啟動器改了名、runner 腳本改了卻沒重簽、四家廠商 CLI 在同一週各自更新、Codex 排程不記錄強度。每一件都變成「什麼都派不出去」。這一版把它們各自縮小成講得清楚的結果，最常見的那一種還會自己修好。

- **廠商 CLI 更新了？`omnilane resign`。** 它會找出哪裡變了、只重探那一家、檢查結果、換上去、用一筆真實派工確認，失敗就還原舊的覆蓋檔。只有新執行檔的簽署者相同、位置也相同時，才會**無人值守**地重簽；其他情況會停下來，印出你該執行的那一行 `--approve` 指令。先跑一次 `omnilane resign --record-signers`，再把 `omnilane resign` 排成每天執行，之後 CLI 更新就不再是你的事。已用一次真實的 Codex 自動升級（0.155.0 → 0.155.1）驗證：不需核准、映射全數保留、結束碼 0。
- **拒絕訊息會告訴模型該怎麼辦。** 每一筆被拒的派工都帶著 `failed_gate`、`reason`、`next_command`、`required_caller_effort`，以及 `eligible_lanes`（這個呼叫者現在*派得動*的通道）。
- **沒記錄強度改成縮小範圍，不再全拒。** Codex 心跳排程會被限制在它那個模型的最低分，而不是每條通道都拒。便宜的通道照常可用，貴的會說需要哪個強度。
- **助理自己的子代理。** `omnilane native-context` 會寫出以前得手寫的能力聲明檔；`omnilane route --inherit` 規劃一個「呼叫者分身」工人：不經外部 CLI、不看覆蓋檔、連呼叫者身分讀不到時也能用，而且老實標明*不是*該通道的目標模型。已在 Claude Code 與 Codex 桌面版完整跑通。
- **Codex：每次工具呼叫只下一條 omnilane 指令。** `omnilane whoami; echo $?` 讀不到身分，單獨的 `omnilane whoami` 讀得到。拒絕訊息現在會直接這樣提示。
- **doctor 看得到搬了家的 CLI**（新版裝在舊檔旁邊），完全沒有覆蓋檔時會警告並附上步驟。
- **技能檔與教學重寫。** 技能檔現在是模型照著走的五個步驟；這份 README 一步步帶你讓助理來開 omnilane。
- **限制。** 無人值守重簽靠的是 macOS 程式碼簽章；在 Linux 上，以及任何沒簽章或在本機改過的 CLI，每次更新都會要你 `--approve`。`--inherit` 還沒在 Grok Build 裡跑過，Antigravity 沒有提供子代理工具。完整細節見 [CHANGELOG](CHANGELOG.md)。
- **升級。** `npm i -g omnilane@0.43.0`，然後執行一次：`omnilane resign --record-signers`。

## v0.42.9 新功能

- **經啟動器帶起的 Codex 桌面版。** ChatGPT.app 若透過 codex-profile-switch 啟動 app-server，
  程序名稱是 `codex-modified`；0.42.8 只找名為 `codex` 的程序，會直接跳過它，該對話串的每一次派工
  都被拒為 `missing-caller-context`。現在認得這個名稱；同目錄的 `codex-code-mode-host` 仍不視為 CLI。
- **實機驗收。** 2026-09-13 在經啟動器帶起的 Codex 桌面版對話串執行 `whoami`，退出 0，
  讀出 `codex/gpt-5-6-sol-medium (score 46)`，來源是 `codex-modified` 程序。
  升級：`npm i -g omnilane@0.42.9`。

## v0.42.8 新功能

- **Codex 本輪身分。** `app-server` 一律忽略啟動參數的模型與強度預設值。
  其他 Codex 啟動保留明確的 `-m` / `--model` / `-c model=...` / `--config`；
  沒有指定模型（包括只指定 profile）時，改讀本輪記錄。TOML 模型覆寫需要 Python 3.11+。
- **證據不明就拒絕。** 本程序的現行環境與 Codex 直屬子程序的初始環境，必須有相同且符合 UUID 形狀的
  `CODEX_THREAD_ID`。記錄檔在 `$CODEX_HOME/sessions`（預設 `~/.codex`）底下找
  `rollout-*-<對話串>.jsonl`，對話串續用之後還會有 `rollout-*-<對話串>_<工作階段>.jsonl`；
  取最後寫入的那一份，`session_meta.id` 必須一致。最後一筆 `turn_context` 必須有模型、強度與回合 ID；
  後面若出現**同一個回合 ID** 的 `task_complete` / `turn_complete`（讀取別名）/ `turn_aborted`，
  就拒絕沿用過期身分，並在訊息裡寫出兩個回合 ID，以及那份記錄多久沒有被寫入。
- **Codex 沙箱拒絕。** 仍會先查詢祖先程序；若在 `CODEX_SANDBOX=seatbelt` 下查詢失敗，
  `whoami` 會說明程序查詢、寫入 `~/.omnilane` 與連網都必須把指令移到沙箱外重新執行。
- **隱私與相容。** 逐行讀取 JSONL，不把訊息內容放進診斷；`whoami` 會回報對話串與回合 ID。
  不從設定預設值、模型清單、封存或其他對話推斷。其他廠商、明確或繼承的身分、真人聲明
  的優先順序不變；`OMNILANE_AA_CALLER_FROM_PROCESS=0` 同時關閉兩條讀取路徑。
- **測試自己清環境。** 測試不再沿用派工工人帶進來的 `OMNILANE_AA_*`；在工人裡跑時，
  授權者身分與傳輸對照表的雜湊釘選會蓋掉各夾具自己的真人豁免，害 6 個測試失敗。
- **實機驗收。** 2026-09-12 在 Codex 桌面版實測：新開的對話串與續用的對話串（原始記錄檔
  前一天就停筆）各跑一次，`whoami` 與 `dispatch.sh --dry-run` 都退出 0，讀出
  `codex/gpt-6-astra-xhigh (score 54)`、`"allowed":true`，而且沒有建立任何工作。
  升級：`npm i -g omnilane@0.42.8`。

## v0.42.7 新功能

- **模型 session 派工不再需要身分檔。** 沒給 `--caller-context` 時，dispatch 會沿行程樹往上找到最近的廠商 CLI，讀它啟動時帶的模型與強度。以前不在 omnilane 目錄下的 session 會卡在 `missing-caller-context`，把問題丟回給操作者——2026-09-08 與 2026-09-10 就有三個 session 這樣停下來。
- **`omnilane whoami`** 會把這個身分印成 caller-context 檔，讀不到時說明確切原因（缺 `--effort`、模型別名、claude 那個強度只剩 non-reasoning 列），絕不猜。
- **比手寫的檔案更難作假。** 閘門只檢查身分檔的格式，不核對它和實際在跑的模型是否一致。啟動旗標是 harness 設的，模型改不了，而且每個 session 各算各的：同一個模型分別開 `high` 和 `max`，上限就是 52 和 54。
- **明確指定仍然優先。** `--caller-context` 檔、worker 繼承的環境、`--operator-asserted-human` 都優先於自動讀取。`OMNILANE_AA_CALLER_FROM_PROCESS=0` 可以恢復「只認檔案」的規則。
- **被拒時會告訴你出路。** `missing-caller-context` 和重試被拒的訊息都改成指向 `omnilane whoami`，不再只給模型兩條走不通的路。
- **`omnilane --version` 恢復正確。** 0.42.6 發版時漏改了 `VERSION`，會回報 0.42.5。
- **升級。** npm 發布後執行 `npm i -g omnilane@0.42.7`。既有的 repo symlink 安裝更新檢出後確認 `omnilane --version` 即可，不需重跑安裝。

## v0.42.6 新功能

- **「已驗證」現在會說明是怎麼驗的。** 每條 overlay 映射帶一個 `evidence_tier`：`billed-model` 是供應商自己說出計費的模型（claude、grok），`client-echo` 是 CLI 記下自己送出的模型（codex、agy），`selector-only` 是 CLI 收下選擇器、其餘不表態。白話說：`client-echo` 是 CLI 自己抄的訂單，`billed-model` 是供應商開的收據。
- **只回報，不擋人。** 派工照舊只看 `runtime_verified`，等級低不會讓原本跑得動的車道被拒。已有測試確認三種等級下每個判定都不變。
- **等級跟著證據走，不跟著廠商走。** 本次發布之前的探測會重判為 `selector-only`；哪天某支 CLI 開始回報計費模型，不改程式就自動升級。
- **`omnilane doctor` 顯示分佈**，並點名哪幾家值得重探。
- **overlay 錨定的是真正在跑的執行檔。** 過去路徑寫死在 `build_overlay.py` 裡，會無聲地錨到沒在用的版本——線上 overlay 雜湊的是 claude `2.1.263`，但每次派工跑的都是 `2.1.266`。現在改用 runner 實際解析到的執行檔。
- **抓到三條已死的車道。** `gpt-5.4-mini` 在 2026-09-07 探測還會過，現在回 HTTP 400——「ChatGPT 帳號使用 Codex 時不支援此模型」。簽好的 overlay 永遠不會發現某條車道在上游死掉，重探才會。那三條移進 `unproven[]` 並附上原因，映射剩 46 條。 現行快照 `aa-v4.3.2-2026-10-02-v2` 已把這三列移到不具權限的 `unknown_configs`，並移除設定選單別名與探測候選。其他分數和順序不變（計分列 117 -> 114，Codex 57 -> 54）。快照 ID 已改變，每台主機都必須執行 `omnilane resign`；詳見 `docs/reports/aa-rebaseline-2026-10-02-v2.md`。
- **升級。** npm 發布後執行 `npm i -g omnilane@0.42.6`。既有的 repo symlink 安裝更新檢出後確認 `omnilane --version` 即可，不需重跑安裝。

## v0.42.5 新功能

- **升級一支 CLI 不再擋掉所有廠商。** overlay 的證據項目可帶 `vendor` 標籤；帶標籤的項目雜湊漂移或檔案消失時，只讓該廠商降級為 `unknown-target-runtime`。未標籤的證據維持全域 fail-closed。
- **`omnilane doctor` 會載入 overlay。** 新增 `transport-overlay` 檢查，失敗時指名是哪個檔案、哪一家廠商，成功時回報各廠商的已驗證映射數——先前 doctor 全綠可以和「閘門拒絕所有派工」同時成立。
- **探測會記錄判定。** `probe.py` 以計費的 `modelUsage` 判斷 Claude 回應，並在 CLI 靜默改用預設強度時判為失敗。`build_overlay.py` 拒簽未通過的探測，改記進 overlay 的 `unproven[]`，不再無聲丟棄。
- **重建工具納入版控。** `build_overlay.py` 與 `probe.py` 移入 `scripts/lib/`，並接受 `--root`。
- **升級。** npm 發布後執行 `npm i -g omnilane@0.42.5`。既有的 repo symlink 安裝更新檢出後確認 `omnilane --version` 即可，不需重跑安裝。

## v0.42.4 新功能

- **快速上手現在真的跑得起來。** `omnilane route` 必須知道「是誰在問」,但 60 秒上手漏了這件事,新安裝照抄會直接吃到 `missing-caller-context` 且沒有任何指引。現在會先用 `OMNILANE_AA_OPERATOR_ASSERTED_HUMAN=1` 表明操作者身分,並說明模型主控該改用什麼。
- **指令參考。** `dispatch.sh` 的用法摘要補上 `[--caller-context FILE | --operator-asserted-human]`。

## v0.42.3 新功能

- **純文件更新。** 路由、評分、閘門與執行器行為皆未變更。
- **`--caller-context` 進入快速參考。** 派工指令簽名現在明列這個參數，並說明模型主控未帶時會在建立工作前被 `missing-caller-context` 拒絕。
- **完整的 caller-context 範例。** 凍結 exact-AA 下行閘章節補上可直接複製的 JSON 範例，並要求在第一次派工前就建好，而非被拒絕後才補。
- **自己查強度，不要猜。** 當執行環境只給模型名稱而沒有強度時，走自己的祖先行程鏈讀出確切旗標；要比對整條鏈，不要抓主機上第一個同名行程。宣告最低分設定是查不到時的退路，不是第一步，因為過低的上限會靜默關掉車道。
- **兩個拒絕碼，兩種修法。** `missing-caller-context` 是沒有提供檔案；`runtime-mapping-unverified` 是目標缺少已驗證的本機選擇器，須以有真實證據支撐的 `--transport-overlay` 條目修正，絕不可透過修改凍結登錄檔解決。
- **升級。** npm 發布後執行 `npm i -g omnilane@0.42.3`。既有的 repo 符號連結安裝可更新檢出並確認 `omnilane --version`，不需重跑安裝。

## v0.42.2 新功能

- **Grok 強度確實傳入 CLI。** 明示的 `low`、`medium`、`high`、`xhigh` 透過 `--reasoning-effort` 傳遞；Grok 4.6 預設路由指定 `high`。
- **本機映射以證據驗證。** 主機本機覆寫檔證明精確 CLI 選擇器契約，不調整固定 AA 分數或核准的登錄表 SHA。缺少或錯誤映射仍拒絕派工；即時 ACP 的明示強度在驗證完成前仍封鎖。
- **升級。** npm 發布後執行 `npm i -g omnilane@0.42.2`。既有 repo-symlink 安裝更新 checkout 並確認 `omnilane --version`，不需重跑安裝。

## v0.42.1 新功能

- **修復 CI 測試資料。** 完整 Python discovery 現在會讓舊 routing 與 Grok readiness 測試明示 synthetic-human caller；production 的缺少身分拒絕、核准 registry SHA、向下分數閘、重試 lineage 與 skip 斷言都維持不變。
- **可攜式 lineage 證據。** encoded-effort Gemini spy 改用可攜式 Python 解譯器選擇，並驗證精確的 `--model gemini-3.8-flash-high` 參數組。AA 涵蓋仍是 78 個 scored target、1 個 scored reference-only 項目與 10 個 unknown configuration。
- **修補版升級。** npm 上架後可執行 `npm i -g omnilane@0.42.1`。既有 repo-symlink 安裝只要更新 checkout 並執行 `omnilane --version`；除非刻意重新接線，否則不要重跑 `./install.sh`。GitHub release 與 npm 上架仍是兩件事。

## v0.42.0 新功能

- **原生優先執行。** 路由與執行已拆開：`--executor auto` 只在主機提供精確且相容的能力內容時使用呼叫端擁有的原生代理，否則維持同一組供應商／模型／努力程度走 CLI。原生 handoff 只是待辦工作，不代表任務完成；呼叫端仍須實際執行並另行寫入已驗證結果。
- **凍結的 exact-AA 向下派工。** 內附的 AA v4.2 政策會在每次供應商嘗試前，以目前 caller 與繼承上限進行閘控，產生精確子 caller 內容，並在重試時重新驗證，不繼承模型先前取得的人類豁免。78 個評分配置是政策輸入，不代表 78 個配置都能實際執行。
- **明示原生重用。** 重用既有 Codex 代理需要呼叫端已觀察到閒置、同意保留內容，且 runtime 身分完全相符；新代理容量耗盡時不會偷偷改成重用。完成紀錄是 caller attestation，不是上游模型身分認證，也不保證 cold start 一定有容量。
- **Codex 完成續驗。** `scripts/completion-wakeup.py` 將 run 綁定主控 thread 與 job 白名單，記錄排程器登錄、輪詢終態事件，並把送達與驗收分開後再關閉。這是定期 heartbeat 輪詢，不是即時 push；沒有支援的 callback 時，主控會直接持續等待。
- **封裝與升級。** npm 套件現在包含 AA 政策、原生／AA／喚醒輔助程式及兩份公開協定文件。npm 發布後可執行 `npm i -g omnilane@0.42.0`；既有程式庫連結式安裝只需更新至已發布版本並核對 `omnilane --version`，首次安裝或需要重新接線時才審核及執行 `./install.sh`。只有 GitHub 發布不代表 npm 已可下載。

## v0.41.1 新功能

- **Astra 預設 xhigh。** `hardest-coding` 與 `hard-judgment` 的 Astra 預設改用 `xhigh`；需要時可明確指定 `--vendor codex --effort max`。供應商順序與其他模型的努力程度維持原樣；這不代表已實測節省 CLI 訂閱額度。

- **Python 3.9 相容性。** Agy 工作目錄政策的建立與清理改用 `Path.lstat()`，保留符號連結、inode 與並行替換保護。
- **隔離 CI 測試資料。** 嚴格 doctor 驗收補齊明示啟用外掛與目錄來源設定；設定缺少、停用或路徑不符仍會失敗。
- **可攜式離線 CI 測試資料。** 測試移除對操作者 HOME 的依賴，採用跨平台權限模式檢查，並依實際平台驗證 Linux／macOS 的即時工作限制。
- **Bash 3.2 的 Gemini 任務。** 保護空任務參數展開，同時保留 `set -u`、有值時的續接參數，以及既有模式與權限政策。
- **有時間上限的 Codex 即時關閉。** FIFO 背壓與部分寫入會保留位元組順序及未送出尾段，供限時關閉排空處理；若執行器提前退出，已接受但尚未轉送的排隊輸入仍會保留並回報失敗，不會靜默丟棄。其他供應商沿用原有轉送路徑。
- **npm 上架後升級。** 執行 `npm i -g omnilane@0.41.1`，或更新 checkout 後再跑 `./install.sh`。npm 另行發布，GitHub 發布不代表 npm 已上架。

## v0.40.0 新功能

- **明確區分模式並修復 Grok 網頁工具。** advise 唯讀且保留支援的原生搜尋；work 限定明示 `--workdir` 並關閉代理工具網路；sysops 每次明示完整權限。Grok 完整一次性 `plain` advise 已取得真實搜尋、抓頁及寫入拒絕證據；macOS work 與受限即時模式仍保留閘門。
- **Codex 與 Grok 明示即時工作階段。** Codex work 與 Grok sysops 工作可用 `--background --live` 接續補傳與明確關閉；Codex／Grok 自動派工仍維持一次性，Claude／Gemini 則保留既有自動即時行為。Grok advise 因 ACP 沒有強制唯讀邊界，所以拒絕 `--live`。
- **有界且可觀察的關閉流程。** 能辨識 EOF 的能力探測、每筆工作的不可變 worker 快照、直譯器／SHA 來源、關閉期限與程序群組清理，能約束卡住或被終止的即時工作，但不宣稱是作業系統沙箱隔離。
- **完成通知與閒置判定修正。** 完成通知可處理截斷的 UTF-8 尾端；終態以持久 exit 紀錄為準；閒置時間只在完整結果事件後推進，不受任意串流流量干擾。
- **AA 驅動的模型覆蓋。** 12 條通道預設已納入 Fable 5.1、GPT-6 Astra 與 Gemini 3.8 Flash，同時保留既有供應商與明示模型覆寫。日期化 AA v4.2 覆蓋快照記錄 643 個榜單設定；模型出現在目錄不等於執行環境已驗證支援。
- **升級。** 執行 `npm i -g omnilane@0.40.0`，或更新 checkout 後再跑 `./install.sh`。

## v0.33.0

- **四供應商續談派工。** `--thread NAME` 可讓固定供應商、模型、effort 與
  工作目錄的 Claude、Codex、Grok 或 Gemini 對話跨前景或背景單次工作延續；
  direct-API 供應商、`exec`、即時模式與釘選衝突都會以清楚的退出碼 2 提示停止。
- **續談狀態管理。** `jobs.sh threads`、`threads show NAME`、`threads rm NAME`
  可列出、查看或移除本機續談狀態。

## v0.32.0

- **依 AA 2026-09 快照全面重評路由。** Fable 5.1 與 Gemini 3.7 Flash 進入預設，數據集中在新的日期化文件。
- **模型目錄同步實際 CLI 軟體介面。** 加入 Fable 5.1，移除 agy 已下架的 Gemini 3.5 Flash 項目，並同步投票程式。
- **Opus 5 仍可使用。** 它留在 `long-context`，也能透過 `routing.local.yaml` 覆寫任何通道。

## v0.31.0 新功能

- **目標預算預設無上限。** `budget_jobs` 與 `budget_seconds` 現在會以 JSON `null` 儲存並顯示為 `unlimited`；原先隱含的 8 個工作與 900 秒上限已移除。使用 `--budget-jobs N` 或 `--budget-seconds S` 才會啟用硬性上限；重複失敗保險絲不是預算，預設仍會啟用。
- **管線中的目標狀態不再誤判失敗。** `omnilane goal status` 的消費端提早關閉管線時，現在會以狀態碼 0 結束，不再引發 `BrokenPipeError`，因此 `| head` 與 `| grep -q` 可在 `pipefail` 下正常運作。

## v0.30.0 新功能

- **目標台帳。** `omnilane goal open` 建立預設不限制工作數與秒數的目標台帳；`goal dispatch` 會在每份工作執行前檢查呼叫端設定的工作數或總經過時間上限，以及預設啟用的重複失敗熔斷器。`goal note` 保留呼叫端敘事，`goal status` 顯示預算與各工作紀錄，`goal close` 會寫入 `goals/<id>/report.md`。
- **迴圈由呼叫端掌握。** 開啟目標的工作階段或使用者負責選擇、派工、檢視與收尾；omnilane 不會執行內建的規劃模型。
- **doctor 檢查。** `omnilane doctor` 現在會檢查目標編排功能。

## v0.21.0 新功能

- **明確選擇工作階段模式。** 可用 `dispatch --live` 要求常駐工作階段，或以 `--single-shot` 強制單次派工；對不支援即時工作階段的供應商，`--live` 會立即失敗並列出可用供應商。
- **Gemini 加入即時信箱。** Gemini 透過 `agy` 串流協定加入常駐即時工作，與 Claude 並列支援。
- **即時工作的閒置上限。** `--idle-timeout N` 會自動關閉無人處理的即時工作階段，並在關閉原因與 `meta.json` 留下逾時資訊。

## v0.20.0 新功能

- **Foreman 完成收件匣。** 背景派工完成後會寫入私有完成紀錄，內建的 Claude
  Code 外掛會在 Foreman 的下一個提示中遞交相符紀錄。輸出尾段已做提示注入防護：
  移除控制字元與 `U+2028`／`U+2029`，並把工作者輸出框成縮排資料。
- **可安裝的 Claude Code 外掛。** `.claude-plugin/marketplace.json` 使用自指
  來源，已發布的 npm tarball 也會包含 `hooks/`、`skills/` 和
  `.claude-plugin/`。
- **Claude 即時信箱。** 常駐背景 Claude 工作可在執行時接收訊息，並寫入
  `events.jsonl`。操作方式請見 [📬 即時信箱](#-即時信箱)；其他供應商會明確
  退化成單次模式，留下 `stderr` 與 `mode-notice.txt` 通知；`jobs.sh wait`
  最後會印出 `done exit=N`。
- **Foreman 工作階段身分。** `SessionStart` hook 會把 Claude `session_id` 綁定
  至 PID 與開始時間，避免 PID 重用誤判。派工會往上走訪父程序，將
  `foreman_session` 寫入 `meta.json` 與完成紀錄；收件匣先比對工作階段，舊紀錄
  才回退到 `workdir`，避免同一 repository 的兩個 Foreman 互拿通知。

## v0.15.0 新功能

- **串流保留 Codex 進度證據**：`codex exec --json` 會把 JSONL 事件逐筆寫入
  `out.txt.progress.log`，即使逾時也能留下最後做到哪一步。`out.txt` 與工作清單顯示維持不變。
- **逾時診斷回到證據**：逾時訊息明示它本身不足以判定原因，提供三步檢查清單，並說明空的
  進度日誌不是 Codex 未曾前進的證據。
- **直接指出 rollout 記錄位置**：逾時輸出會依第一筆進度事件的 `thread_id`，印出
  ${CODEX_HOME:-$HOME/.codex}/sessions 下對應 `rollout-*.jsonl` 的絕對路徑，方便查看
  被中斷而未回報的完整對話歷程。

## v0.14.0 新功能

- **依證據產生路由建議**：`jobs recommend` 與 MCP `jobs_recommend` 只用已完成工作的
  公開中繼資料排序供應商，設有最低樣本門檻，也不會自動修改路由。
- **選配實際能力探測**：`doctor --probe V` 與 MCP `provider_probe` 可分辨「CLI 已安裝」
  和「供應商呼叫真的可用」。doctor 預設仍離線，探測報告不含回答本文。
- **Live Board 歷史搜尋、篩選與匯出**：搜尋與狀態篩選涵蓋最近 50 筆工作；
  「匯出目前結果」只下載篩選後的公開中繼資料。
- **可重現的品質／成本基準**：`omnilane benchmark` 內建固定題組，預設不呼叫供應商；
  `--run` 才會實際執行，成本也只依明確提供的 `--cost-per-call` 估值計算。
- **嚴格安裝驗收**：CI 以隔離環境執行 `omnilane doctor --strict --json`，
  不接觸供應商也能抓出 runtime 接線不完整。

## v0.13.0 新功能

- **`long-context` 改用 AA-LCR 排序**——那是 Artificial Analysis 的長脈絡推理基準,
  量的正是這條通道的工作。Gemini 3.1 Pro 在該榜領先兩個備援,因此它的第一順位
  從「未複審」升格為「有據」。
- **這條通道原本的建議是反的,已移除。** 它原先要人把多跳整合改派給 Claude 候選,
  依據是上一代模型的二手數字;以第一手當代數據看,Claude 反而是三個候選裡最弱的。
  備援因此換位,GPT-5.6 Sol (high) 排在 Claude Opus 5 (high) 前面。
- **`release-audit --require-tag` 會標出沒有 GitHub release 的 tag。** 只警告不中斷,
  `gh` 缺席或離線時自動跳過(CI 仍可跑),且只看最近幾個 tag。
- **範圍註記:** AA-LCR 測的是 10k–100k token 的文件,所以它能定「長文整合誰強」,
  定不了 1M 的行為。GPT-5.6 Luna 在該榜居首且便宜得多,**刻意不升**——這條通道的
  招牌工作是 1M 掃讀,而該基準涵蓋不到。

## v0.12.0 新功能

以下保留當時版本的歷史說明。目前三種模式的契約以[模式](#-模式)為準，包含 0.40.0 獨立的完整權限 sysops 政策。

- **`hardest-coding` 的 Sol 從 `max` 降到 `xhigh`**——在 AA 分檔位的 Coding Index
  上,Sol 的 xhigh 不但勝過自己的 max,也勝過所有 Claude 檔位,成本還少約三分之一。
  這種工作超過 xhigh 之後,多加的 effort 買到的是過度思考,不是正確率。
- **`fast-agentic` 改由 GPT-5.6 Luna 領頭**,Gemini 3.6 Flash 退居第二。Luna 在 AA
  的 Agentic Index 上大幅領先 Flash,而且 2026-07-30 砍價後每任務成本只剩零頭。
  Flash 只剩吞吐量優勢——若你的迴圈受延遲限制,可在本機覆寫把它調回第一。
- **lane 註解不再放數字。**`routing.yaml` 只說明每條排序「為什麼」成立;所有分數、
  價格與吞吐量連同取數日期,一律住在 `docs/model-capabilities-2026-09.md`。數字過期
  不再需要動路由表。
- **新增 value profile**(在 `routing.local.yaml.example`):用約一個 Intelligence
  Index 分數,換每任務成本降三到四成。
- **新增 `--mode sysops`**——等於 `work` 拿掉 vendor 沙箱,用於沙箱會擋掉的服務操作。
  它會把整台機器的存取權交給工作端,因此只能逐次指定,永遠不能設成 lane 預設。
- **價格與基準數據刷新**至 2026-07-30 OpenAI 砍價後的版本,並記錄 AA 的 Coding Index
  **不是** Coding Agent Index——兩者成分完全不同,數值卻會撞在一起。

## v0.11.0 新功能

- **Live Board 提供五種語言** —— 英文、日文、韓文、繁體中文與簡體中文。首次載入依
  瀏覽器語言決定,可用標題列的切換器覆寫,選擇會記在本機。標題、搜尋提示文字、
  篩選按鈕、空狀態與錯誤狀態、內容標記,以及螢幕閱讀器會朗讀的 `aria-label` 全部
  涵蓋,`<html lang>` 也跟著切換。
- **工作狀態有翻譯,但讀取狀態的地方不受影響** —— `state-` 的 CSS class 仍是原始值,
  狀態配色不變;搜尋索引同時收錄兩種寫法,打 `running` 或譯文都找得到同一筆工作。
- **路由沒有任何變更。** 派工行為與 v0.10.4 相同。

## v0.10.4 新功能

- **`long-context` 不再把多跳任務指向錯的模型**——這條通道原本自稱長文*整合*,
  首選卻是 Gemini;但公開的百萬 token 多針分數顯示 Claude 領先約三倍,Gemini
  強的是單針檢索。通道說明已改為掃讀與檢索,跨來源整合請改用 Claude 候選。
  排序刻意不動:那批證據是二手且測的是上一代模型,不足以移動已出貨的預設。
- **Coding Agent Index 不再被當數字引用**——同一個模型在不同版本與 harness 下
  讀出 80、78、67 三種值。現在只用來看排序,並記錄每個觀測值的出處。
- **`taste-final` 補上寫作專項證據**——先前完全靠不測文筆的通用與 agentic 指標
  排序。已加入 EQ-Bench Creative Writing v3、EQ-Bench Longform 與 Lech Mazur
  三個榜,全部取自發布者第一手。
- **補上逐檔位成本與吞吐**,說明預設為何用 `xhigh`:拿到與 `max` 相同的指數
  分數,每任務卻便宜 30-53%。

## v0.10.3 新功能

- **五種語言的 README 全面重整**——文件開頭改成先講清楚「這是什麼、我為什麼會
  想要它」,版本歷程全部收攏到最下方,不再打斷開頭的介紹;新增常見問題,回答
  一直被問到的幾件事:是不是每家訂閱都要有、程式碼會被送去哪、為什麼預設表沒有
  Fable 5、為什麼用 `xhigh` 而不是 `max`、首選 CLI 沒裝會怎樣、被派工的模型會不會
  改檔。
- **修正:外掛資訊檔的版本號沒跟上**——`plugin.json` 與
  `.claude-plugin/plugin.json` 在 0.10.1、0.10.2 發布後仍寫著 `0.10.0`,導致外掛
  安裝顯示錯誤版本。
- **修正:`routing.local.yaml.example` 還指著已退場的模型**——起手設定檔裡的
  `claude-opus-4-8` 全數改為 `claude-opus-5`(並依通道給對應檔位),Gemini 3.5
  Flash 候選改為 3.6 Flash,與 0.10.0 以來的預設值一致。
- **對照原始資料修正智慧指數數字**(`docs/model-capabilities-2026-09.md`):
  那是指數點數不是百分比;補上 AA-Briefcase / GDPval-AA v2 對照,並記下兩項與
  預設值相反的結果:Fable 5 在事實知識領先、GPT-5.6 Sol 在呈現品質領先。

## v0.10.2 新功能

- **`hardest-coding` 與 `hard-judgment` 的 Claude 檔位由 `max` 降為 `xhigh`**,
  對齊 Anthropic 對 Claude Opus 5 的官方建議:編碼與 agentic 工作從 `xhigh` 起跳,
  `high` 是其他吃智力任務的下限,`max` 保留給正確性重於成本的場合。要拉回去用
  `omnilane configure set <通道> "<設定>"`。
- **修掉兩條死的 CHANGELOG 比較連結**——它們指向從未發布的 `v0.10.0` tag。

## v0.10.1 新功能

- **預設路由加入 `claude-opus-5`**:成為 `hard-judgment`、`taste-final` 第一順位,
  也納入最高難度程式任務的備援。
- **`omnilane configure` 已擴充全部 13 個供應商**:共 106 個可選模型,完整收錄
  Codex、Claude Code、Grok Build、Antigravity 即時清單,並加入已驗證的
  OpenRouter／OpenCode 捷徑;仍可用 `c` 輸入自訂模型 ID。

<details>
<summary>舊版本(v0.10.0 以前)</summary>

## v0.10.0 新功能

- **Gemini 3.6 Flash 預設路由**——`fast-agentic`、`triage`、`bulk-mechanical`
  的 gemini 候選(與 `Gemini Flash` 別名)改用 Gemini 3.6 Flash:輸出 token
  更少、輸出單價更低、Artificial Analysis 實測輸出速度第一。
- **證據重稽核**——路由註解、模型能力筆記與 Gemini 價格表對官方來源刷新。

## v0.9.1 新功能

- **修正**:`configure set` 不再刪掉 `routing.local.yaml` 裡手寫的註解——
  只改寫自身的戳記行與被取代的 lane。

## v0.9.0 新功能

- **五個 OpenAI-compatible direct-API vendor** — `deepseek`、`zai`(GLM)、
  `mistral`、`groq`、`cerebras`,與 `openrouter` 同為免 CLI 通道(curl 加一把
  `<VENDOR>_API_KEY`);`lib/common.sh` registry 一行即加一個。詳見
  [`docs/model-capabilities-2026-09.md`](docs/model-capabilities-2026-09.md)。
- **fish shell 補全** — `omnilane completion fish | source`。

## v0.8.3 新功能

- **MCP server** — `omnilane mcp` 啟動零依賴的 stdio MCP server,任何支援
  MCP 的宿主(Claude Code、Codex、Gemini CLI、Cursor、OpenCode……)不必安裝
  skill 就能發現並呼叫 omnilane:提供 `route`、`jobs_status`、`jobs_result`、
  `list_lanes` 四個工具。`route` 預設唯讀 advise 模式;work 模式必須明確
  指定 workdir。

## v0.8.2 新功能

- **`openrouter` vendor** — 只要 `curl` 加一把 `OPENROUTER_API_KEY`,
  就能直連 OpenRouter API 派工:任何 omnilane 安裝都摸得到數百個
  託管模型,不必再裝任何代理 CLI。僅限 advise/consult(不能改檔,
  work 模式會明確報錯指路),模型 slug 必填,例如
  `dispatch.sh --vendor openrouter --model anthropic/claude-sonnet-5 consult "..."`。
- **`deepseek`、`zai`、`mistral`、`groq`、`cerebras` vendor** — 與 `openrouter`
  同一條免 CLI 直連 API 路徑,對應 OpenAI-compatible 供應商:DeepSeek、Z.ai GLM、
  Mistral、Groq、Cerebras。各只要 `curl` 加自己那把 `<VENDOR>_API_KEY`;僅限
  advise/consult。端點、金鑰、預設模型由 `lib/common.sh` 一行 registry 定義。
  詳見 [`docs/model-capabilities-2026-09.md`](docs/model-capabilities-2026-09.md)。
- **`opencode` vendor** — 透過 OpenCode 多供應商聚合 CLI 無頭派工
  (`opencode run`)。advise 模式鎖定內建唯讀 `plan` agent;work 模式
  用 `--auto`。加入預設 `coding-overflow` 鏈作為最後備援。

## v0.8.1 新功能

- **Claude Code 外掛開場自動載入路由提醒** — 外掛新增 `SessionStart`
  hook(`hooks/hooks.json`),於開場(`startup|resume|clear`)自動注入
  路由提醒,裝外掛即生效,不必修改 `~/.claude/CLAUDE.md`。其他 CLI
  仍走 `install.sh` 的指令檔提醒。

## v0.8.0 新功能

- **兩個新派工 vendor** — `kimi`(Moonshot Kimi Code CLI)與 `qwen`
  (Alibaba Qwen Code CLI)加入,沿用統一 runner 契約:advise 唯讀、
  work 自動核准、剝除 API key 環境變數改用 CLI 自身訂閱登入、空輸出
  視為失敗。可用 `--vendor kimi|qwen` 直接點名。
- **coding-overflow 長出備援鏈** — 額度溢流道改為 grok → kimi → qwen
  再到 `off`,三家裝任一家即可用。runner 以假執行檔完成契約測試;
  歡迎回報真實模型實測結果。

## v0.7.1 新功能

- **路由表更新(2026-07 模型數據)** — hardest-coding 首選改為 GPT-5.6 Sol
  **max** 檔位:Artificial Analysis Coding Agent Index v1.1 測得 Sol (max)
  80 分為現任最高,汰換舊的「xhigh 勝 max」快照。
- **Claude 備援升檔** — hardest-coding 與 hard-judgment 的 Claude Opus 4.8
  備援改為 **xhigh**,依 Anthropic 官方對困難任務與長時間工作的建議。

## v0.7.0 新功能

- **先預覽再派工** — `--dry-run` 印出完整解析後的派工計畫(vendor、模型、
  模式、逾時、副作用判定),不呼叫模型、不建立工作狀態。
- **版本化 JSON 自動化** — `--list`/`--explain`/`--validate` 與
  `jobs list|status|result|stats` 都有 `--json` 信封;另有唯讀 `jobs wait`、
  `jobs audit`,以及帶可重現 manifest 的離線 `omnilane release-audit` 發佈稽核。
- **本機工作一條龍** — `jobs tail` 窺看即時輸出、`jobs retry` 以 fail-closed
  方式重派已完成工作、`prune --older-than` 依時間清理,`--help` 覆蓋所有指令。
- **安裝與補全更安全** — `install.sh --check`/`--dry-run` 唯讀回報漂移,
  `omnilane completion bash|zsh` 提供安全的 tab 補全,並修復五個 macOS 原生
  Bash 3.2 崩潰。

## v0.6.0 新功能

- **離線看懂並驗證路由** — 用 `--explain` 查看每個備援候選，或用
  `--validate` 檢查完整生效路由表；都不會呼叫模型或建立工作狀態。
- **用機器可讀資料觀察本機狀態** — `jobs.sh stats` 提供有界統計，
  `omnilane doctor --json` 提供健康檢查，又不會洩漏任務或結果正文。
- **在 Live Board 比較兩筆工作** — 把一筆已載入工作釘成只存在記憶體的
  參考快照，並排比較模型路徑與公開結果。
- **讓鎖恢復更安靜** — 擁有者檔案在檢查與讀取間消失時，不再洩漏容易誤判的
  缺檔診斷，同時維持 fail-closed。

## v0.5.1 新功能

- **在非 Git 目錄使用 Codex work** — 一般資料夾仍完整支援；Omnilane 不要求、
  也絕不會自動執行 `git init`。
- **乾淨停止非 Git 卡死** — 未設定整體上限時，解析後的單次看門狗會自動成為
  程序群組保險絲，同時保留手動 timeout 的優先序與退出碼語意。
- **讓版本顯示可信** — `VERSION` 現在統一供應 `omnilane --version` 與兩份
  plugin manifest，CI 會檢查變更紀錄和五語 README 是否一致。

</details>

## 參考資料

## 覆蓋檔驗證與重試細節

只換評分表快照時，呼叫參數與執行檔身分沒變的列會自動沿用既有探測證據；分數或日期更新直接套用新上限，不必執行 `omnilane resign`、登入圖形桌面或連網，也不改寫覆蓋檔。只有新增或參數合約、執行檔身分有變的列需要 `omnilane resign --vendor VENDOR`；拒絕訊息會指出列與是否需要圖形終端機。套件內有可信來源快照的舊格式 1 可直接使用；未知的更舊來源請先用 `omnilane resign --check` 查明。首次設定使用 `omnilane resign --init`，簽署者核准規則不變。每日排程改用 `omnilane resign --daily`（或 `bash scripts/resign-daily.sh`）：失敗保留非零結束碼，並留下私有本機紀錄供 `omnilane doctor` 顯示，不依賴 Telegram；不會自動安裝排程。

上次探測因 API 錯誤、逾時、未登入、額度或連線問題失敗時，可執行 `omnilane resign --vendor VENDOR`。非互動執行會對每列等待 20 小時；互動執行或 `omnilane resign --retry-failed --vendor VENDOR` 可立即重試。這個旗標不會放寬簽署者檢查。失敗證據與時間欄位是否存在都受摘要保護；被修改或刪除時會回報，不會重試。

過期的證據會走只補缺列的流程，不重測健康列。若實測打到的不是宣稱的模型／強度，便是結論類失敗，不會自動重試，加 `--retry-failed` 也一樣。請執行 `omnilane doctor`，核對原始請求與工具／供應端的模型對應，修正原因後再安排驗證。以下各版本紀錄描述的是當時行為；目前安裝版本請依本節操作。

## 🤖 讓你的 AI 助理來開 omnilane

助理（Claude Code、Codex、Grok Build 或 Antigravity）會讀一份技能檔，裡面教它怎麼選通道、怎麼派工。每台機器做一次，共四步。

### 第 1 步：把技能交給助理

`./install.sh` 會替它找到的每個 CLI 建好連結。要手動的話：

| 助理 | 做法 |
|---|---|
| Claude Code | `claude plugin marketplace add <本專案路徑>`，再 `claude plugin install omnilane@omnilane`（同時附上 `/route`、`/route-jobs` 與完工收件匣）；或把 `skills/omnilane` 連結進 `~/.claude/skills/` |
| Codex | 把 `skills/omnilane` 連結進 `~/.codex/skills/` |
| Grok Build | `grok plugin install <本專案路徑> --trust` |
| Antigravity | [建置、嚴格驗證並安裝獨立外掛](docs/antigravity-plugin.md) |

### 第 2 步：證明一次「每個 CLI 真的會選到你指定的模型」

模型來派工時，只能派給這台機器**證明過**的目標：例如 `codex -m gpt-6.1-sol` 真的跑的是 Sol。這份證明是一個本機檔案，叫**傳輸覆蓋檔（transport overlay）**。安裝包裡不會附。沒有它，每條通道都會用 `runtime-mapping-unverified` 拒絕模型呼叫者，`omnilane doctor` 也會警告 `no overlay configured`。

請在一般的桌面終端機裡建立。（用 ssh 登入的工作階段讀不到 CLI 登入用的鑰匙圈，會把每一家都報成沒登入。）

```bash
omnilane resign --init
```

首次安裝請在互動式終端機執行；已有覆蓋檔或搭配 `--daily` 時會拒絕。這個指令會完成探測與實際派工驗證、記錄首次信任的簽署者，再備份 `local.sh` 並保留原設定、加入覆蓋檔路徑。簽章不安全或簽署者變更仍會被擋下。[手動備用流程](docs/transport-overlay.md#first-installation)。

沒登入的那一家會被標成 `unprobeable`，就只是維持未驗證，其他家照常可用。

### 第 3 步：讓這份證明自己保持最新，不用你動手

覆蓋檔是用雜湊值釘住每個 CLI 執行檔的，而**這些 CLI 會自己更新**，常常一週一次。更新之後，那一家的通道就會被拒，直到覆蓋檔重簽為止。請先執行 `omnilane resign --check --json`，查看下一次執行預計對每家供應商送出多少次請求。執行檔變更時需要對該供應商執行整批掃描。已核准的登錄表更新可延續有效證明，包含對修訂後分數說明的本機複核回應。新的請求參數或 effort 須各自獨立探測。`omnilane resign` 在發布暫存覆蓋檔前會先以一筆真實派工驗證。遷移中斷後，符合條件的通過證明可在 20 小時內重複使用。[請求次數與重試規則](docs/transport-overlay.md#request-budget-and-resumption)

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

請你的助理執行 `omnilane whoami`。它應該回報自己是哪個模型、哪個強度，以及一個分數。接著請它派一件小事：「用 omnilane 讓 triage 通道數一數這個專案裡有幾個 TODO 註解」。

如果被拒絕，拒絕訊息會說是哪一關沒過、該怎麼辦：

| `failed_gate` | 白話 | 怎麼修 |
|---|---|---|
| `caller-identity` | omnilane 看不出是哪個模型在問 | 讓它把 `omnilane whoami` 當成那次工具呼叫裡的**唯一一條指令**。Codex 尤其如此：後面接了 `; echo $?`、`&&` 或管線就讀不到 |
| `target-transport` | 這台機器還沒證明過那個目標、CLI 之後更新過（已核准的更新可用 `omnilane resign` 零請求重新釘住），或某次派工由其他模型作答（`dispatch-model-mismatch`） | `omnilane resign`（第 3 步）；若為模型不符，重新探測該條目 |
| `downward-ceiling` | 目標模型的分數比發問的模型高；模型只能平派或往下派 | 從拒絕訊息列出的 `eligible_lanes` 挑一條，或用更高的強度啟動助理 |

Codex 的排程喚醒既有對話串時不會記錄強度。omnilane 這時會把該呼叫者限制在它那個模型的最低分，而不是直接拒絕：便宜的通道照常可用，貴的通道會告訴你要哪個強度才派得動。

完成通知與 `$OMNILANE_HOME/inbox/` 的工作階段綁定及投遞細節，請見[Foreman 完成收件匣](#foreman-完成收件匣)（僅連結技能不會安裝外掛通知流程）。

## 🧭 運作方式

omnilane 讓**任何**一個 agentic CLI 的主迴圈把子任務分類到通道(lane),
再以無頭方式把每條通道派工給該項工作最強的廠商——直接沿用你既有的訂閱登入
(`openrouter` vendor 例外:免裝任何 CLI,一把 API 金鑰直連):

```mermaid
flowchart LR
    M["主迴圈<br/><i>你在用的任一 CLI</i>"] --> T{{"routing.yaml<br/>一張共用路由表"}}
    T -->|hardest-coding| C1["Gemini — 4 Carbon（High）<br/><i>或 Claude — Opus 5.5（high）</i>"]
    T -->|bulk-mechanical| C2["Codex — GPT-6.1 Sol"]
    T -->|taste-final| C3["Claude — Sonnet 5.5"]
    T -->|long-context| C4["Codex — GPT-6 Astra"]
    T -->|live-search| C5["Grok — 4.7"]
    T -->|"arbitrate(選配)"| C6["vote — 1-4 模型評審團"]
```

- **`routing.yaml`** — 通道 → 廠商+模型+推理檔位。一個檔案,四個執行框架共用。
- **候選鏈** — 一條通道可以列多個候選(`codex … | claude … | off`),
  派工時自動採用本機**實際裝了**的第一個廠商 CLI。只訂一、兩家也能用同一張表。
- **`scripts/dispatch.sh [--vendor V] <通道> "<任務>"`** — 查表後以無頭方式
  呼叫對應廠商的 CLI。`--vendor` 會鎖定點名廠商，不做降級。
- **`skills/omnilane/SKILL.md`** — 一份技能四個框架都能載入:
  先解析通道的目標模型，再透過相符的原生子代理或 CLI 派工。
- **`omnilane mcp`** — 同一套路由改以 MCP stdio server 提供,
  給走 MCP 而非 skill 整合的宿主。

<div align="center">

| | | |
|:---:|:---:|:---:|
| 🧭 **一張表**<br/>四個執行框架共用 | 🪂 **候選鏈**<br/>自動降級到你有裝的 CLI | 🗳️ **意見評審團**<br/>重大決定多模型投票 |
| 🔒 **安全機制**<br/>排隊鎖 · 看門狗 · 禁巢狀 | 🌏 **五種語言**<br/>安裝器說你的母語 | ↩️ **完全可逆**<br/>`--uninstall` 一鍵還原 |

</div>

## 🛤️ 通道一覽(預設值;實際生效值跑 `scripts/dispatch.sh --list` 看)

AA `aa-v5.0.1-2026-11-17-v1`：**2026-11-17 經操作者核准**；76 列實測加上 22 列僅限明確指定的衍生上限。Gemini 4 Argon Medium 新增 AA 實測分數 48（`score_raw` 47.60，Argon Low 上限同步收緊為 48），由 `aa_rebaseline.py value` 排入 `ui-draft` 第 2 順位並置於 `hardest-coding` Gemini 尾段 Hydrogen High 正後方（須通過主機傳輸證明）；Carbon 與 Argon API 單價下調 50%（`$2/$10`），Hydrogen xhigh 補上 `mlcrOverall` `0.211`。

AA `aa-v5.0.1-2026-11-13-v2`：**已核准（操作者 2026-11-14 核准）**；75 列實測計分加 23 列只限明確指定的衍生上限。以下是這份快照對應的 0.63.0 歷史重排：六條價值車道（`hardest-coding`、`bulk-mechanical`、`hard-judgment`、`taste-final`、`ui-draft`、`long-context`）前段完整採用 `scripts/aa_rebaseline.py value` 鏈，備援尾段保留未入選計分列的原本相對順序（`bulk-mechanical` 首選由 GPT-6.1 Sol medium 升為 GPT-6.1 Sol xhigh；`hardest-coding` 與 `ui-draft` 在 Carbon 之後緊接 Claude Opus 5.5 high），`coding-overflow` 移除未計分的 Kimi／Qwen／OpenCode，`fast-agentic` 因 AA v5.0.1 未公布首字延遲維持原順序。`gemini-pro-orchestrator-g1-pro`（代理上限 54）與 22 列低強度上限列只限明確指定、不進任何車道、不可授權呼叫端上限，且即使在真人豁免下也必須有 `omnilane resign` 的主機傳輸證明。[重拍報告](docs/reports/aa-rebaseline-2026-11-13-v2.md) · [Orchestrator 設計](docs/reports/aa-orchestrator-2026-11-13.md) · [全車道重排報告](docs/reports/aa-lane-rerank-2026-11-13.md)。

AA `aa-v5.0.1-2026-11-13-v1` 於 2026-11-13 核准，當時有 75 列計分。就原始版本而言，Gemini 4 Hydrogen（xhigh 54、high 51、medium 41、low 27）列入計分；當時建置該快照的主機上，agy 1.5.7 列得出四個選擇代號，包括 `gemini-4-hydrogen-xhigh`。價值規則當時沒有選出任何 Hydrogen 列。Hydrogen High 當時加在每條含 Argon High 的車道，排在 Argon 後面；當時由 Argon 處理的 `--vendor gemini` 呼叫仍會選到 Argon；Hydrogen 只服務無法使用 Argon 的主機（限 Google AI Ultra）。以上僅描述 2026-11-13 的歷史狀態：自 `aa-v5.0.1-2026-11-19-v2` 起，Gemini 4 Hydrogen XHigh 與 Gemini 4 Neon XHigh 僅供比較、不可派工，歷史分數保留。和 Carbon 一樣，Hydrogen 當時需要 `omnilane resign` 的主機證明才會派出；未證明的主機會跳過它。

AA `aa-v5.0.1-2026-11-12-v1`：**approved（操作者 2026-11-12 核准）**；沿用同一份 AA v5.0.1 擷取，71 列計分。Gemini 4 Carbon（high 60、medium 58、low 54；Google AI Ultra 在 Antigravity 可用，agy 1.5.5）由僅供比較改為計分列，可用 `gemini-4-carbon-high`／`-medium`／`-low` 指定。這三個選擇子字串是依 agy 把強度寫進型號的慣例推得，Google 沒有公布、也還沒有主機實測；要由有 Ultra（ADC）權限的主機跑 `omnilane resign` 確認。價值規則把 Carbon high（其次 low）排在 hardest-coding 首位、Carbon medium 排在 ui-draft 首位；其他順位不變，尚未用 `omnilane resign` 證明 Carbon 的主機會跳過它，選到的與先前相同。[證據](docs/reports/aa-rebaseline-2026-11-12.md)。

AA `aa-v5.0.1-2026-11-10-v1`：**approved（操作者 2026-11-10 核准）**；改用 AA Intelligence Index v5.0.1，68 列計分。新增 Claude Fable 5.2（max 65、xhigh 62、high 62、medium 56、low 54；需要 Claude Code 2.1.321 以上），並拿掉 v5.0.1 已不計分的列。該版快照當時由 Fable 5.2 xhigh 成為 hardest-coding 與 hard-judgment 的首選；Claude Opus 5 失去分數，long-context 改由 GPT-6 Astra（medium）領頭；Gemini 4 Carbon 當時僅列參考、沒有可派工代號，不在任何車道。每台主機都要跑一次 `omnilane resign`，讓 overlay 對新評分表重新驗證。[證據](docs/reports/aa-rebaseline-2026-11-10.md)。取代 `aa-v4.3.2-2026-10-28-v1`（2026-10-28 核准）。

AA `aa-v4.3.2-2026-10-27-v1`：**approved（2026-10-27 由主控依操作者當天「把新模型收進去」的指示核准）**；130 列計分、9 列未知。新增 GPT-6.1 Terra（六列，max 48），依價值規則放進 hardest-coding、bulk-mechanical、ui-draft、fast-agentic，各車道首選不變。仍待主機傳輸驗證。[證據](docs/reports/aa-rebaseline-2026-10-27.md)。取代 `aa-v4.3.2-2026-10-18-v1`（2026-10-19 核准）。

AA `aa-v4.3.2-2026-10-08-v1`：**approved（操作者已於 2026-10-08 核准）**；2026-10-08 已由官方確認 Haiku 5.5 的 `claude-haiku-5-5` 代號與五種強度，仍待主機傳輸探測。[證據](docs/reports/aa-haiku-5-5-evidence-2026-10-08.md)。

AA 快照 `aa-v5.0.2-2026-12-01-v1` 已核准（`approved`）。各主機須先取得傳輸證明才能使用 Neon。Hydrogen XHigh 與 Neon XHigh 僅供比較、不可派工；歷史分數保留。`gemini-pro-orchestrator-neon` 已列入選單，目前沒有可供模型派工的 AA 分數。 9 列派工分數取整後有變。比對 93 個主控與 11 條車道，21 組會改選其他模型，另有 3 組在分數上限內找不到候選。 [分數與車道差異](docs/reports/aa-rebaseline-2026-12-01.md) · [Mythos 5.2 分數來源](docs/reports/claude-mythos-5-2-scores.md)
下表採用 0.63.5 隨附的 [routing.yaml](routing.yaml) 候選順序，不是上方的歷史快照。

| 通道 | 首選模型 | 備選模型 | 用途 |
|---|---|---|---|
| 🔥 hardest-coding | GPT-6.2 Astra （xhigh） | Gemini 4 Carbon （High） → Gemini 4 Carbon （Low） → Claude Opus 5.5 （high） → Claude Sonnet 5.5 （xhigh） → Claude Opus 5.5 （medium） → Claude Fable 5.1 （high） → GPT-6.2 Astra （low） → GPT-6.1 Terra （xhigh） → Claude Sonnet 5.5 （high） → Claude Fable 5.1 （low） → Claude Fable 5.2 （xhigh） → GPT-6.2 Astra （high） → GPT-6.2 Astra （medium） → GPT-6.2 Sol （high） → GPT-6.2 Sol （xhigh） → GPT-6.2 Sol （medium） → GPT-6 Astra （xhigh） → Claude Opus 5.5 （xhigh） → GPT-6.1 Sol （xhigh） → GPT-6.1 Sol （high） → GPT-6.1 Sol （medium） → GPT-6.1 Terra （high） → GPT-6.1 Terra （medium） → GPT-6.2 Sol （low） → Claude Opus 5.5 （low） → GPT-6.1 Sol （low） → Claude Sonnet 5.5 （medium） → Claude Haiku 5.5 （high） → Claude Sonnet 5.5 （low） → GPT-6.1 Terra （low） → Claude Haiku 5.5 （medium） → Claude Haiku 5.5 （low） → GPT-6 Luna （xhigh） → GPT-6 Luna （high） → GPT-6 Luna （medium） → GPT-6 Luna （low） → Claude Haiku 4.5 → Gemini 4 Argon （High） → Gemini 4 Hydrogen （High） → Gemini 4 Neon （High） → Gemini 4 Argon （Medium） → Gemini 3.8 Flash （Medium） → Grok 4.7 (high) → Grok 4.7 （low） | 最難的實作、深度除錯、正確性攸關的修改 |
| 🏗️ bulk-mechanical | GPT-6.2 Sol （medium） | GPT-6.1 Sol （medium） → GPT-6.1 Terra （high） → GPT-6.2 Astra （low） → GPT-6.2 Sol （low） → GPT-6.1 Terra （medium） → GPT-6.2 Sol （xhigh） → GPT-6.2 Sol （high） → GPT-6.1 Sol （xhigh） → GPT-6.1 Sol （high） → Claude Opus 5.5 （medium） → Claude Sonnet 5.5 （high） → GPT-6.1 Sol （low） → Claude Sonnet 5.5 （medium） → Claude Haiku 5.5 （low） → GPT-6.1 Terra （low） → GPT-6 Luna （low） → Claude Haiku 4.5 → Gemini 4 Argon （High） → Gemini 4 Hydrogen （High） → Gemini 4 Neon （High） → Gemini 3.8 Flash （Medium） → Grok 4.7 （low） | 重構、搬遷、測試、大面積掃描等耐力工作 |
| 🧹 triage | GPT-6 Luna （high） | Gemini 4 Argon （High） → Gemini 4 Hydrogen （High） → Gemini 4 Neon （High） → Gemini 3.8 Flash （Low） → Claude Haiku 5.5 （medium） → Claude Haiku 5.5 （low） → Claude Haiku 4.5 | 大量掃描、第一輪篩選 |
| ⚖️ hard-judgment | Claude Fable 5.2 （xhigh） | Claude Fable 5.2 （medium） → Claude Fable 5.2 （low） → Claude Fable 5.1 （xhigh） → Claude Opus 5.5 （medium） → Claude Fable 5.1 （high） → Claude Fable 5.1 （medium） → Claude Fable 5.1 （low） → GPT-6.2 Astra （xhigh） → GPT-6.2 Astra （high） → GPT-6.2 Astra （medium） → GPT-6.2 Sol （xhigh） → GPT-6.2 Sol （high） → GPT-6.1 Sol （xhigh） → Gemini 4 Argon （High） → Gemini 4 Hydrogen （High） → Gemini 4 Neon （High） → GPT-6.2 Sol （medium） → GPT-6.1 Sol （medium） → GPT-6.2 Astra （low） → GPT-6 Astra （low） → Claude Opus 5.5 （low） → GPT-6.2 Sol （low） → GPT-6.1 Sol （low） → Gemini 3.8 Flash （High） → Claude Sonnet 5.5 （medium） → Gemini 3.8 Flash （Medium） → Claude Haiku 5.5 （high） → Claude Sonnet 5.5 （low） → GPT-6 Luna （high） → GPT-6 Luna （medium） → GPT-6 Luna （low） → Claude Haiku 5.5 （medium） → Claude Haiku 5.5 （low） → Claude Haiku 4.5 → Grok 4.7 (high) → Grok 4.7 （low） | 架構裁決、深度推理、第二意見 |
| ✒️ taste-final | Claude Sonnet 5.5 （xhigh） | Claude Sonnet 5.5 （high） → Grok 4.7 (high) → GPT-6.2 Astra （xhigh） → GPT-6.2 Sol （xhigh） → GPT-6.2 Astra （high） → GPT-6.2 Sol （high） → GPT-6.2 Sol （medium） → GPT-6 Astra （xhigh） → GPT-6.1 Sol （xhigh） → GPT-6.1 Sol （high） → GPT-6.1 Sol （medium） → GPT-6.1 Terra （xhigh） → GPT-6.2 Sol （low） → Claude Haiku 5.5 （xhigh） → Grok 4.7 （low） → Claude Haiku 5.5 （high） → Claude Haiku 5.5 （medium） → GPT-6 Luna （xhigh） → GPT-6 Luna （high） → GPT-6 Luna （medium） → GPT-6 Luna （low） → Claude Haiku 5.5 （low） → Claude Haiku 4.5 → Gemini 4 Argon （High） → Gemini 4 Hydrogen （High） → Gemini 4 Neon （High） → Gemini 3.8 Flash （Medium） | 對外文字與風格裁決；評測不等於審美證明 |
| 💬 consult | GPT-6.2 Astra （xhigh） | GPT-6.2 Astra （high） → GPT-6 Astra （xhigh） → Claude Opus 5.5 （xhigh） → Grok 4.7 (high) → Gemini 4 Argon （High） → Gemini 4 Hydrogen （High） → Gemini 4 Neon （High） → Gemini 3.8 Flash （High） | 直接點名模型諮詢；保留 `--vendor` 避免降級 |
| 🎨 ui-draft | Gemini 4 Carbon （Medium） | Gemini 4 Argon （Medium） → Claude Opus 5.5 （high） → GPT-6.1 Sol （high） → GPT-6.1 Sol （xhigh） → GPT-6.1 Sol （medium） → GPT-6.1 Terra （high） → Claude Opus 5.5 （low） → GPT-6.2 Astra （xhigh） → GPT-6.2 Astra （high） → GPT-6.2 Astra （medium） → Claude Opus 5.5 （medium） → GPT-6.2 Astra （low） → GPT-6.1 Terra （medium） → GPT-6.1 Sol （low） → Gemini 4 Argon （High） → Gemini 4 Hydrogen （High） → Gemini 4 Neon （High） → Gemini 3.8 Flash （High） → GPT-6.1 Terra （low） → GPT-6 Luna （xhigh） → GPT-6 Luna （low） → Claude Haiku 4.5 → Gemini 3.8 Flash （Medium） → Grok 4.7 （low） | 只有附設計系統／參考圖時做 UI 草稿；不把評測誇大成審美證明 |
| 📚 long-context | GPT-6.2 Astra （xhigh） | GPT-6 Astra （medium） → GPT-6.2 Sol （low） → GPT-6.1 Sol （low） → GPT-6 Luna （high） → GPT-6 Luna （low） → GPT-6.2 Astra （high） → GPT-6.2 Sol （xhigh） → GPT-6.2 Sol （high） → GPT-6.2 Astra （medium） → GPT-6.1 Sol （medium） → GPT-6.2 Sol （medium） → GPT-6.2 Astra （low） → GPT-6 Astra （low） → Claude Opus 5.5 （xhigh） → Claude Opus 5.5 （medium） → Claude Sonnet 5.5 （low） → Claude Haiku 5.5 （medium） → Claude Haiku 5.5 （low） → Claude Haiku 4.5 → Gemini 4 Argon （High） → Gemini 4 Hydrogen （High） → Gemini 4 Neon （High） → Gemini 3.8 Flash （Medium） → Grok 4.7 （low） | 長文件整合；上下文容量本身不證明任務品質 |
| ⚡ fast-agentic | GPT-6.1 Sol （medium） | GPT-6.1 Terra （medium） → GPT-6.1 Terra （low） → GPT-6 Astra （medium） → GPT-6.1 Sol （low） → GPT-6 Astra （low） → GPT-6.2 Sol （medium） → GPT-6.2 Sol （low） → GPT-6.2 Astra （medium） → GPT-6.2 Astra （low） → Gemini 4 Argon （High） → Gemini 4 Hydrogen （High） → Gemini 4 Neon （High） → Gemini 3.8 Flash （Medium） → Claude Sonnet 5.5 （medium） → Claude Opus 5.5 （low） | 高速多步驟工具迴圈、多模態檢查 |
| 📡 live-search | Grok 4.7 (high) | Gemini 4 Argon （High） → Gemini 4 Hydrogen （High） → Gemini 4 Neon （High） → Gemini 3.8 Flash （High） → Claude Opus 5.5 （low） → off | 即時 X／網頁搜尋；備援只有一般網搜，不等同 X 脈絡 |
| 🚰 coding-overflow | Grok 4.7 (high) | Gemini 4 Argon （High） → Gemini 4 Hydrogen （High） → Gemini 4 Neon （High） → Gemini 3.8 Flash （High） → off | 顯式 Codex 額度卸載；供應商失敗後不自動跨家重試 |
| 🗳️ arbitrate | `off`（選配模型評審團） | — | 重大決定的內建意見評審團；預設停用，在 `routing.local.yaml` 啟用，每位評審每輪一次呼叫 |

11 條啟用車道的 Gemini 備援順序都是 Argon High → Hydrogen High → Neon High，後續候選依車道而異。Argon Medium 實測 48 分，列在 `ui-draft` 與 `hardest-coding`；Argon Low 只有明確指定用的上限 48，不在車道內。Gemini 需要本機傳輸驗證。`consult --vendor gemini` 不會跨供應商，但可能跳過未驗證或超出上限的候選。

表中的備援是已設定的候選，不是主機實際選到的結果。`omnilane list` 依可用性顯示每條車道的一個結果；`omnilane route --explain LANE` 顯示候選順序。用 `omnilane route --dry-run [flags] LANE "TASK"` 確認呼叫端、模式與傳輸條件，不會呼叫供應商。

> **0.63.0 全車道價值重排（`aa-v5.0.1-2026-11-13-v2`）：** Gemini 4 Carbon（High）領頭 `hardest-coding`（未驗證 Carbon 的主機首選為 Claude Opus 5.5（high）），Claude Fable 5.2（xhigh）領頭 `hard-judgment`，GPT-6.1 Sol（xhigh）領頭 `bulk-mechanical`，Gemini 4 Carbon（Medium）領頭 `ui-draft`。改前改後完整鏈與分數見[全車道重排報告](docs/reports/aa-lane-rerank-2026-11-13.md)與 [`docs/model-capabilities-2026-09.md`](docs/model-capabilities-2026-09.md)；各通道取捨見[常見問題](#-常見問題)。

### 自然語言諮詢

透過 `omnilane` 技能或 `/route`,你可以直接說: **「請 Opus 挑戰這個架構。」**
自然語言是由 Agent Skill 判讀,不是在 `dispatch.sh` 裡做自由文字 shell 解析。

- 只問「哪個模型適合」時,回答相符通道目前第一個可用模型,不發出模型呼叫。
- 只點廠商名時,使用該廠商在 `consult` 通道裡設定的候選模型。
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

老實的部分：交接單上標著 `satisfies_lane_target: false`。通道在這裡只是「這是哪一類工作」的標籤。這樣做出來的結果是「助理自己的子代理」做的，絕不是「hardest-coding 那個模型」做的；需要比呼叫者更強模型的通道，照樣會被拒。`--inherits-caller-runtime` 是助理自己聲明「我的子代理工具就是這樣運作」，omnilane 觀察不到。各家目前已知的狀況：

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

通道的最佳模型不因主控是誰而改變。以下是角色指引，不是親自執行的豁免：
即使模型相同，也要委派給子代理。呼叫端明示模型、推理強度、任務模式與工作目錄，
並以空工具陣列及 `shared-inherited` 隔離和生命週期能力同列相符時，才採原生代理；否則走 CLI。
主控負責編排與驗收，工作代理執行任務且不得再派工。
以下是 0.63.0 當時的範例。現行預設值請看上方車道表，呼叫端分數上限請看[技能](skills/omnilane/SKILL.md#notes-for-your-main-model)。

下面各條的起點只依 AA v5.0.1 實測分數上限推算（`aa-v5.0.1-2026-11-13-v2`，0.63.0 全車道價值重排；衍生上限列不可授權呼叫端上限）；繼承上限、主機探測失敗或額度，
都可能讓鏈再往下走。

- **Claude Code · Fable 5.2**——上限最高的提示詞層主控（需要 Claude Code 2.1.321 以上）：領頭 hard-judgment（xhigh，其次 medium、low），並在 hardest-coding 排在十個價值列之後的第一個備援（第 11 順位，xhigh）。在 max、xhigh、high（65／62／62）時，hard-judgment 從 Fable 5.2 自己開始（仍要派工），hardest-coding 在已驗證 Carbon 的主機從 Carbon（High）開始、否則從 Opus 5.5（high）開始。medium（56）與 low（54）時，hardest-coding 從 Carbon（Low）（有 Carbon 證明）或 Opus 5.5（high）（無證明）開始，hard-judgment 分別從 Fable 5.2 medium 與 Fable 5.2 low 開始（low 時 consult 從 Grok 4.7 開始）。
- **Claude Code · Fable 5.1**——xhigh 在 hard-judgment 排第四（high、medium、low 接在 Opus 5.5 medium 後完成價值前段），high 與 low 則是 hardest-coding 的價值列（第 6、第 10 順位）。xhigh（50）時，hard-judgment 從 Fable 5.1 xhigh 自己開始（仍要派工）；hardest-coding 與 taste-final 從 Sonnet 5.5 xhigh 開始；bulk-mechanical 與 ui-draft 從 GPT-6.1 Sol high 開始；fast-agentic 與 long-context 從 GPT-6.1 Sol medium 開始。
- **Claude Code · Opus 5.5**——high 在 ui-draft 排第二（緊接 Carbon Medium 後）、在 hardest-coding 排第三（緊接 Carbon High 與 Low 後，因此在未驗證 Carbon 的主機為首選）；medium 在 hardest-coding 與 hard-judgment 均排第五。xhigh（57）時，hardest-coding 從 Carbon Low（有 Carbon 證明）或 Opus 5.5 high（無證明）開始，bulk-mechanical 從 GPT-6.1 Sol xhigh、hard-judgment 從 Fable 5.2 medium、ui-draft 從 Opus 5.5 high 開始；medium（48）時，hardest-coding 與 hard-judgment 從 Opus 5.5 medium 自己開始，bulk-mechanical、ui-draft 與 long-context 從 GPT-6.1 Sol medium 開始。
- **Claude Code · Opus 5**——只有 max 有 AA 實測分數（44；較低強度僅有明確指定上限 44），不在任何通道，只作顯式點名的獨立複核者。上限 44 時，hardest-coding 從 Sonnet 5.5 high、bulk-mechanical 與 ui-draft 從 GPT-6.1 Terra high、hard-judgment 從 Fable 5.1 medium、long-context 從 Astra low 開始。
- **Codex · GPT-6.1 Sol**——xhigh 領頭 bulk-mechanical（後接 high 與 medium），medium 領頭 fast-agentic；medium 在 hardest-coding 排第七，xhigh 在 hard-judgment 排第九，high／xhigh／medium 在 ui-draft 排第三至第五，medium／low 在 long-context 排第二與第四。xhigh（52）時，hardest-coding 與 ui-draft 從 Opus 5.5 high、bulk-mechanical 從 GPT-6.1 Sol xhigh 自己、hard-judgment 從 Fable 5.1 xhigh、long-context 從 Astra medium 開始；high（50）時，hardest-coding 從 Sonnet 5.5 xhigh、bulk-mechanical 與 ui-draft 從 GPT-6.1 Sol high 開始。
- **Codex · Astra**——consult（xhigh）與 long-context（medium，low 排第三）的第一候選，xhigh 位於 hardest-coding（第 12 順位）與 taste-final（第 4 順位）的備援段。xhigh（55）時，hardest-coding 從 Carbon Low（有證明）或 Opus 5.5 high（無證明）、bulk-mechanical 從 GPT-6.1 Sol xhigh、hard-judgment 從 Fable 5.2 low 開始。需要時明確指定 `--vendor codex --effort max`；顯式 model／effort 永遠優先。
- **Codex · GPT-6.1 Terra**——Sol 之下的 Codex 價值列：fast-agentic 第二、第三（medium、low），bulk-mechanical 第四、第五（high、medium），hardest-coding 第八（xhigh），ui-draft 第六（high），taste-final 第八（xhigh）。xhigh（45）時，hardest-coding 從 Terra xhigh 自己、bulk-mechanical 與 ui-draft 從 Terra high、hard-judgment 從 Fable 5.1 medium、long-context 從 Astra low 開始。GPT-5.6 Terra 只剩 max 有實測分數（32），不在任何通道。
- **Grok Build · Grok 4.7**——live-search 與 coding-overflow 的第一候選，在 taste-final 進入價值前段排第三（high；low 在備援段排第十）、consult 排第三，並擔任 hardest-coding 與 hard-judgment 的 Grok 備援尾段（low 亦排在 bulk-mechanical、ui-draft、long-context 末尾）。high（上限 35）時，hardest-coding 從 Opus 5.5 low、bulk-mechanical 從 GPT-6.1 Sol low、hard-judgment 從 Flash High、taste-final 從 Grok 4.7 high 自己開始。Grok 4.6 不在任何通道。仍要驗證 API 簽章與引用事實。
- **Antigravity · Gemini 4 Carbon／Argon／Hydrogen／3.8 Flash**——Carbon 在已通過 Google AI Ultra 主機驗證時領頭 hardest-coding（High 60、Low 54）與 ui-draft（Medium 58）；未驗證主機會自動跳過。Argon High（50）與緊接其後的 Hydrogen High（51）在除 arbitrate 外的每條通道佔 Gemini 位置，排在 Flash 前面。Flash 是其後的跨廠商備援：consult、ui-draft、hard-judgment、live-search、coding-overflow 用 High；hardest-coding、bulk-mechanical、taste-final、long-context、fast-agentic 用 Medium；triage 用 Low。不要把代理／編碼評測推論成審美或主控權。

</details>

## 🖥️ Live Board

每一次派工——不論前景或 `--background`——都是落盤的一筆 job。Live Board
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
缺的通道會自動降級。`openrouter` vendor 是例外:不需要任何 CLI,只要
`curl` 和環境變數裡的 `OPENROUTER_API_KEY`。

最快:`./install.sh` — 自動偵測本機的 CLI、接好技能、列出其餘的外掛安裝指令、
印出這台機器的生效路由表,最後問你要不要進入互動設定選單(`--uninstall` 可逆)。
安裝介面依系統語言自動切換(英/繁中/簡中/日/韓,可用 `OMNILANE_LANG=zh-TW`
強制)。另提供選配的各 CLI **常駐路由提示**:在各 CLI 指令檔加入一段短版、有
標記、可逆的區塊(`~/.claude/CLAUDE.md`、`~/.codex/AGENTS.md`、
`~/.grok/Agents.md`、`~/.gemini/GEMINI.md`——路徑可能隨 CLI 版本不同),
讓主迴圈記得查路由表;非互動安裝可帶 `OMNILANE_HOOKS=all|none|claude,codex`。

領班完工通知需要安裝 Claude Code 外掛；只用技能符號連結的方式不會投遞完工通知。從這份版本庫檢出目錄安裝外掛：

```bash
claude plugin marketplace add <path to this repo>
claude plugin install omnilane@omnilane
```

重裝時會在原位置替換既有標記區塊，保留前後位元組；沒有區塊才附加到檔尾。
短版提示只在需要委派時引導讀取 `SKILL.md`，生效路由則查 `omnilane list`。

`./install.sh --check` 可唯讀檢查漂移；安裝或 `--uninstall` 加上
`--dry-run`，可先預覽每個由這份 checkout 擁有的檔案動作。
手動接線:

要回滾安裝器擁有的連結與標記提示，執行 `./install.sh --uninstall`。

- **Claude Code**:以外掛安裝(附 `/route`、`/route-jobs` 指令,並內建
  `SessionStart` hook,開場自動注入路由提醒,不必修改 CLAUDE.md),
  或把 `skills/omnilane` 放進 `~/.claude/skills/`。
- **Codex**:把 `skills/omnilane` 放進或連結到 `~/.codex/skills/`。
- **Grok Build**:`grok plugin install <本 repo 路徑> --trust`
- **Antigravity**：[建置、嚴格驗證並安裝獨立外掛](docs/antigravity-plugin.md)。

### MCP server

`omnilane mcp` 會啟動零依賴、跑在本機的 MCP stdio server,讓任何支援 MCP
的宿主不必安裝 skill、也不用加路由提醒,就能發現並呼叫 omnilane。在宿主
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

唯一的執行需求是 Node.js(不裝任何 npm 套件);也可以直接
`npm install -g omnilane`,CLI 連同 MCP server 一起裝好。

## ⚙️ 自訂設定

三層,全部選用:

1. **互動選單** — `scripts/configure.sh` 列出可設定的通道,讓你逐條選
   廠商 → 模型 → 推理檔位(有建議清單,也可自由輸入未來的新模型名),
   寫進 `~/.omnilane/routing.local.yaml`。多廠商 `consult` 會刻意略過,
   要改請手動編輯。`install.sh` 裝完會主動問要不要跑。
2. **`~/.omnilane/routing.local.yaml`** — 手改覆寫檔,格式同 `routing.yaml`,
   本機優先。參考 `routing.local.yaml.example`。
3. **`~/.omnilane/local.sh`** — 機器專屬的執行檔路徑、proxy、認證包裝;
   每個執行器都會載入,永不進版控。參考 `local.sh.example`。

隨時檢查結果:

```
scripts/dispatch.sh --list     # 生效表,標出候選鏈降級與關閉的通道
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

`configure diff` 在兩份檢視中保留 `local.sh` 的相同本機可用性設定，因此比較的是路由覆寫，而不是本機程式設定遺失造成的差異。 任一檢查失敗時，會回傳該退出狀態並說明失敗階段，而不會輸出比較結果。

`configure get` 會傳遞檢查失敗的退出狀態，不會回傳不完整資料或誤報通道不存在。`configure list` 會回報存在性檢查錯誤；覆寫設定確實缺失或為空時仍正常成功。

`configure set` 先驗證暫存候選設定，再發布，並保留既有檔案的權限模式。讀取既有路由內容失敗、驗證程式意外失敗或目標通道出現結構錯誤時，原設定保持不變；可用性警告與其他通道錯誤仍按既有規則處理。

`configure unset` 先完成讀取與篩選，再沿用原本的就地寫入方式更新目標檔案。讀取或篩選失敗時原內容不變；寫入失敗會回報錯誤，但不保證回復。

Bash、Zsh 與 Fish 補全包含文件中的頂層命令、目標命令與工作命令群組。選擇補全只會填入命令文字，不會執行工作操作。

未指定 `--vendor` 時，`benchmark` 從有效路由清單取得供應商，並略過顯示用的 `unavailable` 標記。若沒有可供 benchmark 使用的供應商，會以結束代碼 2 回報未找到設定的供應商；預設仍只乾跑，不呼叫供應商。

工作的 `list` 與 `status` 使用一致的觀測狀態。`dead` 表示沒有記錄退出碼，且工作程序的 PID 無效或已不存在；它不會出現在 `--status running` 中，可用 `--status dead` 篩選。`result` 會說明未記錄退出碼，不再誤稱程序仍在執行。尚無 PID 的啟動階段仍沿用 `running` 狀態，不會推測退出碼。

背景工作需要 Perl 監督，讓取消能終止受監督的程序群組。
監督本身不新增整體工作期限；沒有適用的工作逾時設定時，中繼資料仍為 `job_timeout: null`。
受監督的單次呼叫使用 Perl alarm，逾時可能回傳 142；整體工作期限屆滿回傳 124。
`jobs close` 最多等待 11 秒，包含程序群組清理。

`--thread NAME` 會在多次單次派工間延續命名的 Claude、Codex、Grok 或 Gemini
對話。0.33.0 會固定供應商、模型、effort 與實體工作目錄；可用
`jobs.sh threads`、`threads show NAME`、`threads rm NAME` 管理本機狀態，
移除狀態不會刪除供應商端工作階段。

`jobs recommend` 只讀取通過驗證的公開中繼資料與退出碼。候選達到最低樣本數後，
依成功率、樣本數、廠商名稱排序；預設至少三筆已完成工作。它不讀任務／結果本文，
也不修改路由。

`doctor --probe V` 只會做一次有逾時上限的 advise 模式供應商呼叫，回傳可用性、
選到的模型、耗時與回應位元組數，不回傳回答本文；未帶 `--probe` 時仍完全離線。
`benchmark` 使用 `benchmarks/workloads.tsv` 的固定題組，預設只解析路由、不呼叫供應商；
`--run` 才是實際呼叫閘門，成本總額也只依 `--cost-per-call` 明確提供的估值計算。

**重大決定可以開評審團,不是問一個人。**`arbitrate` 通道**預設關閉**——
評審團每評審每輪燒一次額度,所以做成選配。要用就在 `routing.local.yaml`
寫 `arbitrate: vote codex,claude,grok -`,或跑設定選單,從
codex/claude/grok/gemini 自選 1-4 個評審。開了之後,同一個問題丟給每個
評審,意見並排回來,由發問的主控模型當主席下裁決。檔位欄填 `2` 開辯論輪
——每個評審看完整個評審團的意見,只針對分歧互駁。進階使用者可用
`exec` 廠商換成自己的閘門:`arbitrate: exec /路徑/腳本 -`,腳本收
`MODE WORKDIR EFFORT PROMPT_FILE OUTPUT_FILE`、把裁決寫進 `OUTPUT_FILE`
(見 `scripts/runners/run-exec.sh`)。

退出碼:`2` 用法錯誤(包含廠商值不合法,或指定廠商不在該通道)、`3` 通道已關閉、
`4` 候選鏈沒有可用 CLI,或指定廠商已設定但其 CLI 不可用、
`5` 第一輪成功評審太少、`6` 第二輪沒有任何反駁成功、`86` 拒絕巢狀派工、
`87` 等鎖逾時、`124` 整體任務逾時;
其餘直接透傳工作端自己的退出碼。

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
- **sysops**：每次派工明示選用，開放代理工具、檔案與網路存取；永遠不是通道預設值，任務須列明可執行操作。

CLI 省略 `--workdir` 時預設為呼叫端目前目錄；任務書仍應明示工作目錄。MCP `route`／`dry_run` 的 work 介面則另行要求明示 `workdir`。

Codex 與 Claude 的三種模式使用不同政策。Agy advise／sysops 使用獨立的每工作階段原生設定，不替換訂閱認證；Agy 1.1.27 work 已以四個經驗證工具及原生終端沙箱完成限定的新建／續接驗收：工作目錄內讀寫、修改、編譯及越界寫入拒絕通過。外部暫存／快取讀取也受限；每次啟動重寫明示設定，不宣稱設定全程不可變。另一次正式 work 即時／FIFO 兩輪驗收已通過前輪讀回、越界寫入拒絕及正常關閉，來源保持不變。Grok advise 使用原生工具允許／拒絕規則；Grok 1.0.13 的完整一次性 `plain` 路徑已驗證原生關鍵字搜尋、抓頁及寫入拒絕，使用內部網頁工具 ID 與每筆工作的 MCP 就緒狀態隔離，不關閉掛鉤。若 `CONTEXT_MODE_MCP_SENTINEL_DIR` 已設為非空值，會在呼叫模型前明確回報衝突，不覆寫原設定。原生子程序網路隔離僅支援 Linux，因此 macOS Grok work 預設仍保留閘門；Grok 即時模式仍須明示 sysops，此次 advise 結果不擴張到其他路徑。OpenRouter 維持僅 advise；其餘供應商不自動納入這份四供應商契約。證據範圍見[日期化執行驗收表](docs/model-capabilities-2026-09.md#f-mode-runtime-gate-2026-09-06)。

macOS 上的 Grok work：操作者可以只在 `routing.local.yaml` 加上 `option.grok-macos-work: unconfined`，啟用**沒有隔離**的單次 work。預設關閉；關閉時，macOS 的 work 候選鏈會略過 Grok。開啟時 `doctor --strict` 會失敗。詳見[選項、風險與 Grok 工人必用的任務書範本](docs/grok-unconfined-work.md)。

## 🔒 內建安全機制

- **禁止巢狀派工** — 工作端不得再往外派(`OMNILANE_DEPTH` 守衛,退出碼 86),
  杜絕 AI 叫 AI 的額度連環燒。
- **Codex 排隊鎖** — 同一目標目錄的 codex 派工自動序列化(鎖以正規化後的
  workdir 為鍵);崩潰殘留的鎖以擁有者 PID 偵測後安全接管。
- **看門狗** — 每個工作端跑在 `timeout`/`gtimeout` 之下,兩者皆無時退到
  perl-alarm 後備(原生 macOS 就是這情況),卡死的 CLI 不會掛整晚。
  上限作用於**每次 CLI 呼叫**,優先序由高到低:`--timeout SECONDS` > 單一通道
  `OMNILANE_TIMEOUT_<LANE>`(通道名大寫、`-` 換成 `_`,如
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
  像 fubon-autotrade 規模的完整深度審查,建議先從
  2–4 小時(7200–14400 秒)起跳,單次呼叫看門狗可先設 30 分鐘;這只是建議值,
  不會寫死成預設。
- **背景工作生命週期** — `--background` 的工作端跑在自己的 process group,
  呼叫端退出也不受影響;被殺會落盤退出碼,`jobs.sh status` 會報 `dead`
  而不是永遠顯示 `running`。
- **完整任務傳輸** — 純 API 目標收到全文；供應商回報模型上下文超限時，結束碼為 2。Claude、Codex、Grok、Gemini 與 vote 超過傳輸上限時，將全文存入工作目錄的 `.omnilane-tmp/job-<UUID>/`，改送含位元組數與 SHA-256 的檔案指標。原生交接與 `--inherit` 使用相同位元組檢查，其餘目標超限則拒絕。所有層級都有 1,048,576 位元組的失控輸入防線，這不保證模型讀得下全文。預演不建立任務檔，只在任務會改走檔案時列出層級。暫存檔與純 API 請求內文逐位元組保留 stdin 任務，含尾端換行；參數形式的任務照 main：讀任務檔的 runner（Codex、Grok、exec、純 API）會收到 `task.txt` 補上的那個換行，以單一 CLI 參數傳送的 runner（Claude、Gemini、OpenCode、Kimi、Qwen）與即時首訊息則去掉尾端換行。目錄權限 0700、檔案 0600，每個工作或討論串回合結束即清除，即時追訊檔保留至關閉。投票第二輪只有模型意見可縮短。詳見[任務傳輸](docs/task-transport.md)。

## 📬 即時信箱

單次呼叫的 `--timeout` 涵蓋整個常駐工作階段，完成一輪不會停止或重設計時。Claude、Gemini 只有在所有已送出輪次都取得供應商 SUCCESS、且有可用輸出時，才將已回答後的逾時視為成功，輸出末尾標示 `closed by per-call timeout after Ns; last turn completed`；Gemini 尾端的取消錯誤不會推翻已完成輪次。仍有未回答輪次時保留結束碼 142，標示 `CALL_TIMEOUT`，`jobs.sh stats` 同時計入 `failed` 與 `call_timed_out`。讀完回答請儘快用 `jobs close ID` 關閉；一次性的背景工作可用 `--single-shot`。

即時信箱是常駐背景派工，不是一次性派工。Claude 與 Gemini 保留 `--background` 自動使用即時信箱的既有行為；Codex 與 Grok 預設維持一次性派工，只有明示 `--background --live` 才啟用。派工者能補傳指示，並負責用 `jobs.sh close ID` 收尾；閒置上限或設定的整體工作逾時（`--job-timeout`）仍會使工作結束。

```bash
scripts/dispatch.sh --background --vendor claude hard-judgment "檢查逾時測試失敗的原因"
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

`omnilane goal` 是工頭式工作台帳。迴圈由呼叫端負責，也就是開啟目標的代理工作階段或終端機前的人：派出一份工作，從完成信箱或 `omnilane jobs wait` 收回結果，判斷下一份工作，再重複執行。工作數與秒數預算預設都不設上限；只有傳入 `--budget-jobs N` 或 `--budget-seconds S` 時，才會啟用對應的硬上限。omnilane 只負責記帳；每次 goal dispatch 前會檢查呼叫端設定的上限與預設啟用的重複失敗熔斷器，工頭關閉目標時才彙整報告。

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
omnilane goal note "$GOAL_ID" "結帳整合測試已通過"
omnilane goal close "$GOAL_ID" --summary "結帳整合已穩定"
```

更新中斷後，失敗次數會從持久化工作紀錄重建，不會重複計數。`goal close` 只在報告寫入成功後關閉目標；若寫入失敗，修正錯誤後可重試關閉。

目標忙碌時會顯示唯讀的鎖定擁有者診斷，並維持結束碼 75。不會自動移除鎖定；紀錄中的 PID 無法證明擁有權，因此復原前仍須人工確認。

目標狀態與報告會如實顯示 `dead` 和 `missing`，不再誤稱仍在執行。工作狀態證據不可用或不一致時顯示 `unknown`，不捏造結束碼或失敗次數。各工作秒數仍是派出後的經過時間，並非實際執行時間；目標預算不變。每份未完成工作各做一次最多兩秒的本機狀態查詢。

正常清理已完成工作的檔案後，目標仍保留已驗證的結束碼、完成時間與截至完成的經過秒數。狀態與報告會另標示 `artifacts=missing`。沒有已記錄完成結果的工作仍維持遺失或未知，清理不會產生虛構的結束結果。

目標派工會先持久化意圖並預留一個工作名額，再以一次性的領取紀錄，在啟動前綁定意圖與產生的工作 ID。`spent_jobs` 仍計算已記錄工作；`reserved_jobs` 表示尚未釐清的提交。未釐清或損壞的台帳會阻擋新派工與結案。對帳只修復紀錄，不啟動工作、不捏造結束碼，也不重試結果不明的提交。

使用執行緒的目標派工，其 stdout 只輸出確切的工作 ID；驗證 ID 後，對應的執行緒通知會顯示在 stderr。直接背景派工仍保留原有的「通知加工作 ID」stdout 格式。

`goal dispatch` 會啟動背景工作，不支援 `--dry-run`；該選項會在目標狀態變更前被拒絕。若要預覽路由，請直接使用 `omnilane dispatch --dry-run [options] LANE "TASK"`。 直接預覽不會繼承目標的工作目錄；需要時請傳入 `--workdir DIR`。

目標預算紀錄必須使用 JSON 整數，不接受布林值或數字字串。選用上限仍是 `null` 或 1..999999999；計數器必須非負且位於支援的數值範圍。無效欄位會在更新台帳或派工前被拒絕。工作目錄路徑不支援定位字元、回車、換行或 NUL；一般空白與 Unicode 仍受支援。

派工報錯或結果遺失時，先查看 `goal status` 再決定是否重新提交：再次執行相同指令仍會建立新意圖，因此保證的是每個意圖最多啟動一次，而不是所有相同指令自動去重。對帳需要有效的既有工作 PID／結束碼證據；若在對帳前清掉證據，預留名額會保持未釐清。已完成對帳的目標歷史不受清理工作檔案影響。舊目標仍可讀取，不會自動回收過期鎖定或恢復結果不明的意圖。

背景工作開始收尾後，HUP/TERM 不會改寫已選定的結束狀態。完成通知會略過已消費紀錄，每次提示最多傳送十筆，包含無法讀取紀錄的通知。

目標狀態存放在 `$OMNILANE_HOME/goals/<goal-id>/`。用 `goal status` 可查看預算用量、熔斷次數，以及每份工作陸續寫入的中繼資料與結束狀態。`goal close` 會寫入 `report.md` 並印出路徑。單一而且作法明確的工作直接派工即可；有傳入預算旗標時，該上限是硬限制，不代表保證完成。

## ❓ 常見問題

<details>
<summary><b>這些訂閱我全都要有嗎?</b></summary>

<br/>

不用。每條通道都是候選鏈,派工時採用本機實際裝了的第一個候選。只有一份訂閱時,
整張表會收斂到那一家;整條鏈都沒有的通道自動關閉,不會報錯。跑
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
<summary><b>0.63.0 在困難通道怎麼排 Fable 5.2、Carbon、Opus 5.5 與 Sol？</b></summary>

<br/>

快照 `aa-v5.0.1-2026-11-13-v2`（AA Intelligence Index v5.0.1）在六條價值通道前段完整採用 `scripts/aa_rebaseline.py value` 鏈，未入選的計分列則依原本相對順序留在備援尾段：

- **`hard-judgment`：** Claude Fable 5.2 xhigh（62 分；需 Claude Code 2.1.321 以上）在 HLE（0.689）、Briefcase analytical Elo（1927）、CritPt（0.357）皆為整條鏈最高，後接 Fable 5.2 medium 與 low；第一個 Codex 列 GPT-6.1 Sol xhigh（第 9 順位）分別為 0.526、1691、0.317。
- **`hardest-coding`：** Gemini 4 Carbon（High）（60 分；Terminal-Bench 4.0 0.618，AA 跑一次指數約 $2,020）與 Carbon（Low）（54 分）排在價值前段最前，第 3 順位為 Claude Opus 5.5（high）（52 分；未驗證 Carbon 的主機首選）。Fable 5.2 xhigh（Terminal-Bench 0.616、SciCode 0.656，跑一次指數約 $11,742）排在十個價值列之後的第 11 順位備援首列，後接第 12 順位 GPT-6 Astra xhigh（約 $3,746）與第 13 順位 Opus 5.5 xhigh（約 $4,766）。
- **其餘重排價值通道：** GPT-6.1 Sol（xhigh）（52 分）領頭 `bulk-mechanical`，Claude Sonnet 5.5（xhigh）（50 分）領頭 `taste-final`，Gemini 4 Carbon（Medium）（58 分，其次 Opus 5.5 high）領頭 `ui-draft`，GPT-6 Astra（medium）（52 分）領頭 `long-context`；Astra xhigh（55 分）維持 `consult` 第一。Carbon 與 Hydrogen 均須通過 `omnilane resign` 主機傳輸驗證。各通道改前改後對照與完整量測數值見 [`docs/reports/aa-lane-rerank-2026-11-13.md`](docs/reports/aa-lane-rerank-2026-11-13.md) 與 [`docs/model-capabilities-2026-09.md`](docs/model-capabilities-2026-09.md)。

</details>

<details>
<summary><b>為什麼通道都不用 <code>max</code>？</b></summary>

<br/>

推理檔位依任務選，不預設越高一定越好。2026-11-10 重排後，包括
`hardest-coding` 在內，沒有任何通道的鏈放 `max` 列：每條通道都以價值優先排序，
而 `max` 最貴、增益很小（Fable 5.2 的 max 是 65 分，xhigh 是 62 分）。要用
`max` 仍可用 `--effort max` 明確指定；顯式 `--model`／`--effort` 永遠覆蓋這些
通道路由預設。

</details>

<details>
<summary><b>通道首選的 CLI 沒裝會怎樣?</b></summary>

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
操作，例如服務管理，才逐次選用，永遠不是通道預設值。
工作端也不能再往外派——深度守衛會用退出碼 86 拒絕巢狀派工,一道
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

預設通道配置依據 Artificial Analysis Intelligence Index v5.0.1 快照
`aa-v5.0.1-2026-11-13-v2`（操作者 2026-11-14 核准），由 2026-11-10 的 85 個 AA
模型頁加上 2026-11-13 的 4 個 Gemini 4 Hydrogen 模型頁合併而成（75 列實測計分，另
23 列只限明確指定的衍生上限不進車道）；六條價值通道前段依這些分數與各通道自己的量測採用
`aa_rebaseline.py value` 鏈，v5.0.1 不再計分的列直接拿掉，不沿用舊分數
（[重拍報告](docs/reports/aa-rebaseline-2026-11-13-v2.md) ·
[全車道重排報告](docs/reports/aa-lane-rerank-2026-11-13.md)）。這些是意見不是定律——
設定選單和 `routing.local.yaml` 就是讓你不同意用的。完整工作筆記(含各評測的
但書)見 [`docs/model-capabilities-2026-09.md`](docs/model-capabilities-2026-09.md)。

## ⚠️ 已知限制

- **Antigravity 的 print 模式工具呼叫在現行 CLI 版本不穩定**(可能被拒或
  回無效引數)。long-context 通道的設計本來就是「把內容貼進任務」的長文
  整合,不受影響;要*讀取 repo* 的諮詢請用 claude/codex 候選。
- **Grok 推理強度：**明確指定的 `low`、`medium`、`high`、`xhigh` 會透過 `--reasoning-effort` 傳給 CLI；`-` 使用 CLI 預設值。請求的組合仍須有完全相符的評分與本機傳輸驗證。

- **非 Git 的 Codex work 仍受支援。** 部分 Codex CLI 版本可能在 Git worktree
  外卡住，因此上面的自動保險絲會限制這個情境並清掉受監工的程序群組。Omnilane
  不會自動執行 `git init`，也不要求使用者建立 repo。

## ⬆️ 升級注意：舊版本啟動的工作

`jobs close` 與 `jobs cancel` 必須先由 `ps` 確認程序啟動時間符合 `pid.start` 或 `inbox.holder.pid.start`，才會傳送訊號。舊版本的工作沒有這些檔案：PID 仍在使用時，兩個指令不傳訊號並回傳 1。用 `ps -o lstart=,command= -p PID` 核對；確認確實是該工作程序後，才由你手動用 `kill -USR1 PID` 關閉，或用 `kill -TERM PID` 取消。若是其他程序，保留它；原工作已消失時，可手動把工作目錄移到垃圾桶。PID 已不存在時沿用原行為；舊工作的 `status`、`wait`、`rm` 仍依 `kill -0` 判斷。升級後新啟動的工作不受影響。

上述操作與 `jobs wait`、`jobs rm`、`dispatch` 需要可用的 `ps`。macOS 沙箱可能禁止 `/bin/ps`，因此會拒絕執行，派工即使有 `--caller-context` 也不會啟動；已有結束碼或已記錄 PID 經 `kill -0` 確認不存在時，仍可回答。請在一般終端機執行，或依你的權限機制核准沙箱外執行；不能讀取 PID 不代表程序已死。

若啟動時間檔無效且 PID 存在，`status` 顯示 `unknown (invalid start time file)`，`wait`、`cancel`、`close`、`rm` 都拒絕操作；先用上述 `ps` 指令核對。若活著的 PID 啟動時間與紀錄不同，視為其他程序：`status` 顯示 `dead (worker gone, no exit recorded)`，`cancel` 顯示 `not running`，不干擾該程序，並在標準錯誤提供比對指令。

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
