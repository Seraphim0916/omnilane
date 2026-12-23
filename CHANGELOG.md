# Changelog

All notable user-visible changes are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and releases use
semantic version tags.

## [Unreleased]

## [0.67.0] - 2026-12-23

### Added

- **有用 Claude Code 的主機，升級後請執行 `omnilane resign --vendor claude`**：執行前，車道會跳過 Claude Opus 5.6 與 Sonnet 5.6，其他模型照常派工；其他 CLI 不必為這次升級重新探測。先用 `omnilane resign --check --vendor claude` 看會送出幾個請求，這個指令本身不送請求：Claude Code 裝在 `~/.local/share/claude/versions` 時約 11 個（含重試最多 31 個）；用 npm 或 Homebrew 安裝、首次設定後沒更新過時，35 列會全部重測，約 36 個（含重試最多 106 個）。
- Claude Opus 5.6 與 Sonnet 5.6 已加入評分表與設定選單，各有五檔（`max`／`xhigh`／`high`／`medium`／`low`：Opus 65／62／61／59／59，Sonnet 59／57／54／49／46）；使用這兩款模型的對話現在可以派工。
- 新增 `benchmarks/hard-workloads.tsv`（23 題），以 npm 安裝時執行 `omnilane workload-suite --suite "$(npm root -g)/omnilane/benchmarks/hard-workloads.tsv"`；摘要另列原始分數。
- `omnilane workload-suite` 新增 `capability` 層十六題（八組成對題目），內建題庫共四十五題。

### Changed

- 2026-12-22 依 AA v5.1 重排五條車道。`hardest-coding` 首選 Claude Opus 5.6 high，`hard-judgment` 與 `consult` 首選 Opus 5.6 xhigh，`bulk-mechanical` 首選 GPT-6.2 Sol high。`fast-agentic` 在 Opus 5.6 low、Sonnet 5.6 low 之後，依序採用 Helium Medium、Low，再接 Sol medium。其餘七條順序與評分政策不變。[指標與離線重算方式](docs/reports/aa-rebaseline-2026-12-22.md)
- 沒裝任何供應商 CLI 且沒有可用車道時，`omnilane doctor` 改為失敗並回傳 1，同時寫出下一步。
- `resign --init` 送出任何請求前先檢查 `ps` 與完整的 Perl；`omnilane doctor` 新增 `prerequisites` 檢查，缺少 Python 3.9+、`ps` 或完整 Perl 時列為失敗並回傳 1。
- Python 無法啟動、過舊或未安裝時，`route`、`whoami`、`resign`、`subscription` 等指令只印一行，原因與下一步和 `omnilane doctor` 相同。
- 沒裝任何可用 CLI 時，拒絕訊息直接說明；`doctor` 把從未設定的供應商合併成一行，`--json` 也合併成一筆；`--vendor agy` 提示改用 `gemini`；重複執行 `--init` 會指出加裝 CLI 的指令。
- 安裝器會提示 PATH 與缺少的工具。
- 請在沒有工作執行時升級；自己存的 `--caller-context` 檔案要重新產生，因為評分快照已更換，舊檔會被拒絕。
- 退回 0.66.0 時，若在 0.67.0 執行過 `omnilane resign`，請把升級後第一次執行留下的備份 `~/.omnilane/transport-contracts.local.json.before-resign-<日期>-<時間>` 複製回 `~/.omnilane/transport-contracts.local.json`；否則 0.66.0 讀不懂新檔，會拒絕所有派工。
- 五份 README 重寫快速上手，補上預期結果、名詞、費用、重試上限與 npm 移除方式；四份譯文補齊 `resign` 結束碼與模型名稱檢查，並更正 20 小時重試規則。

### Fixed

- 完成首次設定後，可以再加裝第二家 CLI：`local.sh` 寫死覆蓋檔路徑時，`omnilane resign` 的冒煙測試不再改讀舊檔而失敗。
- npm 套件補上 `subscription detect` 與 `native-context --install` 所需的設定檔。
- Linux 的系統時鐘被校正後，`ps` 顯示的啟動時間可能差一秒，`jobs cancel`、`jobs close` 與 `jobs status` 會把仍在執行的工作當成別的程序而不處理。現在 `pid.start` 在原本的時間後面另記開機識別碼與 `/proc/<PID>/stat` 的啟動刻度，並以刻度比對；PID 被別的程序重用時仍不會送出訊號。舊版留下、沒有刻度的紀錄，時間完全相同時照舊處理；差一秒時無法確定是不是同一個程序，指令會說明原因，不送訊號，也不刪除任何東西。在 Linux 上退回舊版之前，請先讓執行中的工作跑完或取消，因為舊版讀不懂新的紀錄。macOS 行為不變。
- Grok 讀到無法載入的掛鉤設定時，會在 stderr 多寫一行「Hooks loaded with N errors. See /hooks or grok inspect.」；`omnilane resign` 不再因此把 Grok 判為失敗。只有在 stderr 只有這一行、結束碼為 0、輸出中有正確的計費模型，而且 Grok 的回答本身含有預期的代號時才接受，該行會保留在證據裡；其他 stderr 內容照舊判為失敗。既有證明不受影響；先前因此失敗的列需要重新探測。
- Claude Code 在 macOS 套件目錄（`versions/bundles/<版本>/claude.app`）內更新後，不再每一版都要重新核准位置。先前核准的是某一版的完整路徑時，請執行一次 `omnilane resign --trust-origin claude`，之後同一位置的更新沿用這次核准；簽署者與識別碼照常檢查。先前核准的是舊的 `versions/<版本>` 位置時，也要執行一次；這個指令須在互動式終端機執行，並親手輸入確認字串。
- 未設定 `LANG` 和 `LC_ALL` 時，即使已設定 `LC_CTYPE`，Homebrew Bash 5.3 仍可能當掉，導致派工被誤拒（「ps cannot read process start times here」）；已修正。
- `workload-suite` 可讀取 Codex 的 token 用量，W03 也接受物件與陣列寫法的時間區間。
- 派工遭拒時，若候選清單太長，首行會省略部分原因，保留 `Next:` 後的完整指令。

## [0.66.0] - 2026-12-20

### Added

- 新增 `omnilane workload-suite`：二十九題真實工作題分兩層——`smoke` 十九題（修錯、重構、寫測試、維運診斷、設定審查、長文問答、台灣用語、資料擷取、程式審查、規劃等，用來確認供應商能做實際工作）與 `hard` 十題（心算程式輸出、對全部日期驗證的正規表達式、唯一解排程謎題、文件字串與程式碼不符的三處缺陷、16 KB 日誌計數、三跳查詢、六步連續編輯加算術、十二步相依順序、台灣用語改寫，用來分辨模型檔位），每題有確定性檢查，用來核對路由表的車道選擇在實際工作上是否成立。預設為乾跑（只解析路由、印出各供應商預計的真實請求數＝題數×重複次數）；真跑必須明示 `--run`、`--max-items-per-vendor` 與 `--out`，`--tier` 選層、`--repeats 1..5` 重複並回報每題通過次數（例如 2/3），平行度上限 2，每個供應商最多 100 次請求，走一般 `dispatch.sh` 路徑（降階上限與額度預檢照常生效）。定位為路由煙霧／回歸檢查，不是排名證據（校準時最便宜的 Claude 檔位幾乎全過）。需要執行模型所寫程式的題目只在 macOS `sandbox-exec` 沙盒內跑（無網路、不能 fork 或執行其他程式、只能寫暫存目錄，另有 CPU、檔案大小、記憶體上限），沒有可用沙盒就回報 `unavailable` 並在送出任何請求前停止；通過必須由測試程式印出帶隨機 nonce 的結果行，提早結束不算通過；Ctrl-C 立即停止排程、取消進行中的工作並寫出部分結果（結束碼 130）。寫測試題（`tests-slugify`）不執行模型寫的測試檔，只讀取其中字面的 `assertEqual(slugify("…"), "…")` 檢查值，由評分程式自己拿去比對正確與四個錯誤實作；記憶體上限改以每數毫秒讀取實體用量（含壓縮頁）監看。既有 `omnilane benchmark` 與 `benchmarks/workloads.tsv` 不變。[說明](benchmarks/README.md)
- 新增 `omnilane subscription detect|show|set|plan [--apply]`：偵測各供應商的訂閱方案、記錄使用者宣告的檔位，並依實際持有的訂閱規劃本機路由。方案資料隨附於 `config/subscription-tiers.json`（含來源、價格、模型與額度池類別）。不加 `--apply` 不寫任何檔案；套用時先備份、可預演、失敗自動還原。宣告的檔位名稱只接受 `[a-z0-9_]+`；`routing.local.yaml` 是符號連結時 `plan --apply` 會拒絕（結束碼 3）；宣告的檔位蓋過偵測結果時會明示（`--json` 欄位 `declared_overrides_detected`）。
- Gemini Helium 四個檔位進評分表：XHigh 55、High 50、Medium 40、Low 25。Helium 在十一條啟用車道中作為備援，`consult` 與 `live-search` 把 XHigh 排在 High 前面；每台主機仍要先有該選擇參數的傳輸證明才能派工。舊的 Hydrogen 備援保留。
- GPT-6.3 Astra 進評分表（`max`／`xhigh`／`high`／`medium`／`low` 為 61／59／58／54／39），成為 `consult` 車道首選，並加入其他車道的備援鏈。

### Changed

- 車道證據稽核（2026-12-14 操作者補核准，原話「補核准」；變更已於 2026-12-06 合入 main 並生效）：依 `aa-v5.0.2-2026-12-01-v1` 重排三條車道的順位，其餘九條不變。fast-agentic 把 GPT-6.2 Sol medium、low 移到最前，hard-judgment 把 Gemini 4 Argon high 提前，long-context 加入 GPT-6 Luna xhigh。逐車道證據與評級見 `docs/reports/lane-evidence-2026-12-06.md`。
- 評分表重定基準到 Artificial Analysis Intelligence Index v5.1，快照 `aa-v5.1-2026-12-19-v1`（70 列計分、115 列未計分、7 列僅供比較、74 個別名）。操作者 2026-12-19 指示，原話「派工去更新AA跟把omnilane路由重排」。**升級後請在每台主機執行 `omnilane resign`**：快照換版後要更新傳輸證明，執行檔沒變的列沿用舊證據，只探測沒有證據的新列。和 `0.65.0` 相比有五條車道換首選：`hardest-coding` 改為 Gemini 4 Carbon（High）、`triage` 改為 GPT-6.1 Terra（low）、`consult` 改為 GPT-6.3 Astra（xhigh）、`long-context` 改為 GPT-6.2 Sol（high）、`fast-agentic` 改為 GPT-6.2 Sol（medium）；其餘車道首選不變。逐車道依據見 `docs/reports/aa-rebaseline-2026-12-19.md`。
- `--validate` 與 `omnilane configure set` 對模型名稱的檢查分三類：評分表對得上的選擇參數照常接受；不精確的名稱（目錄別名如 `sonnet`，或少了檔位的模型名）判 `FAIL inexact-model` 並提示完整寫法；評分表沒有列的模型只給 `WARN unregistered-model`、結束碼 0，互動選單會多問一次確認（預設否）。沒有評分表資料的執行器（`exec`、`vote`、OpenAI 相容）不檢查。`--validate` 可在前後加 `--aa-policy FILE`。
- `omnilane list` 會把旗標傳下去：`--defaults` 生效，`--json` 與 `--defaults` 順序不拘；來自 `routing.local.yaml` 的車道在行尾標 `# local`，隨附車道的輸出不變。
- `omnilane whoami` 在 Claude 桌面版尚未寫出呼叫者資料時會先重試，再回結束碼 75。

### Fixed

- agy 1.6.0：不再產生已失效的 `unsandboxed(*)` 權限規則（agy 1.6.0 會忽略這類規則並在 `stderr` 警告）；指令拒絕規則與終端機沙盒保留，私有政策改為整份替換，續接時不會留下舊規則。
- `omnilane verify` 以實體檔建立本機 Claude 連結，發行內容不含符號連結。

## [0.65.0] - 2026-12-02

### Added

- 派工時自動重新釘選：`omnilane route`／`omnilane dispatch` 遇到過期的供應商（`cli-changed`、`runner-changed`），只要簽章者與安裝來源仍在已核准範圍，會先就地重新釘選覆蓋檔再決定是否拒絕：不發任何模型請求、保留 `.before-carry-*` 備份、在 `stderr` 印一行後繼續派工。必須同時通過：未關閉（`--no-auto-repin`、`OMNILANE_AUTO_REPIN=0`，或已設 `OMNILANE_AA_OVERLAY_SHA256`）、取得主機 `resign` 鎖、既有原始證據與 `probe-manifest.json` 完整、新執行檔通過與 `omnilane resign`（不帶 `--approve`）相同的簽章者／來源閘門與 `--version` 檢查；任一不過就照原樣拒絕，覆蓋檔不動。唯讀指令（`--dry-run`、`--json`、`--explain`、`--list`、`--validate`、`doctor`、`resign --check`）不會觸發。[說明](docs/transport-overlay.md)
- 新增 `docs/UPGRADING.md`：日常命令列工具升級說明與 `v0.63.5` 以前的版本說明；已列入 npm 套件與 Antigravity 發版清單。

### Changed

- 首次設定體驗：沒有覆蓋檔時，拒絕訊息的下一步改為 `omnilane resign --init`（拒絕與結束碼不變）；`resign --init` 在第一個探測前先印出全部供應商的預計總請求數（估計值），各家預算行改為英文在前、中文在後；`omnilane help` 與 `install.sh` 顯示首次步驟（五種語言）；第一次加入某家 Developer ID 簽章的命令列工具時，指引改為兩步驟說明（`TRUST <vendor> <team>` 親手確認不變），首次信任時印出簽署者；重簽成功後多印一行「可派工／待處理／未安裝」總結。
- 五語系 README 精簡：只留最近三版（`v0.65.0`、`v0.64.0`、`v0.63.5`）的版本說明，`v0.63.4` 以前的版本說明與升級指南移到 `docs/UPGRADING.md`。

## [0.64.0] - 2026-12-02

### Added

- Claude Mythos 5.2 可依實際推理強度辨識呼叫者。五檔分數逐檔比照 Fable 5.2，標記為估計值。指定 Mythos 為目標時，每台主機須取得該模型的傳輸證明。[分數與核准依據](docs/reports/claude-mythos-5-2-scores.md)
- 新增版本化領域強度中繼資料與投影（`g11` T1），並拒絕同一觀測值出現衝突分數。
- 新增 `omnilane resign --reprobe-selector CONFIG_ID` 以單獨重測明確失敗的選取器，跨快照變更僅重驗受影響項目並保留已通過證明。
- 新增獨立 Antigravity 外掛打包腳本與結構／閉包測試（`scripts/build-antigravity-plugin.py`、`scripts/antigravity-release-files.txt`）。

### Changed

- 命令列工具換版、執行器（runner）改動、探測引擎改版，只要來源仍在已核准範圍，`omnilane resign` 與每日排程改為就地重新釘選，不發任何模型請求；該家已驗證的列照常可派，標成「沿用自前一版工具、待派工確認」。每次真實派工完成後，依探測同一套證據讀實際模型：相符就記為確認；不符就停用那一列、這次結果不交回；讀不到模型就維持待確認。Claude 與 Grok（`modelUsage`）、Codex 工作模式（rollout）、Gemini（`cli.log`）可確認；Grok 單次派工改向命令列要 JSON，成功時 `out.txt` 內容與原本純文字輸出逐位元組相同；失敗時寫入錯誤物件帶的部分回答（依 Grok 文件）。Grok 單次呼叫逾時（結束碼 124、142、143）不再重跑同一題，逾時時不留部分答案（原本純文字模式會留下已印出的部分；只有 Grok 在被停下前來得及印出結束物件時才留得到）；回應裡除了要求的模型（或其 `-build` 計費名）還出現別的模型時，這次結果不交回，該列維持待確認。想整家重驗可用 `omnilane resign --vendor VENDOR --full`。簽章者或安裝來源改變仍須操作者核准。[說明](docs/transport-overlay.md)
- 派工確認補強：確認程式本身出錯時，結果照常交回、該列維持待確認，但會記下來，`doctor` 與 `resign` 顯示警告，直到該家下一次派工判定完成；已被拒的列不再同時算成已確認；不符紀錄已寫成、只有帳本寫不進去時，訊息改說「拒派已記錄」；名為 `*` 的紀錄檔會讓全部列暫停，`doctor` 改為點名那個檔，不再說成目錄讀不到；Grok 呼叫被 TERM 停下（結束碼 143）時訊息寫「被停止」，不再寫「逾時」；拆分程式失敗時不留暫存文字檔。英文 README 改正「執行檔一換就要整家探測」的舊說法。[說明](docs/transport-overlay.md)
- 派工分數更新至 Artificial Analysis v5.0.2。115 個既有識別碼中有 9 列整數分數變動，影響 24 組呼叫者與車道的第一個可選目標。[逐列比對](docs/reports/aa-rebaseline-2026-12-01.md)
- 取消指令保留硬連結正式輸出與來源標記；macOS 持續整合拆分為並行作業並加上嚴格彙總閘門（#212）；五語系 README 同步對齊。

### Fixed

- 修正 Codex 探測異常錯誤形狀解析、`configure.sh` 強制覆寫（`mv -f`）、`doctor` 傳輸警告與可選 UI 說明。

## [0.63.5] - 2026-11-19

### Added

- 已核准的 AA 快照 `aa-v5.0.1-2026-11-19-v2`：共有 88 列實測、22 列推導分數、68 個別名與 3 列比較資料。Gemini 4 Neon 的 high 60、medium 55、low 44 參與評分；Neon XHigh 61 與 Hydrogen XHigh 54 僅保留比較，因 agy 拒絕這兩個選取器。
- `aa_rebaseline.py merge --base` 支援同版追加新模型，保留舊抽取資料、來源與回填證據。

### Changed

- 十一條啟用車道在 Hydrogen high 後加入 Neon high 作為備援；Hydrogen 與 Neon XHigh 不進派工、別名或傳輸探測目標。十二條車道的首選及 `value` 輸出維持原樣。升級後請在每台主機執行 `omnilane resign`，更新本機傳輸證明。

## [0.63.4] - 2026-11-18

### Added
- **OpenAI GPT-6.2 Astra (`gpt-6.2-astra`) and GPT-6.2 Sol (`gpt-6.2-sol`)** in AA v5.0.1 snapshot `aa-v5.0.1-2026-11-18-v1` (approved 2026-11-18; 86 measured rows + 1 proxy + 21 upper bounds = 108 scored, 60 unknown, 1 reference, 66 aliases). Scores five measured reasoning efforts each (`max`/`xhigh`/`high`/`medium`/`low`; both models reject `reasoning.effort: "none"`): **GPT-6.2 Astra** at **62 / 62 / 60 / 57 / 46** (`score_raw` `62.14 / 61.56 / 60.09 / 57.00 / 45.65`, `$8/$40` per 1M input/output tokens) and **GPT-6.2 Sol** at **57 / 56 / 55 / 53 / 41** (`score_raw` `57.26 / 55.74 / 54.89 / 52.68 / 40.55`, `$2/$10` per 1M tokens). Adds both selectors to `scripts/configure.sh`, `scripts/lib/build_overlay.py`, `docs/aa-model-coverage-2026-09-05.json` and `config/transport-compatibility.json` while retaining all existing GPT-6 / GPT-6.1 configurations.

### Changed
- **Lane updates on `aa-v5.0.1-2026-11-18-v1`:** `scripts/aa_rebaseline.py value` moves three value-lane heads — `hardest-coding` to **`codex gpt-6.2-astra xhigh`** (score 62, Terminal-Bench 4.0 `0.641` within `0.02` of Carbon high's `0.652` at `$2,484` vs `$5,333`, keeping Carbon high/low at #2/#3 for ceiling 54–61 and `--vendor gemini`, and placing `gpt-6.2-astra low` at ceiling 46), `bulk-mechanical` to **`codex gpt-6.2-sol medium`** (score 53, TB4.0 `0.561`, `3.1` min/task, `$405` vs GPT-6.1 Sol xhigh's `0.540`, `9.9` min, `$718`), and `long-context` to **`codex gpt-6.2-astra xhigh`** (`mlcrOverall` `0.378` within `0.02` of GPT-6 Astra medium's `0.383` at `$2,484` vs `$2,638`, keeping `gpt-6-astra medium` at #2 for ceiling 52–61 and placing `gpt-6.2-sol low` at #3 for ceiling 41–51). Purpose-ordered `consult` upgrades its Codex lead to **`codex gpt-6.2-astra xhigh`** followed by `gpt-6.2-astra high` and `gpt-6-astra xhigh`. `hard-judgment`, `taste-final`, `ui-draft` and `fast-agentic` retain their heads while GPT-6.2 HLE, Briefcase analytical/presentation Elo, Sol MMMU-Pro and per-effort TTFT remain unpublished in AA v5.0.1, adding the scored non-max GPT-6.2 rows to their fallback chains. Hosts must run `omnilane resign` after merging (`docs/reports/aa-rebaseline-2026-11-18.md`).

### Fixed
- **CI Python matrix parallelism and real-browser test gate (#202):** drops `max-parallel: 2` so the Python 3.9/3.12/3.14 matrix runs in parallel, sets `PLAYWRIGHT_BROWSERS_PATH` at step level outside isolated `HOME`, and requires `FrontendBrowserBehaviorTests` (`OMNILANE_TEST_REQUIRE_BROWSER=1`) to run at least one unskipped browser test rather than passing when zero browser tests execute.
- **`skills/omnilane/SKILL.md` lane-position notes:** aligns per-model rank notes for Gemini 4 Carbon (`#2`/`#3` in `hardest-coding`), GPT-6.1 Terra (`#3`/`#6` in `bulk-mechanical`), Grok 4.7 (`#16` low fallback in `taste-final`, `#5` in `consult`, `Opus 5.5 low` in `hard-judgment` and `GPT-6.1 Sol low` in `bulk-mechanical` at ceiling 35), and Claude Opus 5.5 medium (`GPT-6.1 Sol medium` non-Ultra fallback in `ui-draft` at ceiling 48) with `routing.yaml`.

## [0.63.3] - 2026-11-17

### Changed
- **AA v5.0.1 snapshot `aa-v5.0.1-2026-11-17-v1` (approved 2026-11-17):** scores **Gemini 4 Argon Medium** (`gemini/gemini-4-argon-medium`, Antigravity selector `gemini-4-argon-medium`) at **48** (`score_raw` 47.60), replacing its 2026-11-13 conservative High bound of 50 and tightening `gemini/gemini-4-argon/low/unspecified`'s upper bound to 48 (76 measured rows + 1 proxy + 21 upper bounds = 98 scored, 60 unknown, 1 reference, 64 aliases). `scripts/aa_rebaseline.py value` places `gemini-4-argon-medium` at #2 in `ui-draft` (ceiling 48–57, right behind `gemini-4-carbon-medium`, keeping existing non-Ultra rungs directly behind it); in `hardest-coding` it sits right after `gemini-4-hydrogen-high` in the Gemini tail (#33, ahead of `gemini-3.8-flash-medium`) rather than #5 so `--vendor gemini` callers at ceiling 50–53 continue selecting `gemini-4-argon-high` (50) while ceiling 48–49 reaches `gemini-4-argon-medium` (48). Refreshes AA's 50% API price cut on Gemini 4 Carbon and Argon (`$4/$20` → `$2/$10` per 1M tokens) and newly published `mlcrOverall` (`0.211`) on `gemini-4-hydrogen` (xhigh), with same-version `briefcaseBreakdown` subfields filled from the 2026-11-13 v5.0.1 extract where AA's live pages omit them. Hosts must run `omnilane resign` after merging (`docs/reports/aa-rebaseline-2026-11-17.md`).

## [0.63.2] - 2026-11-15

### Fixed
- **Cancellation and whole-job timeout now stop replacement helpers.** A helper can start a replacement while it handles TERM. The supervisor now rescans the exact job marker for up to two seconds (`MARKED_CLEANUP_SECONDS`), sends TERM to each pass's marked processes, and makes a final KILL pass. A KILL requires the same PID and start time in a fresh marker scan, so a reused PID is left alone. Previously a replacement born during TERM handling was counted as remaining and left running. `reaped` now counts distinct process identities seen during cleanup, replacements included, and `remaining` is the last observation; a failed listing or a continuously forking job is never reported as quiescent.
- **An interrupted supervisor no longer leaves a stale cleanup count.** Before the first cleanup TERM the supervisor atomically records `reaped=unknown remaining=unknown`, and the final observation replaces it. If the supervisor is killed during cleanup, `status` keeps `unknown` instead of an out-of-date count. `unknown` means the cleanup count is not known, not zero.

### Documentation
- README: new "Verify cleanup after cancellation or whole-job timeout" section describing the cleanup window, the identity-checked KILL, and how to read `leftovers.reaped` and `leftovers.remaining` for a job.

### Tests
- `tests/test_job_env_marker_reap.py` covers a killed supervisor that must keep `unknown` counts, cancellation that reaps a replacement started after TERM (replacing the test that expected such a replacement to stay running), and three timed-out jobs that each leave six replacement helpers, eighteen in all, with an unrelated control process left alive.
- `tests/test_inbox_reader_release.py`: the release-marker test retried only by waiting for a marker that exists for at most about five seconds, so a slow machine could miss the window and fail after 60 seconds. The test's `rm` shim now leaves a witness when the marker is removed, and a missed window is retried (up to five attempts). The final assertion that the marker does not outlive the worker is unchanged. No production code changed (#197).

## [0.63.1] - 2026-11-15

### Changed
- **Antigravity Desktop caller identity is now labelled with its provenance.** The model is still read from the conversation's latest persisted `executor_metadata` row (protobuf path `10.1.28`), and the existing refusals for missing or malformed data are unchanged. Provenance printed by `omnilane whoami` and dispatch now reads "latest persisted row for this conversation; current-turn binding unverified". The persisted row is host-reported metadata and does not prove which turn is calling, so concurrent turns or an unflushed mid-session model switch remain known limitations.
- Caller-context files written from Antigravity Desktop carry an `identity_source` block (`kind: antigravity-executor-metadata`, `conversation_id`, `selection: latest persisted row for this conversation`, `model_field: 10.1.28`, `current_turn_binding_verified: false`). The block is validated field by field on read; any other shape is refused.
- Desktop caller-context files are scoped per conversation (`<model-id>--antigravity-desktop--<conversation-uuid>.json`), so they never overwrite a CLI context or another conversation's context for the same model and effort. CLI context paths are unchanged.

### Tests
- New contract tests run against the live 98-row policy (75 measured, 23 derived or authority-ineligible rows) and pin the Antigravity Desktop provenance and refusal invariants.
- Synthetic protobuf varint encoders in the tests refuse negative, boolean and out-of-range (beyond unsigned 64-bit) inputs.

## [0.63.0] - 2026-11-14

### Added
- Explicit-only Antigravity Orchestrator selector `gemini-pro-orchestrator-g1-pro`: proxy ceiling 54 derived from max(Argon high 50, Hydrogen xhigh 54), not an AA measurement. Snapshot `aa-v5.0.1-2026-11-13-v2` retains all 75 measured scores and adds one proxy plus 22 lower-effort upper bounds. Bounds use the minimum scored higher effort of the same vendor/model; unknown models without such a source still fail closed. Derived rows never enter the value pool or lane chains. Host transport proof is required even for the human exemption; the probe plan includes Orchestrator and all bounded selectors.
- **Antigravity Desktop caller identity** (`antigravity-desktop`). `omnilane whoami`, `native-context` and dispatch now recognise a caller running inside an Antigravity Desktop conversation: the process chain must reach `/Applications/Antigravity.app/Contents/Resources/bin/language_server` whose direct parent is `/Applications/Antigravity.app/Contents/MacOS/Antigravity` (exact `realpath` match, never short process names); only `ANTIGRAVITY_CONVERSATION_ID` (a standard UUID, consistent across the current process and the direct child) is kept from the initial environment, and the model is read from that conversation's `~/.gemini/antigravity/conversations/<uuid>.db` (`executor_metadata`, protobuf path `10.1.28`). Only measured, authority-eligible Gemini rows are accepted; non-Gemini models in Antigravity are refused. The trust level matches Codex's `CODEX_THREAD_ID` plus rollout file: host-self-reported, not tamper-proof. Run `omnilane` as the only command of the tool call (no `;`, `&&`, `|`, subshell or `VAR=value` prefix; use `env VAR=value` if needed). The latest persisted `executor_metadata` row is assumed to match the active turn; concurrent turns or an unflushed mid-session model switch are known limitations. `agy` CLI still exposes no sub-agent tool. See `docs/native-executor.md` and `docs/reports/agy-desktop-identity-2026-11-13.md`.

### Changed
- **All value lanes are re-ranked against the complete AA Intelligence Index v5.0.1 extract (`docs/reports/aa-v5.0.1-extract-2026-11-13.json`).** The six value lanes (`hardest-coding`, `bulk-mechanical`, `hard-judgment`, `taste-final`, `ui-draft`, `long-context`) now place the full `scripts/aa_rebaseline.py value` chain first, followed by their remaining scored cross-vendor fallbacks in their prior relative order. **`bulk-mechanical` changes its first choice from `codex gpt-6.1-sol medium` to `codex gpt-6.1-sol xhigh`** (followed by `gpt-6.1-sol high`, `gpt-6.1-sol medium`, `gpt-6.1-terra high`, `gpt-6.1-terra medium`), so callers at ceiling 52 and up reach `gpt-6.1-sol xhigh` while ceiling 48 keeps `gpt-6.1-sol medium`. In `hardest-coding`, `claude-opus-5-5 high` (score 52) is now the third rung directly behind `gemini-4-carbon-high` and `gemini-4-carbon-low`, so hosts without Carbon proof select `claude-opus-5-5 high` at ceilings 52 and up while `claude-fable-5-2 xhigh` remains first in the fallback tail. `coding-overflow` removes its three unscored tail entries (`kimi`, `qwen`, `opencode`, which remain explicitly selectable via `--vendor`), keeping `grok-4.7 high`, `gemini-4-argon-high`, `gemini-4-hydrogen-high` and `gemini-3.8-flash-high` before `off`. `fast-agentic` keeps its order while v5.0.1 publishes no time-to-first-token; `triage`, `consult`, `live-search` and `arbitrate` keep their purpose order, and all Grok rows stay in place. Stale `0.62.0` comments in `routing.yaml` claiming `--vendor gemini` never falls through within Gemini are removed. See `docs/reports/aa-lane-rerank-2026-11-13.md`.

### Fixed
- Re-sign probes preserve `USER`/`LOGNAME`, fixing false not-logged-in results in the probe environment with Claude Code 2.1.323 and later.

### Security
- Antigravity Desktop identity parsing is hardened against hostile conversation data: the model field at `10.1.28` must match a known `gemini-*` model in the local policy table, and malformed or unrecognised field text is never echoed in errors (including the `native-context --vendor` fallback to the host's statement); protobuf varints are decoded strictly as unsigned 64-bit (more than 10 bytes or overflow is refused) and field numbers are bounded; `executor_metadata` is read with `ORDER BY idx DESC LIMIT 2`, refusing `NULL` or non-integer `idx` and a duplicated maximum `idx`; SQL bounds `length(data) <= 262144` before the BLOB is materialised, and the model selector is capped at 128 bytes; the database is opened read-only (`mode=ro`) only as a regular, non-symlinked file owned by the current user; other environment variables (such as `ANTIGRAVITY_CSRF_TOKEN` and `ANTIGRAVITY_LS_ADDRESS`) are discarded without being persisted, printed or echoed.
- Derived or authority-ineligible score rows (the Orchestrator proxy and the lower-effort upper bounds) can never supply caller authority: identity resolution, the effort-unrecorded floor row, caller-context writes and the Antigravity Desktop path all refuse them.

## [0.62.0] - 2026-11-13

### Added
- **Gemini 4 Carbon** is now a scored, selectable model (snapshot `aa-v5.0.1-2026-11-12-v1`, approved by the operator on 2026-11-12). Google opened it to Google AI Ultra subscribers in Antigravity, and agy 1.5.5 lists Low, Medium and High for Ultra/ADC sign-ins. Select `gemini-4-carbon-high`, `gemini-4-carbon-medium` or `gemini-4-carbon-low` (scores **60, 58 and 54**) with `--vendor gemini --model …`, or pick them in the configurator. The selector strings are inferred from agy's effort-in-model-id convention and still need a host probe to confirm. The snapshot reuses the 2026-11-10 AA v5.0.1 capture; no other row changes.
- Carbon is placed only where the value rule puts it: **high, then low, lead `hardest-coding`** and **medium leads `ui-draft`**. Every other rung is unchanged, so a host that has not proven Carbon skips it and selects exactly as before, including a `--vendor gemini` pin without `--model`, which reaches Argon high (see Fixed). After upgrading, run `omnilane resign --vendor gemini` on a host with Ultra access to prove it.
- The human-operator exemption (`--operator-asserted-human`, the quick start's `OMNILANE_AA_OPERATOR_ASSERTED_HUMAN=1`) no longer dispatches Carbon without transport proof: lanes skip it and an explicit Carbon selector is refused with `runtime-mapping-unverified`. Other models keep the exemption unchanged.
- **Gemini 4 Hydrogen** is now scored and selectable (snapshot `aa-v5.0.1-2026-11-13-v1`, approved on 2026-11-13). Select `gemini-4-hydrogen-xhigh`, `-high`, `-medium` or `-low` (scores **54, 51, 41 and 27**; AA's unsuffixed Hydrogen page is xhigh) with `--vendor gemini --model …`, or pick them in the configurator; on 2026-11-13 agy 1.5.7 listed all four on the host that built this snapshot. The value rule places no Hydrogen row. **Hydrogen high joins every lane that lists Argon high, right after it**, so it serves hosts that cannot use Argon (Google AI Ultra only). It does not go first: after Argon, every `--vendor gemini` call Argon serves today still goes to Argon, and this placement is an operator decision, not a value pick. Adding Hydrogen changes no lane's first choice and no lane's first Gemini row; a pin selects Argon high wherever Argon is the first Gemini row the host and the caller can use (Carbon comes earlier in `hardest-coding` and `ui-draft`). Like Carbon, Hydrogen is never dispatched without transport proof, even under the human-operator exemption; run `omnilane resign --vendor gemini` after upgrading.
- The snapshot's capture `docs/reports/aa-v5.0.1-extract-2026-11-13.json` merges the 2026-11-10 pages with the four 2026-11-13 Hydrogen pages. No other row's score changes.

### Changed
- **Three-tier, lossless task transport replaces blanket over-limit refusal.** The six pure API vendors send the complete task; a provider context-length error (structured `context_length_exceeded` code or `context` type, or HTTP 400/413 naming a context or token limit, never HTTP 429) exits 2 with one line. File-capable Claude/Codex/Grok/Gemini/vote and native/`--inherit` workers receive a verified workdir file pointer above their byte transport limit; other targets refuse before job/thread/goal state. All tiers use a named 1,048,576-byte runaway guard, not an invented model token budget. Worker prefixes (including Gemini) and Linux single-argument limits are accounted for. Staged files and pure API request bodies keep a stdin task byte for byte; only the first live message receives an argument task without the newline `task.txt` appends, and a task sent inline as one CLI argument still loses trailing newlines, as before. `--dry-run` never stages and prints `task_tier`/`task_delivery`/`task_bytes`/`task_sha256` only for file delivery, so other previews keep their bytes; native plans carry `task_transport` only for file delivery. Normal, background, thread, live first/follow-up, goal and native paths share the policy. Private staged files and receipts have bounded job/turn lifetimes. Only model opinions in vote round 2 may be shortened; the original task is always preserved. Two runner files change: `run-openai-compat.sh` (no pure-API truncation; context-error normalization) and `run-vote.sh` (round 2 keeps the original question); their signed transport evidence must be re-probed on each host before rollout. See `docs/task-transport.md`.

### Fixed
- Agy work-mode custom agents are staged as private regular files, not symlinks that agy 1.5.7 does not discover. Exclusive no-follow creation, byte-for-byte SHA-256 verification, owned-leaf identity and hash-checked cleanup preserve policy ownership; changed or foreign files are preserved.
- `--vendor VENDOR` without `--model` or `--target-config` now falls back within that vendor the way an unpinned lane falls back across vendors. A row refused only for missing transport proof on this host (only `runtime-mapping-unverified`, `unknown-target-runtime`, `selector-pending-recheck`, `runtime-executable-changed` and `runtime-effort-discarded` at the `target-transport` gate) or only for scoring above the caller's ceiling (`target-above-effective-ceiling`) is skipped with one stderr line naming the candidate and the reason, and the lane's next row of the same vendor is checked; the dry-run `candidate=` line shows the row finally selected. Skipping never raises the ceiling. Without this, `--vendor gemini` in `hardest-coding` and `ui-draft` was refused (exit 3) on every host without Carbon proof, and for every caller below Carbon's score, instead of selecting Argon high. Other refusals (caller identity, unknown model name, invalid policy input) still stop at that row, a missing CLI still exits 4, the pin never crosses to another vendor, and an explicit `--model` names one row and never moves. Only when every row has a skippable refusal is the first refusal reported with exit 3; a non-skippable refusal (including `encoded-effort-conflict` and `ambiguous-runtime-mapping`) stops immediately and reports that row; with `OMNILANE_REFUSAL_JSON_ONLY=1` the skip lines are printed only once a row is selected, so a refusal keeps its shape.
- A ceiling refusal's retry hint ("Lane … has a target within this caller's ceiling") now names a score-qualified candidate from `eligible_lanes`, explicitly without guaranteeing transport availability or actual selection, instead of the lane's cheapest row; it named Claude Haiku 4.5 (score 7) to a ceiling-52 caller in `hardest-coding`.
- A persisted thread with a vendor pin may be refused on its next turn if changed host proof or caller ceiling selects a different model; the existing thread identity guard still applies.
- The installer now writes only a short routing reminder, replaces existing marked blocks in place without changing surrounding bytes, and keeps dry runs read-only. Full skill instructions and the plugin reminder remain separate.
- Keep row-local evidence integrity handling outside the release-pinned transport compatibility module, preserving its approved bytes and the existing origin-protection tests.
- Damaged evidence for a failed selector retired from the current score snapshot no longer blocks re-sign checks or repairs for other vendors. Maintenance retains the complete validation-time damage set separately from current-row diagnostics, while still refusing newly damaged failure evidence after validation.

- Missing or hash-mismatched raw probe evidence now invalidates only the overlay rows that cite it, including already-failed probes. Intact rows remain usable; affected rows are refused as unprobed. Re-verification revokes prior in-memory authority before rebuilding it. Refusals and doctor report the affected count and `omnilane resign --vendor <vendor>` recovery command. Re-signing probes the affected selectors again without reusing or re-sealing damaged output, including output for vendors not selected for repair; unverifiable failure timestamps cannot authorize unattended retries. A complete directory of recognizable replacement descriptors is rejected globally. Shared manifest integrity, overlay/schema/snapshot/engine checks, executable-origin gates and caller ceilings remain strict.

- Codex single-shot jobs classify exact `upstream_eof` / `upstream_error`
  connection cuts separately from task failures. Interrupted jobs exit 75 and
  retain the vendor exit and transport reason in status and receipts. Completion
  evidence preserves the available output and contradictory original exit;
  ordinary failures, cancellation and timeouts keep their original exits.
- Codex never resumes automatically in `work`, `sysops` or `advise`, including
  persisted advise threads. Removed the per-attempt guard and host-wide stable
  scan. A fixed, sanitised receipt explains the cut and prints the job's exact
  `omnilane jobs resume ID` command; file-changing modes explicitly explain why
  nothing was restarted. `--no-resume` remains a compatibility option.
- Explicit `jobs resume ID` checks only processes carrying that job's exact
  marker, listing PID and start time and refusing when any remain. It validates
  the original session and reuses the policy-checked dispatch/runner with a
  continuation instruction, never the original brief. It keeps the recorded
  route and mode (including sysops), existing authority ceilings and timeouts.
  It creates a new job record for the same vendor session; `jobs retry` retains
  its separate fresh-execution behaviour. Unavailable process inspection or
  invalid provenance/authority still refuses without starting a provider.

## [0.61.0] - 2026-11-11

### Changed

- **After upgrading, run `omnilane resign` once on each host.** Unchanged request-selector proofs carry over to the new score snapshot; new selectors and changed executables still need verification. Exit **60** means verified selectors have been installed while retained selectors are pending re-check and cannot dispatch. Use `omnilane doctor` to see what remains, then re-sign after the cause clears. An operator hold or an unprobed daily-verification gap still takes precedence with exit **20**.
- Model selection now uses the approved **Artificial Analysis Intelligence Index v5.0.1** snapshot dated 2026-11-10. It contains **68 scored configurations**: 63 rescored configurations and five new Claude Fable 5.2 configurations. The 73 configurations no longer scored by AA move to the unscored list instead of retaining obsolete scores. Run `omnilane list` to inspect your effective routes; custom routes, caller identities and explicit native model/effort declarations must use pairs that remain scored. Remove withdrawn pairs from `native-rows.json`, or use a supported worker that inherits the caller's actual runtime without claiming the lane's target model.
- **Claude Fable 5.2 xhigh** is now the first candidate for `hardest-coding` and `hard-judgment`; `long-context` starts with **GPT-6 Astra medium**. Gemini 4 Argon High moves to the Gemini fallback portion of `hardest-coding`. Other lanes are reordered against the new scores where applicable; `fast-agentic` keeps its order because this snapshot has no time-to-first-token measurements. Use explicit model/effort selection when the defaults do not fit your task.
- Vote panels now select **Claude Fable 5.2 low** (score 54) and **Grok 4.7 high** (35), replacing Fable 5.1 xhigh and the unprovable Grok 4.6 selector. The caller's ceiling must cover each selected voter; a caller that could reach the old Claude voter may no longer reach the new one. Update Claude Code before using that voter.
- Natural-language model aliases follow the remaining scored configurations: `Fable 5.2` is available; `Opus`, `Luna` and `GPT-6 Sol` now resolve only to their still-scored max row. The old `Sonnet`, `Sol`, `Gemini 3.1 Pro` and `Gemini 3.7 Flash` aliases no longer resolve to unscored families. Consult the skill's alias table before asking for an older family; an exact family match is not a substitute for an exact scored model/effort pair.

### Added

- **Claude Fable 5.2** is available at max, xhigh, high, medium and low (scores **65, 62, 62, 56 and 54**). Install **Claude Code 2.1.321 or later** to select `claude-fable-5-2`; its `fable` alias also requires that version. The configurator includes it, and the same score requirements apply when declaring native worker capabilities.
- **Gemini 4 Carbon** high/medium/low scores are included for comparison only. The bundled snapshot has no supported runtime selector for Carbon, so it has no dispatchable alias, probe or lane; use an available scored target instead. Existing Gemini-hosted Claude rows are rescored separately and still require their own runtime proof.
- **`omnilane resign --init`** performs first-time overlay setup from a human's interactive desktop terminal: probe, build, verify, smoke-test, record first-trust signers and register the overlay after backing up `local.sh`. It refuses an existing overlay, unattended/daily use and combinations that skip smoke testing or approve a source change. Changed, unsafe and locally self-signed executables are not silently trusted; follow the source-review instructions when initialization stops.
- Refusals now begin with one readable reason and a next command, followed by the existing JSON. Set **`OMNILANE_REFUSAL_JSON_ONLY=1`** if a script needs the previous output. Caller-identity diagnostics distinguish missing CLI ancestry, compound commands that hide Codex identity, missing model/effort flags and an unscored caller. Run `omnilane whoami` alone in a tool call; an unscored caller can use a supported inherited native worker, but ordinary lane routing remains refused until its exact pair is scored.
- Re-sign summaries include an **`attention` list** with a reason and next command for each held or incomplete vendor. Exit 20 now distinguishes missing CLI, login-session, executable-source, provider-verification and deterministic-probe problems. `installed: true` confirms that verified changes were installed even if other rows need attention. Approval, trust and loss-acceptance instructions explicitly identify the human who must run them in a terminal.
- Doctor and overlay-health report **carried-over and new/unprobed row counts** after a snapshot change. Inspect those counts before arranging new probes; a score-only change can reuse unchanged selector evidence without a provider call.

### Fixed

- Re-signing can install passing selectors even when siblings hit quota, login, rate-limit or network failures. A previously verified failed selector is retained as pending re-check for audit only; it never grants dispatch authority. `resign --check`, doctor and daily verification show the pending names and counts, and smoke tests select verified mappings only. Use `--allow-shrink` only as a human decision to discard retained mappings; it does not approve weaker evidence, an origin change or an unsigned executable.
- Unattended pending re-checks are bounded: the first two consecutive pending runs may retry immediately, and the third onward uses the **20-hour cooldown**. A recorded reset hint defers unattended retries until that time, including with `--retry-failed`. Interactive re-signing can retry retained selectors immediately; ordinary environment-failed rows retain their separate cooldown bypass through an interactive run or `--retry-failed`. Follow the diagnostic rather than repeatedly scheduling the same request.
- A wrong-model or wrong-effort result is always a conclusive failure, even if stderr also contains an unrelated authentication error. A pending selector with such a result becomes ordinary unproven evidence and stops automatic retries while recovered siblings can be installed. A deterministic failure or evidence-tier regression of a currently verified mapping still holds that vendor's old pin. Inspect the request and CLI/provider mapping with `omnilane doctor` before arranging fresh verification; `--retry-failed` does not override this finding.
- A full sweep whose first selector is unauthenticated now stops after **one probe** and preserves login guidance. Per-selector login handling begins only after at least one selector authenticates in that run. Sign in from a desktop terminal before retrying.
- A Claude probe that reports the correct model and a successful exit but omits the expected verification token gets **one additional attempt**. The first answer is preserved for diagnosis, and the result says whether the retry passed or both attempts failed. Other failures, including quota, login and model mismatch, do not use this retry.
- Failure records now retain the current run's failed probe output instead of allowing an older failed-output copy to overwrite it. Interactive recovery also refreshes an existing daily-status record, so doctor no longer repeats stale quota/login findings after recovery. Inspect the current run's evidence when diagnosing a held vendor; older originals remain in their prior evidence directory.
- The readable refusal keeps the original caller-identity explanation, gives explicit launch guidance for missing model/effort flags and redacts paths, e-mail addresses, account identifiers and token-like values. JSON output remains unchanged. Unavailable dry runs keep their explanation and exit **4**, rather than losing the useful reason.
- Initialization verifies the candidate with local settings loaded and checks that the saved overlay assignment is actually reachable without an inherited override. An unreachable assignment rolls back with exit **40** and prints the line to place before an early return; fix that location before retrying setup.
- Score-snapshot builds can copy a new row's transport shape from a still-scored sibling when the previous template lost its score. They also refuse to silently withdraw an existing scored row when its source page was never captured. If building a custom snapshot, supply the missing evidence before trying again; unscored rows are no longer retained in the probe list.

## [0.60.1] - 2026-11-09

### Fixed
- `jobs wait` with `--json` (before or after `wait`) now says that wait has no JSON mode and names the supported forms (`omnilane jobs wait ID [--timeout N]`, or polling `omnilane jobs --json status ID`) instead of printing the generic usage line. The exit status stays 2.
- `jobs wait` now reports when the waiter itself is stopped by SIGTERM, SIGHUP or SIGINT: `wait interrupted by SIGTERM before job ID finished; only the wait stopped, the job was not cancelled`. Before, a killed waiter exited with 143/129/130 and printed nothing, which looked like a wait that ended while the job was still running. Exit codes are unchanged. `wait` still prints nothing until the job reaches a terminal state or the timeout, so a background `wait ... | tail` produces no output while the job runs, and the pipeline reports `tail`'s exit status rather than the job's.
- `jobs close` measures its 11-second wait for the exit receipt on the monotonic clock. A system clock step (NTP step, manual change, wake from sleep) could end the wait at once with a false timeout, or stretch it far past 11 seconds. The whole-job and per-call watchdogs already used the monotonic clock. `jobs wait` and the 5-second waits in `jobs.sh` still count bash `$SECONDS`.
- The native JSON reader and refusal evidence own their file descriptor explicitly: the stream never closes it, the reader closes it exactly once, and a close error never hides the original failure. The origin policy reader closes its descriptor when the stream cannot be built.
- The origin policy reader now owns its file descriptor the same way: the stream is opened with `closefd=False`, the reader closes the descriptor exactly once, a stream that fails part-way through construction can no longer close a descriptor number that was already reused elsewhere, and a close error never hides the original validation or read failure (R135, origin_policy half).
- A malformed probe manifest in overlay diagnostics gives a controlled failure instead of a traceback, and integers too large to convert in `--host-rows` files are reported as a host-rows error.
- A local verification status file whose `pending` map holds a non-object entry is rejected as invalid instead of crashing.
- Tests: three `communicate()` calls in the `jobs close` tests are bounded, so a process that left close's group while holding its pipes fails the test instead of hanging it. Replayed regression tests C2-B361..B363, B381..B383, B399..B401, B408..B410, B417..B419, B426..B428 and B462..B464.
- Prompt truncation no longer splits UTF-8 characters. Over-cap prompts (for example 140000 bytes for Codex, 102400 for Claude and the first live message) were cut at fixed byte offsets, so a large Chinese task could reach the CLI as invalid UTF-8 and Codex refused it (`input is not valid UTF-8 (invalid byte at offset 98048)`). The head cut now moves back and the tail cut forward to a character boundary, in both `truncate_payload` (`scripts/lib/common.sh`) and the owned prompt copy in `scripts/lib/job-worker.sh`, which produce identical bytes. Caps are unchanged.
- Truncation is no longer silent: the marker now reads `--- TRUNCATED (original: N bytes, cap C, dropped D bytes) ---` (without the padding macOS `wc` added), and stderr gets `omnilane: warning: prompt FILE is N bytes, over the C-byte cap; dropped D middle bytes`.

## [0.60.0] - 2026-11-09

### Changed
- Clarify that local overrides take precedence when inspecting current lane candidates; the skill keeps only lane names and purposes, with `omnilane list` for resolved targets and `omnilane route --explain <lane>` for ordered candidates.

### Fixed
- Python 3.14: host rows (`--host-rows`), the origin policy, overlay diagnostics and dispatch refusal evidence now refuse JSON nested deeper than 256 levels with an explicit depth check (`scripts/lib/json_depth.py`) instead of relying on `RecursionError`. Python 3.14 measures C stack use rather than counting calls, so `json.loads` decodes nesting that 3.9–3.13 refused; the messages and fallbacks are now the same on every supported version.
- The same depth check now guards the AA registry and overlay reader, Codex rollout and Claude transcript/session reads used for caller identity, native protocol state files and the quota preview, and quota snapshots and decision/persist arguments. Over-deep input is reported as `invalid JSON input`, `rollout contains incomplete or invalid JSON`, a skipped transcript line, the launch-flag fallback, `invalid or inaccessible native protocol input/state` and `invalid-snapshot` respectively. `aa_retry` previously crashed with a traceback on deep input under 3.9–3.13 because it does not catch `RecursionError`; it now gets the policy error.
- `jobs cancel` and whole-job `--job-timeout` now also stop job processes that left the job's process group (for example a CLI helper started with `setsid`). Before, they kept running and writing after the job read `done`, and a `ps | grep <job id>` count of 0 did not show them. The job supervisor gives its worker a random `OMNILANE_JOB_TOKEN` (and `OMNILANE_JOB_ID` for people reading `ps`). After the group is stopped, `scripts/lib/job_marker.py` reads each process's environment as separate entries (macOS `KERN_PROCARGS2`, Linux `/proc/PID/environ`; never command text, so a marker that only appears as an argument, or a longer ID, does not match) and lists those holding exactly that token that started strictly after the job began (macOS: after the supervisor's microsecond clock reading taken before it forked the worker; Linux: after the supervisor's own start, in clock ticks), excluding the supervisor and all its ancestors. They get TERM; after a 1 s grace they are listed again and only a PID still listed with the same start time gets SIGKILL. A normal finish only counts such processes and leaves them running. The outcome is written to the job's `leftovers` file: `jobs --json status` adds `"leftovers":{"reaped":N,"remaining":M}` (`"unknown"` when processes could not be listed), and plain `status` appends `leftovers=M` only when M is not 0. `remaining` counts every marked process the last listing finds, including one started after the first listing (for example a replacement a helper starts when it gets TERM). When the marker scan fails, only the signals to marked candidates are skipped: the process group has already been stopped, and the job keeps its normal status (124 on whole-job timeout, 143 on cancel).
- Behaviour change: `dispatch` started from inside a job (a process carrying `OMNILANE_JOB_TOKEN` or `OMNILANE_JOB_ID`) first re-executes itself without those variables. A dispatch, background or not, is therefore never stopped by the cleanup of the job it was started from, and a supervised child job gets its own token; an unsupervised foreground child no longer carries the parent's token, so it relies on the parent's process group as before. Workers still refuse nested dispatch through `OMNILANE_DEPTH`; this matters when a process resets that depth.
- Runners: the per-call watchdog (`scripts/lib/call-timeout.pl`) returns 142 only when it saw the child still running at or after the deadline; a child that finished in time keeps its own status even when it is reaped late. Both non-live Gemini (agy) paths now run under the runner deadline, so a CLI that ignores `--timeout` cannot outlive it. Grok treats exit 125 as terminal instead of retrying, and the empty-output message reports the attempts actually made.
- `dispatch --thread` with an invalid name now says the first character must be alphanumeric.
- Completion wakeup shares one exit-code parser; the goal directory check closes its descriptor on failure; refusal evidence escapes lone surrogates; the quota preview owns its stream descriptor and a close error never hides the original failure.
- Known limits: macOS does not show the environment of platform binaries (for example `/bin/bash` or `/bin/sleep`) to other processes, so a detached helper that is a platform binary is not found; nor is a process that clears its environment before exec. Other platforms record `unknown`, and the regression tests run only on macOS and Linux. `python3` must be on the supervisor's `PATH`, otherwise the outcome is `unknown`. A PID can still be reused between the last listing and SIGKILL; the start-time check narrows that window but cannot close it.

## [0.59.0] - 2026-11-05

### Changed
- Prevent nested delegation in workers: disable Codex multi-agent tools on both single-shot and live paths, force `OMNILANE_DEPTH=1` into its tool-shell environment, and deny Claude's `Agent` and `Task` tools in sysops mode. All vendors receive the shared worker rules, including the first live turn.
- Codex work-mode jobs use private per-job temporary directories under the workdir's `.omnilane-tmp`, with `TMPDIR` and `TMPPREFIX` forwarded to tool shells. Cleanup verifies directory identities and preserves the shared parent; advise mode leaves the workdir untouched.
- `jobs cancel` refusal messages now report failed TERM delivery when neither kill call was accepted, consistently with `signal_sent: false`. Cancellation guard tests wait for explicit worker readiness and identify cleanup groups by their unique fixture root instead of the shared repository path. Their cleanup check now fails when `ps` fails or times out, and starts no listing once its deadline has passed, so it overruns the deadline by at most the grace given to its last listing.
- Behaviour change: `jobs cancel` checks a process group before it signals it. `dispatch` now writes a `supervised` file into the job directory whenever it starts the job supervisor (every background job, and foreground jobs with `--job-timeout`), and `cancel` sends TERM to the worker's group only when that file is present and a `ps -axo` snapshot shows that every process in the group descends from the recorded worker PID. Before SIGKILL it takes a new snapshot; if the group changed, or cannot be listed, it sends no SIGKILL and exits 1. The check narrows, but cannot close, the window between a snapshot and the signal: a process that joins the group in that window can still be signalled. Anything that fails the first check is refused with exit 1, no signal and no change to the job directory, naming the worker PID and saying to end the job from its caller: a foreground dispatch without `--job-timeout`, a foreground dispatch inside its caller's group (a script or an agent tool shell, with or without `--job-timeout`), a pipeline such as `dispatch | tee` whose group holds the other commands, a worker that `ps` lists without a positive process group (signalling group 0 would reach `jobs cancel`'s own group), and a live worker missing from the listing. A `ps -axo` that fails, hangs past 5s or cannot be bounded because `perl` does not run is refused the same way, but its message says to rerun `jobs cancel` outside the sandbox. A worker that exits between the identity check and the listing is answered `not running` (or `already finished`) with exit 0; after TERM it is recorded as 137 without SIGKILL. Before, a foreground cancel signalled the caller's group and ended the caller, its other work and `tee`. **Jobs started by an earlier omnilane have no `supervised` file, so `jobs cancel` refuses them, background jobs included;** let them finish or end them from their caller. `jobs --json cancel` is now accepted: a refusal or failure is `{"ok":false,"code":...,"signal_sent":true|false,"reason":...,"job":{"id":...,"pid":...}}`. With `signal_sent` false (nothing was signalled) the code is `unsupervised`, `shared-process-group`, `invalid-process-group`, `worker-unlisted`, `process-list-unavailable`, `ps-unavailable`, `invalid-start-time` or `older-job`; after TERM it is `group-changed`, `worker-unlisted-after-term`, `process-list-unavailable-after-term`, `ps-unavailable-after-term`, `invalid-start-time-after-term` or `not-terminated`, and `signal_sent` is true when `kill` accepted TERM for the group or the worker PID; it does not show that the worker received or handled it, and it stays false if both `kill` calls failed. A success is `{"ok":true,"job":{"id":...,"outcome":"cancelled"|"already_finished"|"not_running","exit_code":...}}`. The text answers that already existed are unchanged, except that a `ps` blocked after TERM no longer says that no signal was sent. A foreground `--job-timeout` job that leads its own group is cancelled with exit 137 and no completion receipt, because the TERM ends `dispatch` before it records an exit; the supervisor still stops the worker's session.
- Behaviour change: where a sandbox blocks `ps` (macOS `sandbox-exec` and `codex sandbox` both do), `dispatch`, `jobs close`, `jobs cancel`, `jobs wait` and `jobs rm` now refuse instead of acting, and name how to rerun: from a normal terminal, or by approving the unsandboxed run. `dispatch` starts no job there, even with `--caller-context`. A refusal of this kind means "cannot confirm", not "the process is dead". `jobs status` keeps answering there: `unknown (ps blocked)`, or state `unknown` with a `reason` field in `--json`, plus a warning on stderr. `unknown` appears only when a job has no recorded exit, `ps` is blocked, and `kill -0` does not say the process is gone: its PID is in use, or the probe is refused. It is not an end state: `jobs result` refuses it, `jobs recommend` does not count it as completed, `jobs prune` leaves it alone, and `jobs list --status running` lists it, marked `unknown`. A worker that has died still reads `dead` in `sandbox-exec` and `codex sandbox`, because `kill -0` answering "no such process" needs no `ps`, and a job with a recorded exit still reads `done`. Known limit: `jobs stats` does not count `unknown` in any column, so `sampled` can exceed their sum inside a sandbox.
- `tests/run.sh` prints one line where `ps` cannot read process start times, using the same check as `dispatch`. Counts and the exit status do not change: tests that start a job or check a job's process fail in such a sandbox, so run the full suite outside it.
- `jobs status`, `jobs wait` and `jobs cancel` treat a live PID whose start time differs from the recorded one as another process: they answer `dead (worker gone, no exit recorded)` or `not running`, and that process is left running. A note on stderr says so, with the command to compare the two.

- A job whose PID is gone is answered without reading its start file or running `ps`, so `jobs list` does not slow down on dead jobs. A dead job with a corrupt `pid.start` now reads `dead (worker gone, no exit recorded)` instead of `dead (invalid pid metadata)`, `jobs cancel` answers `not running` instead of refusing, and `jobs close` with a dead holder and a corrupt start file no longer fails at once. While the PID exists, or `kill -0` is refused, a job with a corrupt start file is not treated as finished: `status` reads `unknown (invalid start time file)`, `wait`, `cancel`, `close` and `rm` refuse, and `cancel` writes no exit status, even when the file is damaged or lost during its grace period. The message says how to check the PID by hand and how to remove the job if the PID went to another process.
- A `ps` that does not answer no longer holds a job or a `jobs` command for as long as it hangs. Queries give up after 5s and answer as if `ps` were blocked (`status` reads `unknown (ps blocked)`, `close` and `cancel` refuse). This holds when `ps` fails for the job's PID alone and still answers for other processes: only `kill -0` can show that a process is gone. Starting a job waits 30s and then fails, saying that `ps` timed out. Without a `perl` that runs there is no limit.
- Behaviour change: when a worker exits, removing its prompt copies now has a 1s limit, so the exit receipt still lands within the 11s `jobs close` wait. A `perl` supervisor kills the cleanup after 1s, leaves the copies in place and says on stderr where they are (`omnilane: prompt copy cleanup exceeded 1s; left DIR`). The limit covers the cleanup itself: starting `perl` and the messages `perl` writes are not inside it. Without `perl` the cleanup runs with no limit and says so on stderr.
- Behaviour change: the six OpenAI-compatible runners (`run-cerebras.sh`, `run-deepseek.sh`, `run-groq.sh`, `run-mistral.sh`, `run-openrouter.sh`, `run-zai.sh`) are now loaded directly: the worker runs `run-openai-compat.sh` itself with the vendor set, instead of the wrapper's `exec`. An over-long prompt is now shortened in its tracked copy, which is removed when the job ends; before, it was shortened through a new file and the copy stayed behind. A wrapper that does anything besides setting its vendor and calling `run-openai-compat.sh` still runs through its own `exec`, and copies it leaves are reported.

### Added
- Allow optional Codex provider headers on single-shot and live paths through `OMNILANE_CODEX_PROVIDER_BASE_URL` and `OMNILANE_CODEX_HTTP_HEADERS`, which must be set together. Validate the URL and string-header table while retaining ChatGPT authentication; the default provider is unchanged.
- Approved on 2026-10-28 by the operator: registry snapshot `aa-v4.3.2-2026-10-28-v1` registers the Claude models that Antigravity (`agy`, vendor `gemini`) hosts: `gemini/claude-opus-5-5-high` (54), `-medium` (51), `-low` (42), `gemini/claude-sonnet-5-5-high` (47), `-medium` (41), `-low` (36). Each reuses the AA v4.3.2 row of the native Claude config with the same model and effort; agy offers no xhigh or max, and agy's `gpt-oss-120b-medium` has no AA row, so neither is registered. 130 -> 136 scored, Gemini 9 -> 15. Every existing score and `routing.yaml` are unchanged; the new rows are reachable with `--vendor gemini --model claude-opus-5-5-medium` once `omnilane resign` has probed them. Every host must run `omnilane resign` after upgrading because the snapshot id changes. Details: `docs/reports/aa-rebaseline-2026-10-28.md`.

### Changed
- `resign --trust-origin VENDOR --team TEAMID` on an adhoc sample approves the whole team at that location, shown as `"identifier_family": ""`, and re-running it without `--team` on a verified factory sample binds the approval to the product. The READMEs now say so, the prompt says so before asking for `TRUST`, and `resign --check` and `doctor` repeat it for such a channel. What the source gate allows is unchanged, and other output is unchanged.
- Source gate: only a plain version in a signing identifier is normalized now. An identifier with any `-` or `+` annotation is kept whole, because no annotation can prove it is the same product: `vendor.1.2.3-beta` no longer covers `vendor.1.2.3-beta.bridge.4.5`, `vendor.1.2.3+decade1` or `vendor.1.2.3-dev` from the same team and location. **Behaviour change:** a CLI whose identifier carries an annotation, such as `vendor.1.2.3-beta` or `vendor.1.2.3-hotfix`, now stops at `identifier-changed` each time the identifier changes until you review it and run `omnilane resign --trust-origin VENDOR`; the refusal says so. Plain versions such as `vendor.1.2.3` to `vendor.1.2.4` still share a family, and identifiers without a version, including the four current CLIs', keep their approvals, so no re-signing is needed. **Known limit:** an existing `vendor.<version>` approval cannot show which identifier it came from, so it still passes plain versions even if it was granted to `vendor.1.2.3-beta`; the candidate must still match the team and location.
- The worker rules that every runner puts in front of a task (and that the first live message carries) now also say: Do not bypass an explicit permission or safety denial. A substitute that stays within the limit, a tool a hook directs you to, and unaffected authorized work may continue. If you cannot continue within the limits, report the exact error. The text lives in `OMNILANE_WORKER_RULES` in `scripts/lib/common.sh`, so single-shot and live workers of every vendor get the same sentences. It applies to new work only: later live messages do not repeat it and a job that has already started is not updated, which is the intended behavior.
- `json_escape` uses Python from 1024 characters and keeps the Bash loop for shorter input, when `python3` is missing, and when Python fails. Python is used only when Bash, at the time of the call, decodes text as UTF-8 or as one character per byte (C, POSIX, ISO8859-1); both paths produce the same bytes there. The check asks Bash how it decodes four sample byte strings instead of reading locale names, because a failed switch to an uninstalled UTF-8 name keeps the previous encoding. Other multibyte locales (Big5, GBK, GB18030, Shift_JIS, EUC-JP, EUC-KR, EUC-CN) always use the Bash loop, so their output is the same as before, but they get no speedup. Measured on a MacMini (bash 3.2.57, Python 3.13.13, `LC_ALL=en_US.UTF-8`, no other test suite running; each figure includes starting bash): 16 KB took 8.0 s before and 0.021 s now, 64 KB took 126 s before and 0.027 s now, and 256 KB did not finish within 120 s before and takes 0.087 s now. One Python call costs about 9 to 10 ms whatever the length; the loop takes about 54 ms for 1024 ASCII bytes. A single `dispatch.sh` call has a median of 0.600 s now against 0.603 s before (15 runs each).

### Fixed
- `goal status` reads delivered completions from `inbox/consumed` as well as the inbox, preserving completion times and result tails after delivery. Keep consumed records for 14 days from delivery instead of only the latest 200; document the retention period.
- Job reads recheck completion or removal that happens mid-read; `jobs wait` reports a removed job instead of a dead worker, and list/statistics skip removed jobs.
- Publish exit files atomically so readers do not see partial exit codes, and let `jobs cancel` preserve a worker exit recorded during cancellation instead of overwriting it with 137.
- Keep the original `task.txt` intact when runners shorten large prompts. Give every runner a working copy and remove only copies whose identity matches the worker's records on success, failure or shutdown; repeated signals cannot skip EXIT cleanup, and foreign replacements are reported rather than removed.
- Preserve non-zero exits from Bash 3.2 unbound-variable failures through cleanup traps in configure, goal, provider probes, workers and runners instead of reporting false success.
- During re-signing, distinguish Codex's own final login error from unrelated MCP errors, retain output from unprobeable runs, and detect authentication failures on stdout even when stderr contains unrelated warnings.
- Harden `stats self-exec`: reject out-of-range `--since` values with the usual usage error, exclude future records from the reporting window, read UTF-8 JSONL using newline separators only, and skip job metadata with a non-string executor.
- On Python 3.9/3.10, read Codex TOML strings, legal non-string settings, multiline values, dotted keys and arrays of tables without mistaking unrelated content for model settings. Report invalid Codex or Claude configuration shapes explicitly.
- Report missing retry metadata fields and other metadata errors directly, without mislabeling them as AA lineage failures or duplicating the diagnostic prefix.
- Pass non-object guidance JSON through unchanged instead of crashing while adding lane suggestions.
- Require completion-wakeup registry `schema_version` to be the integer `1`, rejecting booleans and floating-point equivalents.
- Skip non-object Claude stream events instead of failing result parsing, and preserve the original source-policy write error when temporary-file cleanup also fails.
- `jobs result` on a native job no longer holds `native.lock` while it writes, so piping a large result into a pager that is left open no longer hangs `jobs list`, `jobs wait`, `jobs status` or a later `jobs cancel` for that job. Reading a native job (`status`, `result`, `jobs list`, `jobs wait`) now takes no lock at all, because each transition replaces `native.json` in one step; `complete-native` and `cancel` still wait for each other. A stopped holder delays only those two.
- Source policy writes close the backup descriptor when opening its stream fails.
- `jobs close` and `jobs cancel` no longer signal an unrelated process that reused a recorded worker PID. `jobs close` sends USR1 and `jobs cancel` sends TERM and KILL to the whole process group, so a stale PID could end somebody else's work. Each PID file now has a `.start` file beside it holding the process start time, and a signal is sent only when `ps` reports the same start time. `status`, `wait`, `rm` and the receipt-writer probe in `close` compare it as well, so a reused PID no longer shows a dead job as running.
- A job that started before this version has no start time. `jobs close` and `jobs cancel` refuse to signal it while its PID is in use, and the message names the PID and how to handle it by hand. A dead PID behaves as before, and `status`, `wait` and `rm` keep their `kill -0` answer for such a job.
- When `ps` cannot run, `jobs` no longer treats the process as dead. It sends no signal and asks you to rerun outside the sandbox; this is reported separately from a process that is gone. `dispatch` refuses to start a job there, because a job with no recorded start time could never be signalled safely. If the start time cannot be recorded later, the job ends with exit 1 and the reason appears in `jobs result`.
- `jobs close` on a live job that is finishing on its own no longer fails with "live inbox holder is unavailable": the worker clears its holder PID before the supervisor records the exit status, so a close landing in that window now waits (within the same 11s deadline) for the recorded exit and reports `already closed (exit N)`. The close-deadline fixture gains a `finishing` case that holds the exit receipt until `jobs close` is observed polling for it, so every run exercises that window. With no receipt and no way to tell whether one is coming, close now fails after its 11s poll (about 11s in total) where it used to fail at once; if the process in the job's `pid` file, which writes the receipt, is already dead, close still fails at once (measured 0.03s). A holder PID file that vanishes between close's existence check and its read is treated the same way; a file that is still present but invalid still fails at once.
- `jobs close` that lands before the worker has written its holder PID no longer fails at once: it polls for the PID inside the same 11s deadline and signals it once it appears. Only a missing PID file is polled, and a PID is probed once: a PID seen dead, at the start or in the poll, is not probed again, so it cannot receive USR1 if it is reused during the wait. A reused PID receives no USR1: the start time check above applies both at the start and in the poll, and a PID with no start file is refused while it is in use. With a dead holder PID and a live receipt writer, close waits for the exit receipt and reports `already closed (exit N)` (measured 1.07s for a receipt at 1s). With no receipt, both a live writer and no `pid` file to check report `live inbox holder is gone` after about 11s instead of at once (measured 11.04s and 11.03s, was 0.02s); a missing holder PID file with a live writer reports `live inbox holder is unavailable` after the same wait (measured 11.04s). A signal sent late leaves the worker less than its shutdown budget, so close can still return 124 at 11s; the deadline is not restarted, and the message now says the worker is still shutting down and to run `jobs close` again.
- Live workers no longer die when a close signal arrives while they open the runner inbox (`Interrupted system call` under the `/bin/bash` 3.2 that dispatch uses), and no longer hang under any Bash when the runner never opens it. Such a job now ends within the close budget; a runner that exits first with a non-zero status keeps it, and one that exits 0 without opening the inbox now fails because the prompt was not delivered. A close before the inbox opens leaves a supervised runner to the job supervisor, so its workdir cleanup still runs.

## [0.58.0] - 2026-10-27

### Changed
- Approved on 2026-10-27 (by the controller, on the operator's request that day to add the new model): registry snapshot `aa-v4.3.2-2026-10-27-v1` adds OpenAI's GPT-6.1 Terra (released 2026-10-26; Codex and API ID `gpt-6.1-terra`). AA v4.3.2 scores six rows, none estimated: `codex/gpt-6-1-terra` (max, 48), `-xhigh` (45), `-high` (44), `-medium` (41), `-low` (36) and `-non-reasoning` (33); 124 -> 130 scored, Codex 57 -> 63. Every existing score and the ordering are unchanged. `routing.yaml` inserts Terra where `aa_rebaseline.py value` picks it: `hardest-coding` (xhigh, high, medium after GPT-6.1 Sol medium), `bulk-mechanical` (high, medium after GPT-6.1 Sol high), `ui-draft` (high after GPT-6.1 Sol high, low after GPT-6 Astra low) and `fast-agentic` (medium, low after GPT-6.1 Sol medium); no first choice changes. The configurator menu lists `gpt-6.1-terra`, and the probe plan covers its five reasoning efforts and `none`. Every host must run `omnilane resign` after upgrading because the snapshot id changes. Details: `docs/reports/aa-gpt-6-1-terra-evidence-2026-10-27.md`.

### Fixed
- Refusals: when the lane's cheapest target is reachable the gate keeps its own reason, missing scores no longer break the message, and `--vendor` callers are told when the lane has a reachable target. Refusal JSONL is split on LF only with single-line summaries, and an over-deep refusal record no longer stops later records from being parsed.
- `coding-overflow` uses the current Kimi and Qwen model ids.
- Codex live sessions validate their timeouts, reject mixed RPC envelopes, keep a completion that arrives before the start reply, scope their events and guard against PID reuse.
- Caller identity stops reading flags at `--`.
- Result normalization fails on an error result without text and keeps the JSONL separator.
- The job journal and the verification status file must carry version `1` as an integer; a verification status file whose root is not an object is rejected without being overwritten; deeply nested host-rows JSON raises `HostRowsError`.
- Approval times ending in `Z` are accepted on Python 3.9.
- Overlay diagnostics report read errors and parse errors separately and survive over-deep JSON.
- A native completion write removes its own file when write, flush or fsync fails.

## [0.57.0] - 2026-10-21

### Added
- `omnilane native-context --install [--harness codex|claude-code]`, run once from a terminal, records the model each harness's own configuration starts with (Codex `config.toml` model or active profile; Claude Code `settings.json` `env.ANTHROPIC_MODEL` or `model`) in `$OMNILANE_HOME/native-context/host/<harness>.json`, marked `source: host-config` and `caller_identity_verified: false`, with an install record of its sha256, size and mtime. Names that are not exact scored models go through the new `config/model-aliases.json` (`opus[1m]` → `claude-opus-5-5`, verified on claude 2.1.304); an unmapped name writes nothing and says which mapping is missing. It refuses to run inside a harness. When dispatch cannot read the caller and was given no `--native-context`, the inherited-worker fallback now uses the file of the harness named by its environment (`CODEX_THREAD_ID`/`CODEX_SANDBOX` or `CLAUDECODE`/`CLAUDE_CODE_ENTRYPOINT`; none or both is a refusal), only if it still matches its install record, and builds the capability context for this call's workdir and mode in memory, so a read-only Codex sandbox can use it. The handoff's `fallback.host_context` says `model_may_differ_from_session: true`. The record shows a change but cannot prevent one, since a model runs as the same user; this is accepted because an inherited worker never scores above its caller and completion is still checked against the stated model. `probe.py` and `probe_sweep.py` are unchanged.
- A lane dispatch refused only because the caller's identity could not be read (`missing-caller-context`) now falls back to the `--inherit` handoff when it carries a `--native-context` file that states the caller's model (`omnilane native-context --vendor V --model M --inherits-caller-runtime`). Stderr says "falling back to --inherit", and the handoff gains a `fallback` object with the lane and the stored refusal; it stays `satisfies_lane_target: false` and `caller_identity_verified: false`. There is no fallback for an explicit vendor/model/effort target, `--executor cli`, the CLI-only flags `--inherit` refuses, any other refusal code, or a file that does not state the model: dispatch never guesses an identity, because completion is checked against the stated one.
- Every lane refusal now prints one summary line after its JSON — `omnilane refusal: failed_gate=… code=… reason="…" quote="…" evidence=PATH` — and stores the refusal under `$OMNILANE_HOME/refusals/` (mode 0600; `OMNILANE_REFUSAL_EVIDENCE=0` keeps the line and skips the file). The JSON line is unchanged.
- `omnilane self-exec record --refusal PATH --reason TEXT [--lane L] [--task TEXT]` records a task the commander did itself, citing a stored refusal and its sha256 in `$OMNILANE_HOME/self-exec.jsonl`; it rejects a file that is not a refusal. `omnilane stats self-exec [--since 7d|12h|YYYY-MM-DD] [--json]` reports those records against jobs whose `meta.json` says they started in the window, with the self-exec share and counts by gate and code.

### Changed
- Operator-approved on 2026-10-19: registry snapshot `aa-v4.3.2-2026-10-18-v1`, built from the 2026-10-14 extract, puts `codex/gpt-5-4-mini` (24), `codex/gpt-5-4-mini-medium` (20, estimated) and `codex/gpt-5-4-mini-non-reasoning` (11, estimated) back in the scored table (121 -> 124 scored, Codex 54 -> 57). The score table follows what the vendor offers, not whether one ChatGPT account can call the model, so the 2026-10-02 retirement is reversed. No lane lists them and `routing.yaml` is unchanged. The configure alias and probe candidates return; hosts whose account gets HTTP 400 record the probe as unproven. Every other score and ordering is unchanged. The operator (Vincent) approved the snapshot on 2026-10-19, and every host must run `omnilane resign` after upgrading because the snapshot id changes. Details: `docs/reports/aa-gpt-5-4-mini-evidence-2026-10-18.md`.

### Fixed
- `omnilane native-context --install` now maps Claude Code's `sonnet` to `claude-sonnet-5-5`; MacMini's `settings.json` says `model: sonnet`, so its claude-code host file had not been written. Evidence, kept in `config/model-aliases.json`: the catalog built into claude 2.1.299, 2.1.302, 2.1.303 and 2.1.304 on both hosts reads `aliases.sonnet.default = claude-sonnet-5-5`, and the operator saw "Sonnet 5.5 (from .claude/settings.json)" on MacMini. That catalog maps the alias per provider (Bedrock, Vertex, Foundry and Mantle give `claude-sonnet-4-5`; Anthropic AWS and the gateway give `claude-sonnet-4-6`), so install now refuses for Claude Code when settings or the environment select a provider other than first-party.
- `docs/native-executor.md`: the paragraph on `omnilane native-context --vendor V --model M` had been run into the new fallback paragraph; it is a separate paragraph again.
- `omnilane resign` no longer reports working Claude selectors as `model-mismatch` when the host's Claude Code settings enable the server-side advisor tool. Since claude 2.1.304 the probed model sometimes consults the advisor even with `--tools ""`; the advisor model is billed too, so `modelUsage` names two models and the exact-match check fails. On 2026-10-20 this held `claude` on both hosts, and a different effort failed on each run (`claude-opus-5-5-high`/`-low`, then `-low` alone). The re-sign sweep now runs every Claude probe with `CLAUDE_CODE_DISABLE_ADVISOR_TOOL=1`, which the CLI checks before both the user's opt-in and the server-side flag. A Claude Code debug log shows the tool as enabled without the switch and absent with it, and nine probes of `claude-opus-5-5` at high, low and medium with the switch each billed only the requested model. The switch is set in `probe_failure.py`, not in `probe.py` or `probe_sweep.py`: those two files are hashed into every proof's engine contract, so editing them would invalidate every verified mapping on every host. Existing proofs stay valid. A hand-run full sweep (`scripts/lib/probe_sweep.py --root`) does not go through that wrapper; export the variable before running it.
- A held vendor no longer loses the record of why its probe failed. Re-sign copies the old evidence back over the new sweep so the rebuild stays honest, and that copy overwrote the failed probe's stdout, stderr and descriptor. Each configuration the sweep reported as failed now has this run's differing files renamed to `<name>.failed.<ext>` first, and the log names them. The overlay builder reads evidence by exact name, so these files never enter a proof.
- CI: `lint-and-smoke` runs on `ubuntu-24.04` instead of `ubuntu-latest`. `ubuntu-latest` became ubuntu-26.04 on 2026-10-20 and actions/python-versions has no Python 3.9 build for it, so the job failed within seconds on every pull request.

## [0.56.0] - 2026-10-18

### Added
- Add quota preflight before lane dispatch: fresh Codex weekly snapshots at or above the default 90% threshold reroute through the lane's existing candidates and all existing gates. Missing, stale or malformed snapshots remain unknown; explicit targets and existing thread continuations stay pinned. Save each decision in `quota-preflight.json`; without a compliant alternative, `hardest-coding` and `hard-judgment` refuse with exit 7 while other lanes retain their original route.

### Fixed
- Reclassify live per-call timeout exit 142 as success only when every sent turn has a vendor SUCCESS, the final success carries usable text after the last forwarded turn, and no later activity, queued input or forwarding failure remains. Preserve unsent input in `close-pending.jsonl` and retain failures for incomplete turns.
- Label exit 142 as `CALL_TIMEOUT`, include `call_timed_out` in job statistics, and warn when an automatically selected live session's idle cap cannot fire before its per-call timeout.
- Stop silently truncating Gemini tasks on print, thread and live paths. Reject tasks over 180,000 bytes on macOS and other non-Linux platforms, or 130,000 bytes on Linux, with rc=2 before calling agy; preserve the full input in `task.txt`. The limits follow 2026-10-18 measurements of agy 1.4.2 (truncation from about 192,000 bytes) and Linux's 131072-byte single-argument limit.
- Harden quota preflight with safe defaults for empty settings, absolute snapshot directories, bounded regular-file reads that reject symlinks and FIFOs, and atomic decision publication before job metadata. Treat failed snapshot reads as unknown without redispatching existing jobs.
- Record `missing-snapshot` instead of `invalid-snapshot` when the quota directory or `codex.json` is absent, so an unconfigured host is distinguishable from a broken snapshot; symlinks, FIFOs and malformed JSON still record `invalid-snapshot`, and both remain `status=unknown` without rerouting.
- Let Gemini (agy) advise read files outside the dispatch workdir via `read_file(*)` with non-workspace access, while denying reads under 14 credential and session roots; writes, commands, MCP and unsandboxed calls stay denied.
- Create `.test-scratch` before `mkdtemp` in `test_live_close_deadline.sh` and `test_jobs_close_deadline_floor.sh`, so either test can run independently in a clean checkout without `FileNotFoundError`.
- Report unmatched vendor/model/effort selectors as `unknown-model-name`, list the vendor's model aliases (including embedded effort suffixes), and suggest `omnilane list`; retain re-signing guidance for known models with unverified transport.
- Preserve transport diagnostics for known models with omitted effort, including partial mappings; detect conflicting embedded effort before verification. Scope suggestions to `target_config`, label them as registered names rather than dispatch approvals, and localize omitted/invalid effort and empty-vendor messages. Keep the deliberate `code=unknown-model-name` / `failed_gate=target-model-name` contract; verified plain models missing effort retain `unknown-target-runtime`. Restore the Grok missing-effort assertion and add a mutation-checked test of its `runtime-effort-discarded` guard.
- Retire native Grok 4.5/4.6 probe candidates, configure choices and transport carry; remove Grok 4.6 from lane chains and synchronize catalogs, menu indices and documentation without changing AA scores.
- Limit source-policy install-family version normalization to Claude, Codex and Grok installation suffixes, preserving version-like home and worktree names.
- Reap live-close runners in the parent shell with one deadline timer per entered phase; require immediate PID disappearance at close return and portable child STOP receipts, preserving close deadlines and data checks.
- Retire native Gemini 3.6/3.7 Flash high/medium/low choices from configure; exclude their rejected selectors from resign probes and transport carry while retaining AA scores and routing lanes.

## [0.55.0] - 2026-10-18

### Fixed

- Publish whole-job timeout exit codes after completion-receipt finalization, distinguish result receipts from controller exit, and verify natural shutdown with bounded polling. Keep `which-bin` read-only by disabling Python bytecode writes and retaining that restriction in offline test environments.
- Return false from first-use registration for invalid executable paths or origin policy files without recording trust.
- Print "not installed" instead of source-approval advice when a CLI cannot be found during re-signing; exit codes, pending marks and --check output are unchanged.

- Pass literal Developer ID requirements with the `codesign -R =...` form and distinguish requirement rejection from unavailable verification. Keep unchanged executable retries independent of source channels, and avoid blocked-source guidance for unchanged or absent CLIs.
- Limit `resign --check --json` executable digest display to the first 16 hexadecimal characters; integrity checks still use the full digest.

### Added

- Operator-approved on 2026-10-18: AA v4.3.2 snapshot `aa-v4.3.2-2026-10-14-v1` with Gemini 4 Argon (High),
  measured index 52.5606 (score 53), and refreshed Haiku 4.5 / GPT-oss 20B scores.
  Register the `gemini-4-argon-high` agy probe candidate, configurator entry and
  all eleven Flash-bearing lanes. Preserve the original defaults and non-Argon
  order in bulk-mechanical, triage, fast-agentic, live-search and coding-overflow:
  Argon sits immediately before Gemini 3.8 Flash for Antigravity-only hosts.
  Retain the other six lane placements, including missing-metric exceptions
  and vendor-pinned consultation.
  Synchronize the five README tables, skill, coverage and transport archive.
  Medium/Low remain unscored and unrouted; per-host proof is still required.
  The snapshot was approved by the operator on 2026-10-18, without host re-signing.
- Separate host-local source channels from transport proof. Developer ID checks require Apple's certificate chain, the approved team, product identifier and resolved installation family; approved local adhoc updates keep their independent location channel.
- Add interactive `resign --trust-origin VENDOR [--team TEAMID]`, `--trust-location VENDOR` and `--revoke-origin VENDOR KIND`. Preserve legacy adhoc trust without granting new trust on upgrade. First-use policy now covers Developer ID plus self-signed, script and no-platform-signature tools at their installation location; it takes effect with the phase-2 first probe, and no production code calls the interface yet. First-use trust is currently per vendor with no recorded identity, path or policy entry, not per host; phase-2 wiring will decide whether other vendors' existing records should block it.
- Show executable kinds, channels and source-specific bilingual recovery instructions in `resign --check` and doctor. Invalid, unsigned macOS and unverifiable files always stop; one-shot approval never records a channel. Trust remains host-local, backed up and separate from dispatch evidence.

## [0.54.0] - 2026-10-11

### Fixed

- Show each unproven configuration as a doctor warning in text and JSON, including requested/observed identity, failure class, reason, probe time, evidence paths and next steps; identify damaged evidence and explain backup restoration or explicit fresh probing without weakening retry or integrity gates.
- Fix a pre-existing evidence-laundering bug present in base `15d5c99`: missing
  probe verdicts are re-judged from raw request/response evidence against the
  source model and effort, never assumed successful, including snapshot carry.
- Anchor failed probe files and timestamp presence in the integrity manifest.
  Editing or removing both failure timestamps no longer bypasses the unattended
  20-hour cooldown; genuinely old records without timestamps remain retryable.
- Refresh expired evidence through the missing-row path, retain healthy proofs,
  and keep staged refreshes uninstalled until smoke completes. Conclusive
  model/effort mismatches point to diagnosis and never auto-retry. Reject rows
  simultaneously marked verified and unproven. Cover the surviving verdict-gate
  mutation and consolidate current upgrade/retry guidance outside historical
  release notes.

- Retry environment-failed transport probes without approving unchanged executables;
  unattended retries wait 20 hours per row, while interactive runs and `--retry-failed`
  retry immediately. Preserve failed-probe timestamps, retain conclusive mismatches,
  and show the exact retry command when dispatch is blocked. Failed or interrupted
  retries never verify a row or weaken signer checks.

### Changed

- Reuse unchanged request-selector proofs across packaged AA snapshots without
  running `resign`, writing the overlay, accessing a desktop session, or calling
  providers. Score/date-only changes use the new table's ceilings immediately;
  added or changed contracts remain unverified. Legacy overlays load through a
  release-pinned compatibility archive, with per-row source/proof audit metadata.
- New overlays record version 2 provenance. Probe files, duplicate rows, expiry,
  executable evidence, and the original overlay/compatibility pins fail closed.
- Transport refusals name the vendor, row, exact retry command, and desktop-login
  requirement. `omnilane resign --daily` (or `scripts/resign-daily.sh`) preserves
  nonzero failures in private local state shown by `omnilane doctor`, even without
  Telegram. Interrupted daily runs stay visible until a completed verification.

No automatic first-use provider probes, signer-policy changes, service install,
or host-local scheduler replacement is included in this phase.

## [0.53.0] - 2026-10-09

### Added

- Operator-approved on 2026-10-08: AA v4.3.2 snapshot `aa-v4.3.2-2026-10-08-v1`: five Claude Haiku 5.5
  effort rows, restored Sonnet 5.5 low, 120 scored configurations, and synchronized
  configurator, probe candidates, aliases and five-language lane tables.
- Offline `aa_rebaseline.py merge` combines saved page captures with per-field
  provenance and every conflicting observation. Model-own-page values win among
  populated fields; remaining ties use capture time, URL and page hash.
- Haiku 5.5 joins lower-ceiling coding, bulk, triage and taste candidates; Sonnet
  5.5 xhigh becomes the value-first taste primary. No Haiku fast-agentic promotion.
  The operator approved this snapshot on 2026-10-08. Anthropic's `claude-haiku-5-5` ID and all five
  effort levels were officially confirmed on 2026-10-08; host transport remains
  unprobed, and no host overlay was re-signed or deployed.

### Fixed

- `resign` leaves no lock file behind when the transport overlay is missing or
  unreadable. It exits 40 before acquiring the host lock, preserving the existing
  host-configuration error message.
- The `resign` smoke dispatch asks the cheapest verified row for a fresh three-digit
  sum instead of a verbatim string. `claude-haiku-4-5` refused "Reply with exactly
  the text …" as prompt injection, so the Claude smoke failed and every vendor in
  the run was rolled back although the probes had passed.
- Two `omnilane resign` runs on one host no longer overwrite each other. Each run
  stages from the live overlay it read at the start and installs minutes later,
  so the later install discarded the earlier one's re-signed vendors. A run that
  writes now takes an exclusive lock next to the overlay; a second one exits 50
  (`EXIT_BUSY`) without reading or writing. `--check` takes no lock.
- A second close signal that reaches a live worker while it shuts down (two
  `jobs close` calls, or a retry) no longer kills it with exit 158; the worker
  now ignores `USR1` instead of restoring the default action before exit.
- `jobs close` waits its full 11 seconds before giving up with 124. The
  deadline counted whole wall-clock seconds, so it could give up after barely
  10 seconds, too close to a stuck runner's 9.85-second shutdown budget.
- A foreground Claude or Gemini dispatch no longer opens a resident session.
  The caller cannot send follow-ups, and the session only closed on the idle
  cap or the call timeout, so a finished answer was reported as exit 124 after
  the full timeout. Foreground dispatch now runs single-shot; background
  dispatch keeps its auto-selected resident session.

### Changed

- `jobs rm` and `jobs prune --apply` move job directories to the trash
  instead of deleting them: one `omnilane-jobs-<timestamp>-<pid>` directory per
  run under `${OMNILANE_TRASH_DIR:-~/.Trash}`, with a `manifest.tsv` of job id
  and original path. Deleting them for good is left to the operator.

## [0.52.0] - 2026-10-03

### Added

- Operator-only `option.grok-macos-work: unconfined` in local routing enables
  single-shot Grok work on macOS without isolation. Off by default; work chains
  skip unsupported Grok candidates while explicit selection retains its refusal.
  Dispatch, dry-run, job metadata/inspection and completion notices disclose the
  exposure; list and doctor show the option, and strict doctor warns/fails when
  enabled. See [the operator guide and required worker brief](docs/grok-unconfined-work.md).
- `omnilane doctor` compares each harness's installed copy of the skill with the
  checkout and names the copies that differ, so a release that skipped the skill
  deploy no longer leaves agents on an old lane table unnoticed.
- Jobs whose worker PID is gone and that recorded no exit are `dead`. `jobs list`
  and `jobs status` share one observed state, `--status dead` selects them, and
  `stats`, `recommend` and `list --status running` no longer count dead,
  expired or never-completed native jobs as running.

### Changed

- Snapshot `aa-v4.3.2-2026-10-02-v2` retires `codex/gpt-5-4-mini`,
  `codex/gpt-5-4-mini-medium` and `codex/gpt-5-4-mini-non-reasoning` from the
  scored table: Codex returns HTTP 400, "not supported when using Codex with a
  ChatGPT account", although AA still lists the model. The rows are now unscored
  in `unknown_configs`; their configure alias and probe candidates are removed.
  Every other score and ordering is unchanged (117 -> 114 scored, Codex 57 -> 54).
  **Every host must run `omnilane resign` because the snapshot id changed.**
  Details: `docs/reports/aa-rebaseline-2026-10-02-v2.md`.
- Registry snapshot `aa-v4.3.2-2026-10-02-v1` on the 2026-10-02 AA capture (index
  version unchanged). Twelve GPT-6 Sol and GPT-6 Luna rows are re-scored, seven of
  them by one point. `grok/grok-4-7-low` is added to the registry only. AA withdrew
  `claude-sonnet-5-5-low`, so that row moves to `unknown_configs` and leaves
  `triage` and `bulk-mechanical`. **Every host must run `omnilane resign` once
  after upgrading.** Details: `docs/reports/aa-rebaseline-2026-10-02.md`.
- `fast-agentic` puts GPT-6.1 Sol low ahead of GPT-6 Sol low. The old order left
  the GPT-6.1 Sol low row unreachable: every caller that could reach it was
  served the lower-scored GPT-6 Sol low first.
- CI now runs the behaviour checks on macOS alongside Linux (routing smoke, strict doctor, Python and shell unit tests); the job prints which Bash it used.
- `jobs close` waits up to 11 seconds (was 10), which now includes the
  supervisor's final process-group cleanup; a stuck runner is budgeted at 9.85 s.
- The skill tells the commander what a `--mode work` worker cannot do inside a
  linked `git worktree` (commit, tests that need `ps` or a local server), and to
  verify and commit outside the sandbox.

### Fixed

- Non-Claude runners strip inherited Claude/Anthropic environment variables before vendor calls, preventing Grok plugin cancellation and caller-token exposure; standalone Codex/Grok live bridges do the same.
- A vendor `resign` could not handle in a run no longer loses its verified
  mappings when another vendor is re-signed. They stay, marked
  `pending_recheck` (reason, time, consecutive runs), `doctor` warns and `list`
  names them, and the next `resign` retries. Only two consecutive runs that
  cannot find the CLI remove them. An overlay naming rows the registry has since
  dropped no longer aborts the run.
- `resign` loads dispatch's host configuration before reading any overlay in all
  modes. Shell configuration failures and configured but unreadable or invalid-JSON
  overlays stop without writes at exit 40 (`EXIT_HOST_CONFIG`), with one diagnostic
  on stderr and no traceback. Exit 2 is only an unconfigured overlay or argparse
  usage error; daily-job owners can decide how to notify on the new code.
- `doctor` reports `FAIL transport-overlay` when dispatch resolves a different
  executable path than the overlay pinned, naming the vendor and both paths with
  `omnilane resign` guidance. Vendor hash drift and runner-only drift remain `WARN`.
- `scripts/aa_rebaseline.py build` no longer aborts when AA withdraws a row that an
  earlier snapshot added through `NEW_ROWS`; the row stays in `unknown_configs`
  and is not put back among its alias's candidates.
- Supervised background calls keep their per-call deadline in a separate Perl
  parent, so a provider can no longer switch it off with `alarm(0)` or its own
  `SIGALRM` handling.
- Claude Code caller identity stops at the latest transcript record even when it
  is incomplete: a missing model or unknown effort is refused and a missing
  effort is held to the model's lowest row, instead of falling back to stale
  launch flags.
- `resign` anchors and probes the binary dispatch actually runs when `local.sh`
  sets `CODEX_BIN`, `CLAUDE_BIN`, `GROK_BIN` or `AGY_BIN`.
- A live job closed by the idle cap keeps the vendor's result; the idle notice is
  appended after result recovery instead of before it.
- Runner output, stderr and progress files are created `0600`, so running and
  killed jobs no longer leave world-readable task output; `jobs audit` accepts
  the file modes, metadata fields and native handoffs dispatch writes today.
- A lane whose whole chain is `off` reports `lane-disabled` instead of
  `unknown-target-runtime`, which pointed callers at `omnilane resign`.
- The value rule's candidate pool includes Gemini rows again.
- Foreground dispatch and foreground `jobs retry` print the stored public output
  even when the job fails, then return its nonzero exit code; background
  lifecycle is supervised so cancellation reaches the whole process group.
- Completion delivery is bounded and skips replays that were already consumed.
- Goal dispatch is journaled and its budgets are validated; failure counts are
  rebuilt from durable job records without double counting, a busy goal prints
  read-only lock-owner diagnostics with exit 75, and goal status keeps `dead`
  and `missing` instead of calling them running.
- `configure set`, `get`, `unset`, `list` and `diff` keep the existing file and its
  permission mode on failure and report inspection errors instead of partial
  data.
- Bash, Zsh and Fish completion cover the documented top-level, goal and job
  command groups.
- `benchmark` returns input error 2 for non-UTF-8 workloads, reports a provider
  as invoked only after its runner started, and ignores the routing list's
  `unavailable` markers when discovering vendors.
- Thread metadata reports stay valid UTF-8.
- `ui start` no longer fails where reverse-resolving `127.0.0.1` is slow (about
  35 s on the GitHub macOS runner): the server binds without that lookup. It
  also no longer fails one start in 64 when the generated server id began with a
  dash.

## [0.51.1] - 2026-10-01

### Fixed

- `omnilane resign` now treats a configuration the probe plan lists but this
  host never probed as drift, even when no executable changed and the registry
  snapshot is current. Before, a host whose sweep for a new model was skipped
  (an ssh session cannot reach the Claude, Gemini or Grok login) kept those rows
  unproven with "not probed on this host", and every later `resign` said there
  was nothing to re-sign. With the executable unchanged, only those rows are
  probed; `--check` lists them and exits 10. A probe that answered and failed is
  not probed again, and a vendor with no verified mapping on the host is not
  drift. The signer check, `--approve` and `--trust-adhoc` are unchanged: an
  executable that moved is still held until the operator approves it.
- An install that leaves rows unprobed (for example `--no-smoke` from ssh after
  a snapshot change) now warns, names the rows that dispatch will refuse, and
  records them as `still_unprobed` in the report.

## [0.51.0] - 2026-09-30

**Every host must run `omnilane resign` once after upgrading**: the registry
snapshot changes to `aa-v4.3.2-2026-09-30-v1`.

### Added

- **Claude Sonnet 5.5 and GPT-6.1 Sol join the registry** (Sonnet 5.5 56 at max
  down to 36 at low, GPT-6.1 Sol 52 down to 42), with the aliases `Sonnet 5.5`
  and `GPT-6.1 Sol`. AA publishes no non-reasoning row for either. `resign` probes
  their ten selectors; until a host proves them, every chain serves the row
  behind them. `omnilane configure` lists `gpt-6.1-sol` and `claude-sonnet-5-5`,
  and the registry carries a catalog alias entry for each.
- A host declares the extra model/effort pairs its sub-agent tool can run once,
  in `$OMNILANE_HOME/native-rows.json`, and `omnilane native-context` appends one
  capability row per declared model for the caller's harness, with the requested
  workdirs and modes. `--host-rows FILE` uses another file and `--no-host-rows`
  skips it. A pair that is not a scored configuration for the caller's vendor
  writes nothing (exit 2); a host-asserted caller skips the file.

### Changed

- The skill now says that in Claude Code a background
  `omnilane jobs wait JOB_ID --timeout N` wakes the controller when
  the job ends, idle or busy (Claude Code desktop 2.1.284; the terminal CLI was
  not tested). The completion inbox alone still arrives only with the next
  prompt.
- The skill and `docs/native-executor.md` describe the Claude Code agent
  definitions that realise host-declared rows (`omnilane-<model>-<effort>`,
  callable from the next turn) and where completion evidence is read: the
  sub-agent transcript records the model and effort of every assistant record.
- The harness table: a Claude Code inherited worker follows the session's
  current effort; Grok Build model and effort inheritance is observed on grok
  1.0.41, harness `grok-build`; Antigravity 1.2.12 still has no sub-agent tool;
  new Hermes (`delegate_task`, one full cycle completed) and OpenClaw
  (`sessions_spawn`, no cycle yet) rows, both through a host statement.
- Registry snapshot `aa-v4.3.2-2026-09-30-v1` from the 2026-09-30 AA capture: 117
  scored rows, and the 107 earlier scores are unchanged.
- Lanes, value-first on the new capture: GPT-6.1 Sol medium heads
  `bulk-mechanical` and `fast-agentic`, and GPT-6.1 Sol rows are the rungs below
  the leader in `hardest-coding` and `ui-draft` and Codex's row in
  `hard-judgment`. Sonnet 5.5 takes the second and fourth rungs of `taste-final`,
  mid rungs of `hardest-coding` and `bulk-mechanical`, the Claude row of `triage`
  (low) and of `fast-agentic` (medium). GPT-6 Sol high leaves `fast-agentic`: it
  now waits over 10 s for its first token. SKILL.md, the README lane tables and
  `docs/model-capabilities-2026-09.md` follow.

### Fixed

- A Claude caller whose model or effort changed mid-session was read from its
  stale launch flags. omnilane now binds the nearest `claude` to its session
  transcript and takes the model and effort of the latest main-thread assistant
  record; `whoami` says `transcript <id8>: <model> at <effort> (launch flags
  said …)`. Any missing or mismatched piece keeps the launch-flag reading, and
  `OMNILANE_AA_CLAUDE_TRANSCRIPT=0` turns it off.

## [0.50.0] - 2026-09-27

A registry refresh on the 2026-09-27 AA capture. **Every host must run
`omnilane resign` once after upgrading**: the registry snapshot changes to
`aa-v4.3.2-2026-09-27-v1`. The version jumps from 0.47 to 0.50 as a milestone;
nothing between them was released.

### Added

- `scripts/aa_rebaseline.py fill` gives a value AA published once and later
  withdrew its figure from an earlier tracked capture, and lists every filled field
  in the extract under `filled_from_earlier_capture`.

### Changed

- Registry snapshot `aa-v4.3.2-2026-09-27-v1`. All 107 scores are unchanged. AA
  re-measured speed, and Opus 5.5 (max) gained its harder long-context result.
  GPT-6 Sol and Luna (medium) keep their 2026-09-23 time per task and first-token
  time, which AA withdrew on 2026-09-26. The value picks are unchanged, so no lane
  changes. The tables in `docs/model-capabilities-2026-09.md` are regenerated.
- GPT-6 Sol and Luna are now proven on a host: `resign` probed all ten
  selectors once the Codex quota reset, and `gpt-6-sol`/`gpt-6-luna` are the
  right model ids.

## [0.47.0] - 2026-09-23

GPT-6 Sol and GPT-6 Luna join the registry, and every lane is re-ordered
value-first. **Every host must run `omnilane resign` once after upgrading**: the
registry snapshot changes to `aa-v4.3.2-2026-09-23-v2`, and until the overlay is
rebuilt a model caller is refused on every lane with
`transport overlay snapshot mismatch`. GPT-6 Sol and Luna can only be proven by a
`resign` that reaches Codex; until then every chain serves the row behind them.

### Added

- GPT-6 Sol and GPT-6 Luna at max, xhigh, high, medium, low and non-reasoning
  (Sol 48, 44, 43, 40, 34, 28; Luna 37, 34, 32, 29, 21, 18 on AA v4.3.2), catalog
  entries in `omnilane configure`, the aliases `GPT-6 Sol` (xhigh) and `GPT-6 Luna`
  (high), and probe entries so that `resign` proves them. The registry grows from
  95 to 107 scored rows; the 95 earlier rows keep their scores.
- `scripts/aa_rebaseline.py value` prints the value pick for every caller
  ceiling in each lane, with the band, the second measure, and the ceilings where
  a chain cannot express the rule.
- `scripts/aa_rebaseline.py build --revision N` numbers a second snapshot on the
  same day (`-v2`), and `report` writes the evidence file each row points to, so
  a same-day snapshot no longer overwrites the first one's reports.

### Changed

- Every chain is ordered value-first. For each caller ceiling, the chain gives
  the cheapest row that is close to the best the ceiling can reach on the lane's
  own measurement. "Close" is a near-tie in hardest-coding, hard-judgment,
  taste-final, long-context and coding-overflow; in the throughput lanes it also
  covers a gap up to twice that size at half the cost. A cheaper row may not give
  up much on the lane's second measure, and fast-agentic excludes rows slower
  than 10 s to the first token. No chain contains a max row any more.
  - `hardest-coding`: Astra (xhigh) first; it ties Opus 5.5 (xhigh) on
    Terminal-Bench 4.0 for less. Opus 5.5 (medium) is the next rung.
  - `bulk-mechanical`: Opus 5.5 (medium), then Astra (medium, low), GPT-6 Sol
    (high) and cheaper rows.
  - `triage`: GPT-6 Luna (high), with GPT-5.6 Luna (high) behind it.
  - `hard-judgment`: Opus 5.5 (xhigh), then Fable 5.1 (xhigh), Opus 5.5
    (medium) and the Opus 5 ladder; Astra (high) is the Codex row.
  - `taste-final`: Opus 5.5 (xhigh, high, medium), then Grok 4.7.
  - `ui-draft`: Opus 5.5 (high) first.
  - `fast-agentic`: GPT-6 Sol (high, medium, low), with Astra (low) behind them.
  - `long-context`: the Codex row is Terra (xhigh) instead of Terra (max).
  - `live-search`: the Claude fallback is Opus 5.5 (low).
  `docs/model-capabilities-2026-09.md` carries the rule, the value picks and
  the per-candidate figures, generated from the 09:03 capture.

## [0.46.0] - 2026-09-23

Claude Opus 5.5 joins the registry and the lanes. **Every host must run
`omnilane resign` once after upgrading**: the registry snapshot changes to
`aa-v4.3.2-2026-09-23-v1`, the transport overlay is bound to it, and until it is
rebuilt a model caller is refused on every lane with
`transport overlay snapshot mismatch`. Until the re-sign has probed Opus 5.5 on a
host, every lane skips its Opus 5.5 rows there and serves the next candidate.

### Added

- Claude Opus 5.5 at max, xhigh, high, medium and low (scores 58, 56, 54, 51
  and 42 on AA Intelligence Index v4.3.2), a catalog entry in
  `omnilane configure`, and the `Opus 5.5` alias (claude-opus-5-5, xhigh). The
  existing `Opus` alias still means Opus 5.
- Seven more AA rows that were not in the registry: gpt-5.3-codex,
  gpt-5.5-instant, gemini-3.5-flash-lite, gpt-oss-120b and gpt-oss-20b (high and
  low each). They are scored so that a caller running on one of them has a
  ceiling; none of them is placed in any lane or in the configure catalog.
  The registry grows from 83 to 95 scored rows (26 estimated). The re-score is
  summarised in `docs/reports/aa-rebaseline-2026-09-23.md`; the 83 existing
  rows keep their scores.

### Changed

- Opus 5.5 is placed on each lane's own measurements:
  - `hardest-coding`: Opus 5.5 (xhigh) first. It ties Astra (xhigh) on
    Terminal-Bench 4.0 and is ahead on SciCode; its max row scores no higher on
    4.0, so max is not in the chain. Astra (xhigh) stays second; Opus 5.5
    (high) follows it, below Astra (xhigh) and above Fable (xhigh) on 4.0,
    then the previous chain, with Opus 5.5 (medium) between Astra (high) and
    Fable (high).
  - `hard-judgment`: Opus 5.5 (max), then xhigh and high, then the previous
    chain, with Opus 5.5 (medium) after Opus 5 (max). Max is in this chain
    because it is clearly ahead of its own xhigh on HLE, and it leads graded
    analytical quality.
  - `taste-final`: Opus 5.5 (max), then xhigh and high, ahead of Opus 5 (max):
    they are graded above every other row on finished documents.
  - `ui-draft`: Opus 5.5 (xhigh) first on MMMU-Pro and Terminal-Bench 4.0;
    Opus 5.5 (high) follows Astra (high).
  - `consult`: the Claude row is Opus 5.5 (xhigh) instead of Fable 5.1 (xhigh).
  - `live-search`: the Claude fallback is Opus 5.5 (medium) instead of Opus 5
    (medium); it scores well ahead on AA's knowledge benchmark.
  A controller running Opus 5.5 at medium has a ceiling of 51 and starts below
  the max, xhigh and high rows. `docs/model-capabilities-2026-09.md` carries the
  per-candidate figures, generated from the tracked 2026-09-23 extract.

## [0.45.0] - 2026-09-22

The score registry moves to Artificial Analysis Intelligence Index v4.3.2, the
lanes are re-allocated on it, and Grok 4.7 joins. **Every host must run
`omnilane resign` once after upgrading**: the transport overlay is bound to the
registry snapshot, and until it is rebuilt a model caller is refused on every
lane with `transport overlay snapshot mismatch`.

### Changed

- The registry is re-scored from AA v4.3.2 (snapshot `aa-v4.3.2-2026-09-22-v1`).
  v4.2 and v4.3.2 are different scales and the gaps are uneven (Fable 5.1 max
  57 → 53, Astra xhigh 54 → 52, Opus 5 medium 50 → 45, Grok 4.6 high 51 → 44,
  Sol high 48 → 42), so ceilings change: Fable 5.1 max, Fable 5.1 xhigh and
  Astra max now tie at 53 and may dispatch to each other, and a mid-effort
  controller that reached nothing in `hard-judgment` under v4.2 now does.
  25 rows that were estimates are measured; 23 remain estimated. Each row
  carries `score_raw`, and `schema_notes.score_rounding` records the half-up
  rule.
- `routing.yaml` is rewritten rather than amended. Each lane names the
  measurements that match its kind of work and lists candidates best-first on
  them, and each chain steps down through the score range so that whatever a
  controller's ceiling, the first candidate it can reach is the best one it can
  reach. Eight lanes change their first choice:
  - `hardest-coding`: GPT-6 Astra (xhigh), on Terminal-Bench 4.0 (AA moved to it
    in v4.3; the frontier is saturated on 2.1) and the lowest hallucination rate
    of the top rows. Fable (xhigh) follows; it beats Fable (max) on 4.0 for about
    two thirds of the cost, so `max` is in no chain and stays explicit-only.
  - `bulk-mechanical` and `fast-agentic`: Astra (low). It costs what Sol (high)
    costs and is ahead on coding, speed and hallucination; it is the fastest row
    that still scores near the top on AutomationBench. Claude Haiku leaves
    `fast-agentic`, where it scores close to nothing.
  - `taste-final`: Claude Opus 5 (max), on AA's expert grading of finished
    documents. Grok 4.7 is graded above every Astra row there and precedes Astra.
  - `long-context`: Claude Opus 5 (high, then medium, then low). AA-LCR is
    saturated; on the harder long-context figure Claude leads every other family
    by a wide margin at every effort.
  - `ui-draft`: Astra (high), on MMMU-Pro then Terminal-Bench 4.0.
  - `live-search` and `coding-overflow`: Grok 4.7.
  `hard-judgment` keeps Fable (xhigh) then Astra (xhigh) and gains Opus rungs,
  which hold their graded analytical quality down the effort ladder where Astra
  does not. The figures behind every ordering, generated from the tracked
  extract, are in `docs/model-capabilities-2026-09.md`.

### Added

- Grok 4.7: registry rows at xhigh and high, a catalog entry in
  `omnilane configure`, and a place ahead of Grok 4.6 in every lane Grok serves.
  A lane skips a candidate whose transport this host has not proven, so Grok 4.6
  keeps serving until `omnilane resign` has probed 4.7.
- `scripts/aa_rebaseline.py lanes` prints, per lane, each candidate with the
  measurements that lane is ordered on.
- Claude Sonnet 5 at xhigh, high, medium and low. AA now scores them; they were
  `unknown_configs`.
- `scripts/aa_rebaseline.py` (`fetch`, `build`, `report`, `matrix`) regenerates
  the registry from a saved extract of one AA page, byte-reproducibly. The
  extract and per-vendor evidence for this snapshot are tracked under
  `docs/reports/`.

### Fixed

- `omnilane resign` now treats a re-scored registry as drift. It compared only
  executables and runner scripts, so on a host where no CLI had moved it
  reported "nothing to re-sign" and left an overlay that dispatch refuses for
  good. With the executables unchanged it reuses the existing probe evidence,
  probes only the rows that have none, and rebuilds the overlay for the new
  snapshot; a vendor whose CLI also moved is still probed in full.
- `claude claude-sonnet-5 high` was a fallback that could never be dispatched:
  the v4.2 registry had only a non-reasoning row at that effort, which Claude's
  `--effort` cannot select. It now resolves to the adaptive row once probed.

### Removed

- `codex/gpt-6-astra-non-reasoning`. AA no longer lists it and Astra rejects
  effort `none`; it moves to `unknown_configs` and its old score is not kept.

### Known gap until `omnilane resign`

- `--vendor grok` is refused on every lane (`runtime-mapping-unverified`): with
  `--vendor` a lane takes that vendor's first segment without falling through,
  and it is now 4.7. Add `--model grok-4.6` until the host has proven 4.7.

## [0.44.0] - 2026-09-21

The daily `omnilane resign` now also covers a CLI you patch and re-sign
yourself, and an expired login is reported as what it is.

### Added

- `omnilane resign --trust-adhoc VENDOR`. An operator who re-signs a vendor's
  executable adhoc on purpose (a local post-update patch step) records that
  once; from then on an adhoc update of that vendor in the same install
  directory is re-probed unattended, like a same-signer update. An unsigned
  executable, an adhoc one in another directory, and every other vendor still
  stop at exit 20. The trust lives on the vendor's overlay entry
  (`operator_trust`), is carried over by later re-signs, and is a per-vendor
  operator action a model never runs. Works for all four vendors.

### Fixed

- An expired login is reported as "not logged in", not as a transient failure.
  After a `claude` update every probe answered `Failed to authenticate: OAuth
  session expired and could not be refreshed`; the sweep counted those as
  selector failures and `omnilane resign` said "Retry later", which cannot help.
  `Failed to authenticate`, `OAuth session expired`, `could not be refreshed`,
  `Invalid API key`, `Unauthorized` and `401` now make the vendor `unprobeable`,
  and the held-vendor message says to log in first.


## [0.43.1] - 2026-09-21

Install this instead of 0.43.0. 0.43.0's first-install scripts do not start on
Python 3.9, which is the version the README promises.

### Fixed

- `scripts/lib/build_overlay.py` and `scripts/lib/probe.py` used `X | None`
  annotations without `from __future__ import annotations`, so on Python 3.9 they
  raised `TypeError` on import. That broke the overlay build in the README's
  first-install steps and `omnilane resign`, which imports both. Every module is
  now import-checked under a real Python 3.9.
- Two `test_probe_identity` tests still assumed an overlay could be built with no
  vendor executable to pin; since 0.43.0 that correctly yields no mappings. The
  fixture host now has a `claude`. The TOML model-override tests are skipped
  before Python 3.11, where the reader refuses by design (no `tomllib`).
- CI: the strict doctor acceptance step runs as a human-operator host, because
  0.43.0 made a host with no transport overlay a warning for model callers. CI had
  been red since 0.42.9 on the Python 3.9 unit tests; it runs `unittest discover`,
  which the local `tests/run.sh` does not cover. Both are now run before a release.
- Doctor's no-overlay message pointed at a README heading that 0.43.0 renamed.

## [0.43.0] - 2026-09-21

**Why this release exists.** In ten days 0.42.x refused every model caller four
times, each time because of a fact omnilane does not control: a launcher was
renamed, a runner script changed without the overlay being re-signed, all four
vendor CLIs updated themselves within a week, and a Codex automation recorded no
effort. Each one turned into "nothing can be dispatched". 0.43.0 makes each of
those a narrower, explained outcome, and repairs the common one by itself.

**Upgrading.** `npm i -g omnilane@0.43.0`. If a model drives omnilane on this
machine, run once: `omnilane resign --record-signers`, then schedule
`omnilane resign` daily inside your desktop login session (README, "Let your AI
assistant drive omnilane", Step 3). Hosts where only a human dispatches need
nothing. The skill file was rewritten; re-run `./install.sh`, or reinstall the
plugin, wherever you installed a copy rather than a link.

### What you will notice

- **A caller with no recorded effort is narrowed, not refused.** A Codex
  heartbeat automation wakes a thread without writing an effort, and a `codex`
  launched without `model_reasoning_effort` is the same case. 0.42.9 refused it on
  every lane with `missing-caller-context`. It is now held to its model's
  lowest-scored row (`effort_unverified: true` in the context file,
  `caller_degraded: true` in the decision). Whatever effort really ran scores at
  least that much, so this can only narrow what it may dispatch. A malformed
  effort or a missing model still refuses.
- **A refusal says which check failed and what to do.** Refused decisions carry
  `failed_gate` (`caller-identity`, `target-transport`, `downward-ceiling`,
  `native-capability`), `reason`, `next_command`, `required_caller_effort`,
  `caller_degraded`, and from dispatch `eligible_lanes` (every lane this caller
  can reach now, with `transport_verified`) and `lane_requirement`.
- **`omnilane resign` re-signs the overlay after a CLI update.**
  `omnilane resign [--check] [--vendor V] [--approve V] [--record-signers] [--allow-shrink] [--no-smoke] [--json]`
  finds what changed (including a CLI installed *beside* its old file, which the
  hash check never saw), re-probes only that vendor into a staging root, loads
  the staged overlay the way dispatch does, replaces the live file atomically
  with a backup, sends one real dispatch per re-probed vendor, and restores the
  backup if that fails. It is not a rubber stamp: a changed executable is
  re-probed **unattended** only when it carries the code-signing team the overlay
  recorded and sits in the same install location. An adhoc or unsigned binary, a
  new signer, a new directory, or an overlay that recorded no signer stop at exit
  20 with the exact `--approve` line for the operator. A selector that was
  verified and fails this time keeps its old pin unless `--allow-shrink`.
  `--record-signers` is the operator adopting the signers of what the overlay
  already pins. Exit codes: 0 done or nothing to do, 10 drift (`--check`), 20
  operator needed or a vendor held, 30 rolled back, 2 no overlay configured.
- **The assistant's own sub-agents, without an external CLI.**
  `omnilane native-context` writes the capability file for the harness it runs
  under from the identity `whoami` reads, so the native path no longer needs a
  hand-written file. `omnilane route --inherit` plans a worker that the host
  spawns with no model and no effort argument: it runs the caller's own runtime,
  so it cannot be an upward dispatch, needs no vendor CLI and no overlay, works
  for an effort-unverified caller, has no CLI fallback, refuses every CLI-only
  lifecycle, and is marked `satisfies_lane_target: false` — never reported as the
  lane's target model. When no identity reaches the gate at all, the capability
  file's `vendor` and `current_model` stand as the host's statement
  (`native-inherited-unverified-caller`, `caller_identity_verified: false`, no
  ceiling, no child context; `omnilane native-context --vendor V --model M`);
  completion is still checked against them. Lane dispatch is unchanged: without
  an identity it is refused. Dispatch now says when a same-vendor target went out
  through the CLI only because no capability file was given.
- **Codex: run each omnilane command alone.** Codex starts `zsh -lc '<command>'`;
  the shell sets `CODEX_THREAD_ID` and, for one simple command, becomes it. With
  `; echo $?`, `&&`, a pipe or `$(…)` the shell stays between codex and the
  command and the caller cannot be read. The gate is unchanged; the refusal now
  names the process it read and says to run the command by itself. Reproduced
  with `codex exec` 0.155.0 and observed in Codex desktop.
- **Doctor sees more.** It reports a vendor CLI updated beside its pinned
  executable, names `omnilane resign` as the fix, and with no overlay at all
  warns with the first-install steps instead of passing (it still passes where
  the operator set `OMNILANE_AA_OPERATOR_ASSERTED_HUMAN=1`).
- **The skill was rewritten** as a five-step procedure a model follows (who am
  I, pick a lane, dispatch, if refused, collect and verify), with every refusal
  mapped to an action. Overlay maintenance moved to `docs/transport-overlay.md`.
  The README gained a full "let your AI assistant drive omnilane" walkthrough.

### Added

- `omnilane resign`, `omnilane native-context`, `omnilane route --inherit`.
- `scripts/lib/resign.py`, `scripts/lib/cli_provenance.py` (the signer check),
  `scripts/lib/aa_lanes.py` (`eligible_lanes`), `scripts/lib/native_context.py`.
- `scripts/lib/probe_sweep.py` derives all 55 probe commands from
  `build_overlay.py` and the frozen registry, reports an unauthenticated CLI as
  `unprobeable` instead of recording "not logged in" as a finding, refuses
  keychain-backed CLIs outside a desktop session, and retries one transient
  provider error once.
- Decision codes `native-inherited-allowed`, `native-inherited-unverified-caller`,
  `native-inherit-unavailable`, `inherit-requires-model-caller`,
  `invalid-degraded-caller`.
- Overlay evidence for CLI executables records `codesign` facts.
- `release-audit` checks `runner-pins-current` / `runner-pins-stale`: a release
  whose `scripts/runners/*.sh` no longer match the releasing host's overlay fails,
  which is the mistake 0.42.8 shipped with.
- `docs/transport-overlay.md`.

### Changed

- Caller-context files accept the optional key `effort_unverified: true`; the
  gate refuses it on any row above the model's floor.
- Native capability files accept the optional keys `inherits_caller_runtime` and
  `caller_identity_verified`. `omnilane jobs status` shows `inherit`,
  `caller_identity_verified` and `satisfies_lane_target` for inherited jobs.
- `build_overlay.py` resolves the repository from its own location, takes
  `--source`, and lists a vendor with no evidence as unproven instead of aborting.
- A `codex-code-mode-host` between codex and a command is skipped when looking
  for the process that carries `CODEX_THREAD_ID`.

### Verified, and not

- 127 test groups pass; `release-audit --target 0.43.0` passes.
- Real runs on macOS: re-signing with an automatic rollback; a provider refusing
  probes (old pins kept); **an unattended re-sign of a genuine Codex self-update
  0.155.0 → 0.155.1** (same signer, no `--approve`, 23 of 23 mappings kept, real
  dispatch answered, exit 0); full `--inherit` cycles in Claude Code and in Codex
  desktop, with a verified and with an unverified caller.
- Not verified: `--inherit` inside Grok Build; effort inheritance in Grok Build;
  any sub-agent tool in Antigravity (`agy` 1.2.7 shows none); the example macOS
  LaunchAgent in the README. In Claude Code, effort inheritance rests on Anthropic's
  documentation, because a sub-agent cannot see its own effort.
- Limits: the signer check uses macOS code signatures, so on Linux every changed
  CLI stops for `--approve`. A binary with no real signature, such as a locally
  patched CLI, always stops for `--approve`. Degrading a caller lets it dispatch
  what it may; it does not make an expensive lane reachable.

## [0.42.9] - 2026-09-13

### Fixed

- Caller identity now recognises a Codex app-server launched as `codex-modified`
  (the codex-profile-switch desktop launcher), so Codex desktop threads running
  through it are no longer refused with `missing-caller-context`. The sibling
  `codex-code-mode-host` process is still not treated as a CLI. Accepted on a
  real desktop thread on 2026-09-13: `whoami` exited 0 and reported
  `codex/gpt-5-6-sol-medium (score 46)` read from the `codex-modified` process.

## [0.42.8] - 2026-09-12

### Fixed

- When ancestor inspection fails under `CODEX_SANDBOX=seatbelt`, `whoami` now explains that Codex blocked process inspection and that dispatch must be rerun outside the sandbox because omnilane also needs `~/.omnilane` writes and network access; non-sandbox refusals are unchanged.

- Codex `app-server` caller identity always comes from the latest host-written
  `turn_context`, never its startup defaults. Other Codex launches use rollout
  evidence only when no explicit model was selected (profiles are not selectors).
- Bind `CODEX_THREAD_ID` in the current process to the codex direct child's
  initial environment. macOS reads argv and environment separately through
  `KERN_PROCARGS2`; Linux reads `/proc`. Look the rollout up as
  `rollout-*-<thread>.jsonl` and, for a resumed thread,
  `rollout-*-<thread>_<session>.jsonl`, read the most recently written match, and
  require a matching `session_meta.id`, non-empty model/effort/turn id, and no
  later `task_complete`, its `turn_complete` read alias, or `turn_aborted`
  carrying that same turn id. A refusal names both turn ids and how long ago the
  rollout was last written. Missing, malformed or stale evidence refuses.
- Stream JSONL records and retain only identity metadata and event types;
  diagnostics never include message content. `whoami` reports thread and turn ids.
- Accept Codex `-c model=...` / `--config` overrides, including attached/equals
  forms and TOML strings (Python 3.11+); explicit `-m` / `--model` still wins
  outside app-server. Other vendors and caller-context/inherited/human priority
  remain unchanged. `OMNILANE_AA_CALLER_FROM_PROCESS=0` disables both readers.
- The test suite no longer inherits the dispatcher's AA environment. Run inside
  an omnilane worker it kept the exported `OMNILANE_AA_*`, so the authorizer
  identity and the transport overlay hash pin outranked each fixture's own human
  exemption and six tests failed for that reason alone.

### Verification

- Accepted on real Codex desktop threads on 2026-09-12: `whoami` and
  `dispatch.sh --dry-run` both exited 0 in a fresh thread and in a resumed thread
  whose original rollout had stopped the previous day, reporting
  `codex/gpt-6-astra-xhigh (score 54)` and `"allowed":true` with no job created.
- Source contract verified earlier in five real turns with bundled app-server
  0.153.4. 較新版本若延後寫檔，過期保護會讓它拒絕，而不是讀到舊的一輪。
- Metadata-only check of the two 0.154.0 worker rollouts: thread
  `01a08f9e-6450-7f82-85e9-af534954b4ac` was absent from both active and archived
  directories; `01a08fb4-fd1a-7811-a457-c21a4a6ff4d8` existed in active sessions,
  created 2026-09-11 17:03:18 Asia/Taipei. Neither file's contents were opened.

## [0.42.7] - 2026-09-10

### Added

- `omnilane whoami` prints a caller-context file for the CLI it runs under. It
  walks up the process tree to the nearest vendor CLI, reads the model and
  effort that CLI was launched with, and maps them onto the one scored
  configuration they select, or exits 3 with the reason: a missing `--effort`,
  a model alias, or a Claude effort whose only scored row is non-reasoning. It
  never guesses.

### Changed

- A dispatch that carries no `--caller-context` and no human assertion reads
  the caller's identity from its launching CLI. Model sessions outside the
  omnilane checkout used to stop on `missing-caller-context` and hand the
  question back to the operator — three did on 2026-09-08 and 2026-09-10 —
  because the refusal offered a model two options it could not take, and the
  instructions for a third lived where those sessions never looked.
- Launch flags are set by the harness rather than the model, so an identity
  read from them is harder to overstate than a hand-written file, which the
  gate checks for shape but not against what is running. Each session is held
  to its own flags: the same model at `high` and at `max` gets 52 and 54.
- An explicit `--caller-context`, the context a worker inherits, and
  `--operator-asserted-human` all take precedence.
  `OMNILANE_AA_CALLER_FROM_PROCESS=0` restores the file-only contract.
- The `missing-caller-context` and retry refusals name `omnilane whoami`.
  Retries still require an explicit current identity; they are not read
  automatically.

### Fixed

- `omnilane --version` reported 0.42.5 in the 0.42.6 release, whose `VERSION`
  file was not bumped with the package manifests.

## [0.42.6] - 2026-09-10

### Added

- Every transport overlay mapping now records an `evidence_tier` saying how
  strongly its probe identified the responder. `billed-model` is the provider
  naming the model it charged for (Claude's `modelUsage`, grok's under
  `--output-format json`); `client-echo` is the CLI recording the model it asked
  for (codex's session rollout, agy's `cli.log` resolver line); `selector-only`
  is a CLI accepting the selector and reporting nothing further. A verified
  mapping previously flattened these into one word, which overstated two of the
  four vendors in the same way the gate itself did before 0.42.5.
- `omnilane doctor` reports the tier alongside each vendor's verified count and
  names the vendors worth re-probing.

### Changed

- The tier is derived from what a run produced rather than assigned per vendor,
  so evidence written before this release re-judges as `selector-only` and a CLI
  that begins reporting a billed model is promoted with no code change.
- `probe.py` gathers each CLI's own on-disk record of the request — codex through
  the `thread.started` id that names its rollout, agy through the app data
  directory prepared the way `run-gemini.sh` prepares it — and stores a digest of
  the model-bearing lines beside the streams, so the judgement stays a pure
  function that can re-judge an old sweep offline.
- Grok probes accept the billed model only as an exact match or with the single
  `-build` suffix the provider adds; a prefix test would let `grok-4.6-anything`
  pass as `grok-4.6`.

### Fixed

- The overlay anchored vendor executables by paths written into
  `build_overlay.py`, which drift out of use without failing: the live overlay
  hashed claude `2.1.263` while every dispatch ran `2.1.266`, so eleven mappings
  were verified against a binary that had not run in a day. Core evidence now
  anchors the executable the runners resolve.
- The last two mappings carrying `PRIOR:` references instead of probe evidence
  were re-probed, so every signed mapping now has a descriptor a reader can open.
- A failing codex probe recorded `exit-code: 1` and nothing else. Under
  `exec --json` the refusal that ends a run is an stdout event, so the reason
  never reached `unproven[]`.

### Removed

- The three `gpt-5.4-mini` mappings. The model passed its probe on 2026-09-07
  and now returns HTTP 400 — "not supported when using Codex with a ChatGPT
  account" — so those configurations move to `unproven[]` carrying that reason.
  A signed overlay does not notice a lane dying upstream; only a re-probe does.
  The overlay now holds 46 mappings and 9 unproven configurations.

### Notes

- The tier is reported and never enforced. Dispatch continues to turn on
  `runtime_verified` alone, covered by a test asserting every decision is
  byte-identical under all three tiers.
- agy and grok update themselves in the background when invoked; agy's `cli.log`
  records `auto_updater.go: Spawned background update process`. Overlay evidence
  drift is a routine consequence of using a vendor rather than an operator
  action, and per-vendor degradation is what keeps that from stopping work.

## [0.42.5] - 2026-09-09

### Fixed

- One vendor's CLI upgrade refused every vendor's dispatch. Overlay evidence
  compared in a single loop raised on the first mismatch, so an `agy`
  1.1.27 -> 1.1.28 upgrade failed `load_registry` and returned
  `invalid-policy-input` for codex, claude, and grok as well, although only the
  seven gemini mappings depended on that binary. Evidence entries now take a
  `vendor` tag; a tagged entry that drifts or disappears degrades only its own
  vendor to `unknown-target-runtime`. Untagged evidence stays globally
  fail-closed, and structural overlay checks stay hard failures.
- `omnilane doctor` reported 19 passed, 0 failed while every dispatch was
  refused. A new `transport-overlay` check loads the configured overlay, names
  the offending file and vendor on failure, reports per-vendor verified counts,
  and warns when a vendor has degraded.
- `build_overlay.py` signed probes it never read. Six `claude-fable-5-1`
  configurations had been unusable since 2026-09-07 because their probes hit a
  quota refusal and were silently omitted. Probes now carry a per-vendor
  `verdict`, non-passing probes are refused and recorded in the overlay's
  `unproven[]`, and evidence predating the field is signed with a warning. The
  six Fable configurations are listed in the probe table so their failures are
  reported; a 2026-09-09 re-probe returned the same quota refusal, so they stay
  unusable and `omnilane doctor` now says so.
- A Claude CLI probe that requested an unknown `--effort` returned exit 0, no
  error, the right `modelUsage`, and the expected token while silently using the
  default effort. The verdict now fails that case, so a mapping cannot be
  certified at the wrong effort tier.

### Changed

- `build_overlay.py` and `probe.py` moved from an untracked `.rollback` sweep
  directory into `scripts/lib/` and take `--root`, so overlay rebuilds survive a
  cleanup of that directory.

## [0.42.4] - 2026-09-07

### Fixed

- The 60-second start in all five READMEs ran `omnilane route` with no caller
  identity, so a new user following it was refused with `missing-caller-context`
  and the READMEs said nothing about the fix. The quickstart now asserts the
  human operator once with `OMNILANE_AA_OPERATOR_ASSERTED_HUMAN=1`, and a note
  explains why a dispatch must say who is asking, what a model caller passes
  instead, and what happens when neither is present.
- The `dispatch.sh` synopsis in the command reference gains
  `[--caller-context FILE | --operator-asserted-human]`.

0.42.3 documented this inside the dispatch skill but left the user-facing
quickstart unchanged, which is the path a new install actually takes.

## [0.42.3] - 2026-09-07

### Documentation

- The dispatch quick reference now shows `--caller-context FILE` in the command
  signature and states that a model caller without it is refused with
  `missing-caller-context` before a job exists.
- The frozen exact-AA downward gate section gains a complete caller-context
  example and says to build the file before the first dispatch rather than after
  a refusal.
- New guidance for a harness that names a model but no effort: read the exact
  flags from the launching process by walking your own ancestor chain, matching
  the chain rather than the first same-named process on the host. Declaring the
  lowest-scoring row is documented as the fallback when that yields nothing, not
  as the first move, because an unnecessarily low ceiling silently closes lanes.
- `missing-caller-context` and `runtime-mapping-unverified` are now distinguished
  with the fix for each, including the warning that the second is never resolved
  by editing the frozen registry whose SHA-256 is pinned in `aa_policy.py`.

No routing, scoring, gate, or runner behaviour changes in this release.

## [0.42.2] - 2026-09-07

### Fixed

- Pass explicit Grok effort through `--reasoning-effort` instead of silently discarding it. Accept the CLI's `low`, `medium`, `high`, and `xhigh` selectors; reject invalid values before starting the provider.
- Require a verified `cli_reasoning_effort` transport contract with the exact CLI flag before admitting scored Grok targets. Host-local overlays retain their host, snapshot, exact identity, and evidence-hash checks; frozen AA scores and the approved registry SHA remain unchanged.
- Make Grok 4.6 routing defaults explicitly `high`. Missing or stale mappings still fail closed, and explicit effort is rejected on the unsupported live ACP path.

### Documentation

- Document the distinction between request-selector verification and upstream model identity, and the local overlay refresh required when the CLI or runner changes.

## [0.42.1] - 2026-09-07

### Fixed

- Make legacy routing and Grok-readiness fixtures explicitly synthetic-human so the frozen exact-AA gate still fails closed for real missing model identity without pre-empting the behavior those fixtures test.
- Make the cross-vendor encoded-effort lineage spy portable across CI hosts and assert the exact `--model gemini-3.8-flash-high` selector pair delivered to the provider fixture.
- Package the current 0.42.1 release notes while retaining the immutable 0.42.0 release history. The AA registry remains 78 scored targets, one scored reference-only entry, and 10 unknown configurations.

## [0.42.0] - 2026-09-07

### Added

- Add native-first execution for caller-owned agent tools. `--executor auto` uses only an explicitly compatible capability context and otherwise preserves the exact resolved vendor/model/effort on the CLI path; forced native rejects incompatible contexts. Native handoffs remain pending until the caller runs the declared new/reuse strategy and records an independently checked completion.
- Add a frozen exact-AA downward-delegation gate backed by `config/aa-model-policy.json`. Every provider attempt checks the exact current caller and inherited ceiling; child contexts record the selected target, retries intersect the current caller with the original authorizer ceiling, and model retries do not inherit a human exemption.
- Add the Codex completion-wakeup protocol and `scripts/completion-wakeup.py` lifecycle: prepare, registration receipt, poll, delivered acknowledgement, acceptance acknowledgement, pause, and close. The integration is scheduled heartbeat polling bound to a caller-owned thread, not an instant push channel.
- Document native handoff/completion/reuse and completion-wakeup protocols in `docs/native-executor.md` and `docs/completion-wakeup.md`.

### Changed

- Package the AA policy registry and both public protocol documents. The package already includes `scripts/`, which carries `native.py`, `aa_policy.py`, `aa_retry.py`, and `completion-wakeup.py`.
- Synchronize all five README release summaries with the 0.42.0 feature boundary. The AA snapshot contains 78 scored configurations, but catalog coverage is not a claim that every configuration is runnable; completion attestation does not certify upstream model identity, native capacity is not a cold-start guarantee, and heartbeat delivery is not instantaneous.

## [0.41.1] - 2026-09-06

### Changed

- Default the Astra candidates in hardest-coding and hard-judgment to `xhigh`, retaining explicit `--vendor codex --effort max` upgrades. Vendor order and other model efforts are unchanged; this adds no automatic risk/retry escalation and makes no claim of measured CLI subscription-quota savings.

### Fixed

- Restore Python 3.9 compatibility in Agy workspace-policy staging and cleanup by replacing four unsupported `Path.stat(follow_symlinks=False)` calls with equivalent `Path.lstat()` calls. Symlink no-follow behavior, inode identity checks, directory-descriptor operations, and concurrent-replacement protections remain intact.
- Complete the isolated CI strict-doctor fixture with explicit plugin-enabled and directory-marketplace settings. Strict checking and native settings validation remain enabled; missing, disabled, or mismatched plugin fixtures still fail.

- Make Linux and macOS offline fixtures independent of the operator home, use portable permission-mode checks, and assert platform-specific live restrictions without assuming macOS behavior on Linux.
- Fix new Gemini threads on stock macOS Bash 3.2 by guarding the empty thread-argument array expansion under `set -u`; populated resume arguments, provider modes, and permissions remain unchanged.

- Keep Codex live close bounded under FIFO backpressure and interrupted partial input: forward raw bytes through a private bounded buffer, preserve unsent suffixes for the close drain, and retain accepted queued input with a failure result if the runner exits before forwarding it. Undelivered input is reported instead of silently dropped; other providers retain their existing forwarding paths.

## [0.40.0] - 2026-09-06

### Added

- Codex work-mode background jobs can use a resident app-server session with incremental output, follow-up prompts, explicit close, bounded cleanup, capability detection, and single-shot fallback.
- Grok explicit sysops background jobs can use a resident ACP live session with incremental output, follow-up prompts, explicit close, bounded cleanup, capability detection, and single-shot fallback.

### Changed

- Refresh all 12 routing lanes from the dated AA v4.2 evidence set: add Fable 5.1, GPT-6 Astra, and Gemini 3.8 Flash where supported while retaining existing vendors, explicit overrides, and single-shot Codex/Grok auto behavior. The model catalog remains a selection menu rather than a runtime capability guarantee.
- Publish a machine-readable 643-configuration AA coverage snapshot plus model capability notes, and expose verified identifiers for explicit advise-only GLM 5.3, DeepSeek V4, and Mistral Medium 3.5 selection without adding them to default work routes.
- Preserve background auto compatibility: Codex and Grok remain single-shot unless `--live` is explicit; Claude/Gemini retain their existing auto behavior.
- Grok advise uses single-shot native tool allow/deny rules; explicit Grok `--live` requires `--mode sysops --workdir DIR` because ACP does not expose enforceable restricted-mode policies. macOS Grok work fails before provider startup because its native child-network isolation is Linux-only.
- Background job metadata records the worker interpreter path and version used by the immutable worker snapshot.

### Fixed

- Agy work now uses four validated native tools with explicit sandboxed command execution and per-start policy regeneration. Real new/resume checks cover workspace read/write/edit/build and denied outside/policy writes; ownership-checked cleanup preserves replacement directories and the empty owned policy leaf. A separate real two-turn work live/FIFO check passed readback, outside-write denial and normal close. External temp/cache reads remain restricted and xcrun may warn on its default cache.
- Grok advise now selects native `web_search` / `web_fetch` IDs so the strict hosted-tool gate can expose backend search, while retaining permission-rule class names and native write denials. A private per-job context-mode readiness scope prevents redirects to another session's inaccessible MCP without disabling hooks; nonempty caller-provided readiness scopes are reported as conflicts rather than overwritten. The complete single-shot `plain` path has real search, page-fetch and denied-write verification; this does not extend support to macOS work or restricted live.
- Release audit can optionally compare documented CLI flags and subcommands against current help output through `OMNILANE_USAGE_DOC`, failing on missing or stale usage tokens while remaining offline and opt-in.
- Completion notices recover safely from truncated UTF-8 output and classify terminal jobs from durable exit state instead of stale process observations; live idle detection now counts completed result events rather than arbitrary stream traffic.
- Dispatches now execute a per-job read-only `job-worker.sh` snapshot whose source and startup SHA-256 values are recorded and checked, so editing the repository worker cannot splice a running Bash process while repository-rooted libraries and runners remain correctly resolved.
- Live worker close uses a Bash 3.2-compatible, 0.1-second total FIFO drain deadline, preserves unforwarded input on drain failure, and bounds normal/TERM/KILL cleanup below `jobs close`'s 10-second timeout while retaining Codex's full 7-second shutdown budget.
- Codex app-server shutdown now waits for normal EOF cleanup before bounded TERM/KILL escalation, allowing app-server-owned sidecars to exit normally without making stuck shutdown unbounded.
- Codex app-server and Grok ACP capability probes keep stdin open until the initialize reply, avoiding false live-unavailable results from runtimes that exit on early EOF.
- Grok ACP live now forwards each job's selected model to `grok agent`, fails promptly on the active prompt's JSON-RPC error even after partial output, and ignores late errors from a cancelled prompt.
- Grok advise stays fail-closed at both worker and runner boundaries when an internal live FIFO is requested, preventing live mailbox artifacts or metadata from contradicting its single-shot restricted policy.

## [0.34.0] - 2026-09-03

### Changed

- `hard-judgment`'s Claude slot swaps from Fable 5.1 (xhigh) to Opus 5
  (xhigh): Opus returns 97.7% of Fable's agentic score (58.4 vs 59.8) at 68%
  of the cost ($1.801 vs $2.651/task) with a lower hallucination rate (.60 vs
  .71).
- A fallback-depth pass gives every active lane (`arbitrate` intentionally
  excluded) at least three vendor candidates: `hardest-coding`,
  `taste-final`, `ui-draft`, `fast-agentic`, and `live-search` each gain new
  fallbacks; `live-search`'s added Gemini and Claude candidates use their own
  web-search tools, not Grok's native X/web surface, so treat them as
  best-effort only when Grok's CLI is unavailable.

## [0.33.0] - 2026-09-03

### Added

- `dispatch.sh --thread NAME` continues named Claude, Codex, Grok, and Gemini
  conversations through each vendor's native session/resume primitive. Thread
  state is written atomically under the private `$OMNILANE_HOME/threads/`
  store and pins vendor, model, effort, and physical workdir; direct-API
  vendors and `exec` refuse threading visibly.
- `jobs.sh threads`, `threads show NAME`, and `threads rm NAME` list, inspect,
  and remove local thread state without deleting the vendor session.
- Threaded jobs record `thread` and `thread_turn` in `meta.json` and completion
  inbox records; completion notices include `thread=NAME turn=N`.
- Three-turn live probes verified memory continuity for all four vendors and
  verified cross-directory resume: Claude (`--session-id`/`--resume`), Codex
  (`thread_id`/`exec resume`), Grok (`--session-id`/`--resume`), and Gemini
  (`conversation_id`/`--conversation`). Workdir remains pinned because changing
  trees mid-conversation is still an operator error worth catching.

### Changed

- The skill routing reminder and the persistent hook text now dispatch every task by default, withdrawing the read-only-verification and one-line-fix self-execute exceptions and naming the reserved commander actions (planning, task briefs, reading worker output, acceptance, replies to the operator, git commit/push, governance-file edits).

### Fixed

- A shared JSON escaper now fixes backslash handling for live prompts,
  `jobs.sh send`, and completion inbox records; the standalone doctor,
  provider-probe, and release-audit output paths use the same corrected behavior.
  Backslashes, quotes, control characters, and multibyte text round-trip as valid
  JSON everywhere.

## [0.32.1] - 2026-09-02

### Fixed

- Foremen could miss a completion forever when byte-based tail truncation split a UTF-8 character and the hook silently skipped the undecodable inbox record; writers now sanitise truncated tails, readers retry after repairing invalid bytes, and irrecoverable records are consumed with a FAILED unreadable-record notice.
- Claude Code Desktop foremen were never bound to their session because dispatch only searched process-tree records created for headless workers; dispatch now prefers a valid `CLAUDE_CODE_SESSION_ID`, preventing sessions that share a working directory, or use `/`, from taking each other's notices.

### Changed

- The skill and the routing reminder now state the implementation dispatch parameters (`--mode work --workdir DIR --timeout 3600` or more) and record that the advise default is a read-only worker under a 600 s per-call watchdog that yields no output on implementation tasks.
- The skill gains a `Job lifecycle defaults` section covering the foreman completion inbox, the live mailbox (`jobs.sh send` / `jobs.sh close`), goal orchestration defaults (`omnilane goal`, unlimited budgets unless opted in), and read-only job hygiene commands.

## [0.32.0] - 2026-09-02

### Changed

- Re-evaluated the full routing table against the Artificial Analysis 2026-09 snapshot; the dated figures and method now live in `docs/model-capabilities-2026-09.md`.
- `hardest-coding`: Claude Fable 5.1 xhigh now leads GPT-5.6 Sol xhigh on coding capability.
- `bulk-mechanical`: GPT-5.6 Sol high replaces Terra max, followed by Gemini 3.7 Flash High and Claude Sonnet 5 high.
- `triage`: GPT-5.6 Luna moves from medium to high; Gemini 3.7 Flash Low replaces 3.6 Flash Low.
- `hard-judgment`: Claude Fable 5.1 xhigh replaces Opus 5 xhigh; GPT-5.6 Sol max remains second and Grok 4.6 joins third.
- `taste-final`: Claude Fable 5.1 high replaces Opus 5 high ahead of GPT-5.6 Sol max.
- `consult`: the Claude slot moves to Fable 5.1 high and the Gemini slot to 3.7 Flash High.
- `ui-draft`: Claude Fable 5.1 high replaces Opus 5 high behind GPT-5.6 Sol xhigh.
- `long-context`: Gemini 3.7 Flash Medium replaces 3.1 Pro, GPT-5.6 Terra max replaces Sol high, and Claude Opus 5 moves to medium.
- `fast-agentic`: Gemini 3.7 Flash Medium takes the lead; GPT-5.6 Luna high becomes the fallback.
- `coding-overflow`: Gemini 3.7 Flash High joins behind Grok 4.6 and ahead of Kimi, Qwen, OpenCode, and off.
- Synced configurator catalogs with current CLI surfaces: added `claude-fable-5-1` and Gemini 3.7 Flash effort rows, and removed Gemini 3.5 Flash rows.
- Synced the vote runner's Claude voter to Fable 5.1 high and Gemini voter to 3.7 Flash High.

### Fixed

- Routing and the vote runner no longer pin `grok-4.5`, a model id xAI retired. The `consult`, `live-search`, and `coding-overflow` lanes and the arbitrate grok voter now target `grok-4.6`. A dead model id severs the lane instead of falling through it, because the fallback chain tests whether a vendor CLI is installed, not whether the call succeeded.
- Corrected the `coding-overflow` comment: Artificial Analysis measures Grok 4.6 at the lowest hallucination rate among the frontier rows, the inverse of the previous claim.

## [0.31.0] - 2026-09-01

### Changed

- Goal budgets now default to unlimited. `--budget-jobs N` and `--budget-seconds S` opt in to hard caps; the previous implicit 8-job and 900-second caps are gone. The repeat-failure fuse is not a budget and remains enabled by default.

### Fixed

- `omnilane goal status` no longer fails when its consumer closes the pipe early. It exits 0 instead of raising `BrokenPipeError`, so `| head` and `| grep -q` work under `pipefail`.

## [0.30.0] - 2026-08-31

### Added

- `omnilane goal` — a bounded ledger around dispatch. `goal open` holds job and wall-clock budgets; `goal dispatch` gates each job on the job cap, wall clock, and repeat-failure fuse before it runs. `goal note` records the caller's narrative, `goal status` shows budgets and per-job lines, and `goal close` writes `goals/<id>/report.md`.
- `omnilane doctor` now includes a read-only goal-orchestrator check.

### Changed

- The goal loop lives in the caller. omnilane never runs a planner model; the agent session or human that opened a goal chooses, dispatches, reviews, and closes the work.

## [0.21.0] - 2026-08-30

### Added

- Explicit session-mode selection for background dispatches: `--live` requires a resident session, while `--single-shot` forces a one-shot job. `--live` fails fast for a vendor without live support and names the live-capable vendors; the chosen `session_mode` is recorded in `meta.json`.
- Gemini joins Claude in the live mailbox through the `agy` stream protocol, with the shared protocol implementation in `scripts/lib/live-protocol.sh`.
- `--idle-timeout N` automatically closes an untended live session, records `closed by idle cap after Ns` as its close reason, and writes `idle_timeout` to `meta.json`.
- `tests/test_live_mailbox.sh` is wired into `tests/run.sh`, expanding the suite to 94 checks.

## [0.20.0] - 2026-08-30

### Added

- `docs/roadmap.md` plans threaded dispatch (continue a job instead of
  restarting it) and a live mailbox (message a job while it runs), with a
  per-vendor session capability matrix. `docs/experiments/live-inbox-probe.sh`
  is the probe backing the mailbox claim.

- Finished dispatches now report themselves to the foreman. Each completed job
  writes a private record under `$OMNILANE_HOME/inbox/`, and the bundled Claude
  Code `UserPromptSubmit` hook delivers matching records into the foreman's next
  prompt, so a background dispatch no longer has to be polled. Records are
  scoped by the dispatch `workdir` and, when available, its foreman session,
  claimed at most once, and moved to `inbox/consumed/`. Worker-output tails are
  framed as indented data and stripped of control characters and Unicode
  `U+2028`/`U+2029` separators, so they cannot forge a header or issue
  instructions. Set `OMNILANE_INBOX=0` to disable record creation.
- `.claude-plugin/marketplace.json` makes the repository installable as a Claude
  Code plugin, which is the install path the completion notice needs:
  `claude plugin marketplace add <repo>` then `claude plugin install
  omnilane@omnilane`.
- The published package now ships `hooks/`, `skills/` and `.claude-plugin/`, so
  an npm install carries the hook script instead of only the CLI.
- `install.sh` reports whether the completion notice is active and, when it is
  not, prints the exact commands that enable it; the skill symlink alone does
  not deliver notices.
- `doctor` answers whether the completion notice is live, reading the
  `hooks/hooks.json` of the current checkout rather than the state recorded at
  install time — checking out a branch without the hook silently disables the
  notice while the plugin still reports itself as enabled.
- Claude background dispatches can now stay resident as a live mailbox. A live
  job accepts `jobs.sh send`, `watch`, `tail`, `close`, and `retry`, and records
  lifecycle events in `events.jsonl`. Other vendors explicitly fall back to
  single-shot mode with a `stderr` and `mode-notice.txt` notice; `jobs.sh wait`
  now prints `done exit=N` when the job finishes.
- Foreman completion records are now bound to the Claude session that launched
  the dispatch. The `SessionStart` hook records the `session_id` against the
  parent PID and its start time, making PID reuse safe; dispatch finds that
  identity by walking its ancestors and stamps `foreman_session` into
  `meta.json` and completion records. The inbox consumes a session match first
  and falls back to `workdir` for legacy records, preventing two foremen in one
  repository from taking each other's notices.

## [0.15.0] - 2026-08-28

### Added

- Timed-out Codex jobs now print the absolute path to the matching
  `rollout-*.jsonl` session file, resolved from the first progress event's
  `thread_id`, so an interrupted conversation remains directly inspectable.

### Changed

- Codex runner now invokes `codex exec --json`, streaming JSONL events to
  `out.txt.progress.log` before the run exits or times out. `out.txt` and the
  Jobs display, which reads only `out.txt` and `stderr.log`, remain unchanged.

### Fixed

- Timeout diagnostics no longer blame a usage-limit retry loop without evidence.
  They now state that a timeout does not identify its cause, provide a
  three-step check, and clarify that an empty progress log does not prove the
  run made no progress.


## [0.14.0] - 2026-08-10

### Added

- Optional `omnilane doctor --probe V` and read-only MCP `provider_probe` perform
  one bounded advise-mode live capability check only when explicitly requested;
  reports include routing/timing metadata but never the provider response body.
- Live Board retained-history search and state filters now drive a local
  **Export visible** JSON download that excludes tokens, task/result bodies,
  workdirs, and logs.
- `omnilane benchmark` provides a versioned fixed-workload quality/timing report,
  transparent user-supplied per-call cost estimates, default no-call dry-run,
  and an explicit `--run` provider-call gate.
- CI runs `omnilane doctor --strict --json` against an isolated, offline fixture
  as a post-install acceptance contract.

- `omnilane jobs recommend` and the read-only MCP `jobs_recommend` tool derive
  per-lane vendor suggestions from bounded completed-job metadata. A configurable
  minimum sample gate prevents one-off successes from outranking established
  evidence; neither surface reads task/result bodies or changes routing.
- `omnilane doctor --strict` keeps warning diagnostics intact but exits nonzero
  when any warning is present, so local automation and CI can enforce a complete
  runtime setup. JSON output now includes the applied `strict` policy and makes
  `ok` reflect it.

### Fixed

- `doctor` now validates macOS `stat -f` output before falling back to GNU
  `stat -c`, so owner-only job-store permissions are classified consistently on
  Linux CI instead of becoming a false strict-mode warning.

## [0.13.0] - 2026-08-03

### Changed

- `long-context` now orders on AA-LCR, Artificial Analysis's long-context
  reasoning benchmark, which scores exactly this lane's work: extracting and
  synthesising across long-form documents. Gemini 3.1 Pro leads both fallbacks
  there, so first place is now positively justified rather than merely
  unrevisited. The two fallbacks swapped — GPT-5.6 Sol at `high` precedes
  Claude Opus 5 at `high`.
- Corrected the advice this lane used to give. It sent multi-hop synthesis to
  the Claude candidate on the strength of second-hand figures for a prior model
  generation; on first-party current-generation data Claude is the weakest of
  the three shipped candidates, not the strongest. The claim is gone from
  `routing.yaml` and from all five lane tables.

### Added

- `release-audit --require-tag` now reports whether recently pushed tags have a
  matching GitHub release. v0.11.0 shipped a tag with no release and nothing
  noticed for a week. The check warns rather than fails, skips silently when
  `gh` is absent, unauthenticated or offline so the audit still works in CI,
  excludes the target being released (whose release does not exist yet at audit
  time), and looks only at the few most recent tags — a check that stays yellow
  forever is one everyone learns to ignore.

### Notes

- AA-LCR runs on documents of 10k-100k tokens, so it settles synthesis quality
  across long documents and settles nothing at a full 1M. GPT-5.6 Luna tops
  that table at a fraction of the cost and was deliberately *not* promoted:
  this lane's headline case is the 1M sweep, which the benchmark does not
  reach. See `docs/model-capabilities-2026-07.md`.

## [0.12.0] - 2026-08-03

### Changed

- `hardest-coding` now runs GPT-5.6 Sol at `xhigh` instead of `max`. On
  Artificial Analysis's per-effort Coding Index, Sol at xhigh scores ahead of
  Sol at max and of every Claude tier, at roughly a third less cost per task:
  past xhigh, more effort buys overthinking on this workload rather than
  accuracy. The lane's Claude candidate is unchanged.
- `fast-agentic` now runs GPT-5.6 Luna first, with Gemini 3.6 Flash as the
  second candidate. Luna leads Flash on AA's Agentic Index by a wide margin,
  and OpenAI's 2026-07-30 reprice left it costing a fraction as much per task.
  Flash keeps only a throughput advantage, so put it back in front locally if
  your loops are latency-bound. Both models accept image input, so the lane's
  multimodal checks are unaffected either way.
- Lane comments in `routing.yaml` no longer carry benchmark scores, prices or
  throughput figures. They state why a lane is ordered the way it is, which
  stays true for months; the figures, each with the date it was retrieved, now
  live only in `docs/model-capabilities-2026-07.md`. A number going stale
  should not require a routing-table edit. This refresh found a Coding Agent
  Index figure that had survived two re-bases inside a comment while the docs
  forbade quoting that index at all.

### Added

- **`--mode sysops`**, a third dispatch mode: `work` minus the vendor sandbox,
  for service operations the sandbox denies (`launchctl` and similar). Codex
  runs it with `-s danger-full-access`; every other vendor treats it as plain
  `work`. It hands the worker full access to the machine, so it is an explicit
  per-dispatch flag and cannot be set as a lane default — an invalid `--mode`
  still exits 2 rather than falling through to a write-enabled branch. Codex
  under `work` or `sysops` continues to require a git-repo `--workdir`.
- `routing.local.yaml.example` ships a **value profile**: the same vendors one
  effort notch cheaper, trading about one Intelligence Index point for 30-40%
  off the cost per task, plus a clearly-marked riskier tier for models on the
  cost/intelligence frontier that hallucinate heavily.
- `docs/model-capabilities-2026-07.md` documents AA's two Capability Indices —
  Coding Index (Terminal-Bench v2.1 + SciCode) and Agentic Index (GDPval-AA v2
  + τ³-Banking) — with the composition, weights and the caveat that neither
  carries a version label, so a re-base would arrive silently.

### Fixed

- Corrected the pricing table for OpenAI's 2026-07-30 reprice: GPT-5.6 Terra is
  $2/$12 and Luna is $0.20/$1.20; Sol is unchanged. Subscription quotas are
  unchanged but Terra and Luna now consume fewer credits.
- Replaced the Intelligence Index table, which quoted a 2026-07-24 article, with
  values retrieved from AA on 2026-08-02. AA re-measures, and most rows had
  moved 10-20% on cost per task in the interim.
- Documented that AA's **Coding Index is not the Coding Agent Index**. They
  share no components, and their numbers collide: Claude Opus 5 reads 77.98 on
  the former, right on top of the 77/78 figures circulating for the latter's
  v1.3.

## [0.11.0] - 2026-07-27

No routing changes. The Live Board is now readable in five languages.

### Added

- The Live Board reads in English, Japanese, Korean, Traditional Chinese and
  Simplified Chinese. On first load it follows the browser languages; a switcher
  in the header overrides that and the choice is remembered in `localStorage`.
  Every string is covered, including headings, the search placeholder, filter
  buttons, empty and error states, content markers, and the `aria-label`
  attributes that screen readers announce. `<html lang>` follows the selection.
- Job states are translated for display. The `state-` CSS classes still carry
  the raw value, so status colours are unchanged, and the search index holds
  both spellings: `running` and its translation both match the same job.

### Changed

- Counts use `Intl.PluralRules`, so English distinguishes `1 job` from `2 jobs`
  while languages without that distinction get a single form.
- The locale tables are embedded in `ui/app.js` rather than fetched as a
  separate asset. `scripts/ui.py` deliberately allow-lists exactly three
  read-only files, and translating the board leaves that surface untouched.
- The token contract test no longer bans `localStorage` by name, because the
  language preference needs it. The replacement is narrower and stronger: every
  `localStorage` call must reference `LANGUAGE_STORAGE_KEY`, and the session
  token must only ever reach `sessionStorage`.

## [0.10.4] - 2026-07-26

No lane ordering changes. This release corrects documentation that could send
work to the wrong model, and records the evidence behind the shipped defaults.

### Changed

- Narrowed the `long-context` lane description in `routing.yaml` and in all five
  localized README lane tables. It previously called the lane long-document
  *synthesis* while shipping Gemini first; published multi-needle scores at 1M
  favour Claude by roughly threefold, while Gemini leads single-needle
  retrieval. These are different capabilities with different leaders, and the
  old wording pointed multi-hop work at the wrong candidate. The lane now
  describes retrieval and volume sweeps, and names the Claude candidate for
  integration across scattered sources. Ordering is deliberately unchanged: the
  supporting evidence is secondary and covers prior model generations, which is
  not a sufficient basis for moving a shipped default.

### Fixed

- `docs/model-capabilities-2026-07.md` quoted the Artificial Analysis Coding
  Agent Index at v1.1 while the index had re-based twice more. The same model
  reads 80, 78 or 67 depending on the version and harness a source used, so the
  figure is not portable across versions. The section now records every observed
  value with its provenance, documents the v1.3 composition, and states that the
  index may be cited for ordering but never for a number.
- Documented the writing evidence behind `taste-final`, which previously rested
  entirely on general and agentic indexes that do not measure prose. Added
  EQ-Bench Creative Writing v3, EQ-Bench Longform, and the Lech Mazur
  story-writing benchmark, each read from the publisher. Recorded that Mazur has
  not yet evaluated Claude Opus 5 and that Claude Fable 5 leads that board, so
  the question stays open rather than being presented as settled.
- Added per-effort cost and throughput to the Intelligence Index table, which is
  what justifies the shipped effort levels: `xhigh` reaches the same index score
  as `max` for 30% (Opus 5) and 53% (GPT-5.6 Sol) less per task.

## [0.10.3] - 2026-07-26

### Changed

- Restructured all five localized READMEs for first-time readers: a plain
  "what is this and why would I want it" section now opens the document,
  version history is consolidated into a single section at the bottom instead
  of interrupting the introduction, and a new FAQ answers the recurring
  questions — whether every subscription is required, where code is sent, why
  Claude Fable 5 is absent from the defaults, why the Claude lanes use `xhigh`
  rather than `max`, what happens when a lane's first-choice CLI is missing,
  and whether a dispatched worker can edit files.
- Documented the Claude Fable 5 routing decision with measurements rather than
  cost alone: Artificial Analysis calls Opus 5 (61) and Fable 5 (60)
  "effectively tied" on the Intelligence Index and Epoch AI ranks them the
  other way, but Opus 5 leads AA-Briefcase by 146 Elo and GDPval-AA v2 by 114
  Elo at 20% lower cost per task, so the top Claude tier stays a main-loop
  choice rather than a dispatch target.

### Fixed

- `plugin.json` and `.claude-plugin/plugin.json` still advertised `0.10.0`
  after the 0.10.1 and 0.10.2 releases, so plugin installations reported a
  stale version. Both now track `VERSION`, and the release version test that
  covers them passes again.
- `routing.local.yaml.example` shipped starter profiles pinned to retired
  models: seven `claude-opus-4-8` references now use `claude-opus-5` with
  lane-appropriate effort, and the Gemini 3.5 Flash candidates move to 3.6
  Flash, matching the defaults since 0.10.0.
- Corrected the Artificial Analysis Intelligence Index figures in
  `docs/model-capabilities-2026-07.md` against the source article (index
  points, not percentages; Fable 5 60 and GPT-5.6 Sol 59), added the
  AA-Briefcase / GDPval-AA v2 comparison, and recorded the two results that
  cut against the defaults: Fable 5 leads on factual knowledge, and GPT-5.6 Sol
  leads on presentation quality.
- Replaced the stale "Anthropic positions Fable 5 above Opus 4.8" note in
  `routing.yaml` and `skills/omnilane/SKILL.md`, which had not been updated
  when Opus 5 shipped.

## [0.10.2] - 2026-07-26

### Changed

- Lowered the shipped Claude effort on `hardest-coding` and `hard-judgment`
  from `max` to `xhigh`, matching Anthropic's documented guidance for Claude
  Opus 5: start at `xhigh` for coding and agentic work, keep `high` as the
  floor for other intelligence-sensitive work, and reserve `max` for cases
  where correctness outweighs cost (it can show diminishing returns and
  overthink simpler tasks). Raise it back per lane with
  `omnilane configure set <lane> "<spec>"` if your workload needs it.

### Fixed

- Repaired two dead CHANGELOG compare links that pointed at a `v0.10.0` tag
  which was never published. `0.10.1` now compares against `v0.9.1`, and
  `0.10.0` points at its release commit.

## [0.10.1] - 2026-07-26

### Added

- Added `claude-opus-5` to default routing as the first choice for
  `hard-judgment` and `taste-final`, with a fallback position for the hardest
  coding work.
- Expanded `omnilane configure` across all 13 providers with 106 selectable
  model entries. Codex, Claude Code, Grok Build, and Antigravity use their
  current native catalogs; OpenRouter and OpenCode shortcuts were verified
  against the live OpenRouter catalog. Custom model IDs remain available via
  `c`.
- Added the 2026-07-25 release summary to all five localized READMEs and
  included `README.ja.md` in the NPM package.

## [0.10.0] - 2026-07-22

### Changed

- Moved the default gemini candidates from Gemini 3.5 Flash to Gemini 3.6 Flash
  (released 2026-07-21) in fast-agentic, triage, and bulk-mechanical, and
  updated the Gemini Flash alias. Google reports 17% fewer output tokens at a
  lower output price; Artificial Analysis measures Intelligence Index 50 and
  the highest output speed on its leaderboard. The sibling releases are not
  routable: 3.5 Flash-Lite is absent from the agy CLI and 3.5 Flash Cyber is a
  restricted government/partner pilot. Refreshed the Gemini price table
  (3.6 Flash $1.50/$7.50, 3.5 Flash $1.50/$9.00, 3.5 Flash-Lite $0.30/$2.50).
- Re-audited model-routing evidence against current official sources, corrected
  price/context facts for GPT-5.6, Claude 5, Gemini 3.x, Grok 4.5, and Kimi K3,
  and aligned the canonical skill plus localized READMEs: Gemini 3.1 Pro is
  agentic-capable, while Flash remains preferred for fast repeated loops.
  Default route candidates and fallback order are unchanged.

## [0.9.1] - 2026-07-19

### Fixed

- `configure set` no longer deletes hand-written comments from
  `routing.local.yaml`: it now rewrites only its own stamp header and the lane
  being replaced, so user comments survive a set.

### Added

- Browser-backed UI tests honor `OMNILANE_TEST_REQUIRE_BROWSER=1`, which turns
  a persistent Chrome/Playwright launch failure into a real failure instead of
  a skip — for hosts known to have a working Chrome.

## [0.9.0] - 2026-07-19

### Added

- `omnilane completion fish` prints a Fish completion script
  (`completions/omnilane.fish`): static command, option, and enum completion for
  every public command, including the direct-API vendors and `jobs cancel`/`rm`.
  Load it with `omnilane completion fish | source`. Dynamic lane-name and job-id
  completion remain Bash/Zsh-only for now.
- Five OpenAI-compatible direct-API vendors — `deepseek`, `zai` (GLM),
  `mistral`, `groq`, and `cerebras` — join `openrouter` as CLI-free inference
  lanes (curl + a `<VENDOR>_API_KEY`, advise mode only). A single vendor registry
  in `lib/common.sh` (endpoint, key env, and default model per vendor) now drives
  every vendor-name check in `dispatch.sh` and `jobs.sh`, so adding another
  OpenAI-compatible vendor is a one-line registry entry plus a thin runner
  wrapper. `configure` lists them with suggested models. See
  `docs/model-capabilities-2026-07.md` for the July 2026 model/benchmark snapshot
  behind the routing defaults.
- `omnilane doctor` now reports vendor-CLI availability: which of codex, claude,
  grok, gemini (the `agy` CLI), kimi, qwen, and opencode are reachable, plus
  the direct-API vendors openrouter, deepseek, zai, mistral, groq, and cerebras
  (curl + each `<VENDOR>_API_KEY`). Shown in human and `--json` output;
  the probe mirrors the runners' `*_BIN` overrides and `local.sh` in an isolated
  subshell. It is a `PASS`/`WARN` check and never fails the report.
- MCP server read-only introspection tools: `explain`, `validate`, `dry_run`,
  `jobs_list`, `jobs_stats`, `jobs_audit`, and `doctor` join the existing
  `route`, `list_lanes`, `jobs_status`, and `jobs_result`, so the MCP surface
  mirrors the CLI's full offline read-only surface. All refuse provider calls and
  create no job state; `dry_run` requires an explicit `workdir` only when `mode`
  is `work`. `jobs_stats`/`jobs_audit` accept an optional `last` and `json`.
- `configure set|get|unset|list|diff` non-interactive subcommands: script or
  inspect `routing.local.yaml` without a tty. `set` validates the lane, refuses
  unsafe specs, and rolls back on a structural FAIL; `diff` shows how local
  overrides change the effective table versus the defaults. The interactive menu
  is unchanged.
- `jobs list` and `jobs stats` filters: `--lane` and `--vendor` (and, for
  `list`, `--status running|done`) narrow the output in both human and `--json`
  modes. `list` scans all jobs for up to 20 matches; `stats` filters within its
  `--last` sample and recomputes the success rate and lane/vendor aggregates.
  Invalid filter values exit 2; unfiltered behavior is unchanged.
- `jobs cancel ID`: stop a running background job. Signals the worker's process
  group (SIGTERM, then SIGKILL after a grace period) so the vendor CLI child
  dies too, and leaves a terminal exit recorded — 143 on graceful stop, 137 if
  force-killed. Idempotent on already-finished, dead, or never-backgrounded jobs.
- `jobs rm ID`: delete one job's stored directory (task, output, exit, metadata).
  Refuses a job whose worker is still alive — cancel it first — complementing
  `jobs prune`, which only bulk-deletes completed jobs by count or age.

## [0.8.3] - 2026-07-18

### Added

- Dependency-free MCP stdio server (`omnilane mcp`) exposing routing, lane
  discovery, and background-job status/results to any MCP-capable host.

## [0.8.2] - 2026-07-18

### Added

- `openrouter` vendor: direct OpenRouter API dispatch (curl + `OPENROUTER_API_KEY`,
  no CLI dependency). Advise/consult only — work mode fails hard with guidance —
  and the model slug is mandatory. Hundreds of hosted models become reachable
  from any omnilane install without adding a coding-agent CLI.
- `opencode` vendor: headless `opencode run` dispatch through the OpenCode
  multi-provider aggregator CLI. Advise mode pins OpenCode's built-in read-only
  `plan` agent; work mode uses `--auto`. Appended as the last fallback in the
  default `coding-overflow` chain.

## [0.8.1] - 2026-07-18

### Added

- Claude Code plugin `SessionStart` hook (`hooks/hooks.json`): plugin installs
  now auto-inject the routing reminder (`hooks/routing-instruction.md`) at
  session open (`startup|resume|clear`) via `${CLAUDE_PLUGIN_ROOT}`, with no
  edit to the user's `~/.claude/CLAUDE.md`. The `install.sh` instruction-file
  reminder remains the path for the other CLIs.

## [0.8.0] - 2026-07-18

### Added

- Two new dispatch vendors: `kimi` (Moonshot Kimi Code CLI, binary `kimi`,
  override `KIMI_BIN`) and `qwen` (Alibaba Qwen Code CLI, binary `qwen`,
  override `QWEN_BIN`). Both runners follow the uniform
  `MODE WORKDIR MODEL EFFORT PROMPT_FILE OUTPUT_FILE` contract: advise stays
  read-only (kimi `--plan`; qwen default approvals), work auto-approves
  (kimi `-y`; qwen `--approval-mode yolo`), API-key env is stripped so the
  CLIs use their own subscription logins, and empty output is a failure.
- `coding-overflow` now falls back grok → kimi → qwen before `off`, so the
  quota relief valve works with any one of the three vendors installed.
- Configurator and bash completion know the new vendors; `--vendor kimi|qwen`
  pins them directly. The `vote` panel still accepts the original four
  vendors only.
- Both new runners are contract-tested (argv construction, exit codes,
  empty-output failure) against fake binaries; real-model end-to-end runs
  are pending community feedback — failures surface loudly, never as a
  silent rc=0.

## [0.7.1] - 2026-07-18

### Changed

- Routing defaults refreshed against 2026-07 model data (Artificial Analysis
  Coding Agent Index v1.1, vendor announcements): `hardest-coding` first
  choice moves from GPT-5.6 Sol `xhigh` to `max` — Sol (max) scores 80, the
  current state of the art, retiring the earlier xhigh-beats-max snapshot.
- Claude Opus 4.8 fallbacks on `hardest-coding` and `hard-judgment` move from
  `high` to `xhigh` effort, following Anthropic's published guidance to use
  extra effort for difficult tasks and long-running asynchronous work.

## [0.7.0] - 2026-07-17

### Added

- `install.sh --check` reports missing, drifted, and checkout-owned links and
  selected routing reminders without writing. `--dry-run` previews install or
  uninstall actions without loading machine-local routing code.
- `omnilane completion bash|zsh` prints safe shell completion definitions for
  public commands, routing lanes, and local job IDs without loading executable
  machine-local routing overrides.
- `omnilane release-audit [--json]` provides an offline, read-only release gate
  for version metadata, tracked package contents, executable modes, rollback
  docs, archive reproducibility, and optional annotated-tag verification.
- `dispatch.sh --list`, `--explain`, and `--validate` accept `--json` before or
  after the inspection command and return one versioned JSON envelope without
  invoking a provider or creating job state.
- `dispatch.sh --dry-run` resolves the vendor, overrides, mode, work directory,
  per-call timeout, whole-job timeout, and expected side effects without reading
  task stdin, invoking a provider, or creating job state.
- `jobs.sh --json list|status|result|stats` emits versioned, machine-readable
  local job summaries. JSON result inspection reports only body availability;
  task, output, and stderr bodies remain private.
- `jobs.sh wait ID [--timeout N]` waits read-only for one local background job.
  It preserves the recorded job exit, returns 124 on wait timeout, and 125 for
  a dead worker without a recorded exit.
- `jobs.sh audit [--last N] [--json]` performs a bounded, read-only integrity
  and privacy check of the local job store without printing task or result
  content.
- `dispatch.sh --help` / `-h` and `jobs.sh help` print full usage on stdout
  with exit 0; misuse keeps the stderr usage error with exit 2.
- `jobs.sh tail JOB_ID [--lines N]` peeks at the bounded end of one job's
  public output stream, for running and completed jobs, refusing symlinked
  output paths.
- `jobs.sh retry JOB_ID [--background]` re-dispatches a completed job with its
  recorded lane, vendor, mode, workdir, timeouts, and original task text;
  metadata parsing is fail-closed and running jobs are refused.
- `jobs.sh prune --older-than DAYS` prunes completed jobs by the timestamp
  embedded in the job id; alone it prunes purely by age, and combined with an
  explicit `--keep N` both conditions must hold.

### Fixed

- A bare `jobs.sh` invocation reports usage with exit 2 instead of crashing
  with an unbound-variable error under macOS stock Bash 3.2.
- An empty routing chain (`lane:` with no candidates) no longer aborts
  `--list` mid-table under Bash 3.2; `--validate` now reports it as
  `FAIL <lane> empty-chain` and keeps scanning later lanes.
- `jobs.sh prune` no longer crashes under Bash 3.2 when no job is eligible.
- The configurator's four-voter selection and the vote runner's temp-file
  cleanup no longer hit empty-array expansions under Bash 3.2 `set -u`.

## [0.6.0] - 2026-07-16

### Added

- `dispatch.sh --explain LANE` reports every fallback candidate and the selected
  decision without invoking a provider or creating job state.
- `dispatch.sh --validate` checks the effective routing table for duplicate
  lanes, malformed candidates, unknown vendors, and machine-local reachability
  without invoking a provider.
- `jobs.sh stats [--last N]` summarizes local job outcomes and lane/vendor
  distribution from bounded public metadata without reading task or result bodies.
- `omnilane doctor --json` emits the same read-only health checks as one escaped,
  machine-readable document while preserving the existing failure exit status.
- The Live Board can pin one loaded job as a memory-only reference and compare
  its route and public result with the current selection. Comparison remains
  local, read-only, responsive, and plain-text safe.

### Changed

- Redesigned all five READMEs: a 60-second quickstart section, the feature
  grid folded into How it works, and the Live UI docs promoted to a Live
  Board section with desktop and mobile screenshots
  (`docs/live-board.png`, `docs/live-board-mobile.png`).

### Fixed

- Lock-owner reads no longer leak transient missing-file diagnostics when the
  owner file disappears between the existence check and bounded read; locking
  behavior remains fail-closed.

## [0.5.1] - 2026-07-16

### Added

- A root `VERSION` source of truth, `omnilane --version`, and CI regression
  coverage that keeps both plugin manifests, the changelog, and all five README
  headings aligned.

### Fixed

- Codex `work` remains available outside Git worktrees. When no whole-job
  timeout is configured, Omnilane now reuses the resolved per-call watchdog as
  a process-group fuse for that case (up to 999999999 seconds); expiry cleans
  the supervised process group and returns 124. Without the bundled Perl
  supervisor it warns and retains the existing per-call watchdog path instead
  of blocking work.

## [0.5.0] - 2026-07-15

### Added

- Optional `--job-timeout` and per-lane/global environment controls for one
  aggregate deadline across lock wait, retries, voters, and rounds.
- Preview-first `jobs prune`, read-only `omnilane doctor`, executable gate
  fallback, and explicit dispatch usage/environment validation.
- Bundled-Chromium behavior CI, contribution and security policies, and this
  durable changelog.

### Changed

- Job prompts, results, metadata, PID files, and logs now use owner-only storage
  with bounded control-file parsing and complete JSON escaping.
- Installer ownership rules preserve regular wrappers and symlinks belonging to
  other checkouts; uninstall remains successful after provider removal.
- Empty and invalid stale locks can be recovered without stealing a live owner.
- GitHub Actions now use read-only permissions, stale-run cancellation, and
  verified commit SHA pins.

### Fixed

- Rejected job-ID traversal, symlinked job stores and job directories,
  malformed exit/PID metadata, unbounded PID reads, ambiguous dispatch
  positionals, and invalid timeout/retry/lock controls.
- The whole-job supervisor forwards signals, terminates TERM-ignoring process
  groups, preserves normal exit status, and records timeout exit `124` for
  foreground and background jobs.
- Cross-browser mobile focus restoration tests now wait for the observable
  focus state instead of racing the next animation frame.

### Security

- Prevented terminal-control injection through rejected control values and
  diagnostic output.
- Kept prompts and model answers out of world-readable job artifacts and
  prevented local state commands from following foreign symlinks.

## [0.4.0] - 2026-07-15

### Added

- Natural-language consultation rules and an explicit multi-vendor `consult`
  lane with no silent fallback for named targets.
- `--vendor` selection for direct model consultation.
- Authenticated, loopback-only Live UI with job summaries, details, SSE updates,
  lifecycle commands, desktop/mobile behavior, and real-browser tests.
- Per-call and per-lane watchdog overrides through `--timeout` and
  `OMNILANE_TIMEOUT_<LANE>`.

### Changed

- Published the v0.4.0 guide in English, Traditional Chinese, Simplified
  Chinese, Japanese, and Korean.

## [0.3.0] - 2026-07-13

### Added

- Interactive configurator, global wrapper, opt-in vote panel, fallback model
  documentation, and five-language installer guidance.

### Security

- Replaced routing `eval` with a literal tokenizer.
- Made installer marker removal fail closed and uninstall byte-reversible.
- Added untrusted-data boundaries and cleanup guarantees to vote round two.

## [0.2.1] - 2026-07-13

### Fixed

- Corrected target-directory lock keys and ownership, fail-closed mode
  validation, Grok empty-output handling, background job status, preserved job
  exit codes, read-only Claude advice tools, Gemini workdir behavior, and the
  stock-Perl watchdog fallback.

## [0.2.0] - 2026-07-12

### Added

- Lane fallback chains, the `coding-overflow` lane, background job robustness,
  and a Traditional Chinese README.

## [0.1.0] - 2026-07-12

### Added

- Initial shared routing table, cross-vendor dispatcher, runners, installer,
  and baseline lint fixes.

[Unreleased]: https://github.com/Seraphim0916/omnilane/compare/v0.67.0...HEAD
[0.67.0]: https://github.com/Seraphim0916/omnilane/compare/v0.66.0...v0.67.0
[0.66.0]: https://github.com/Seraphim0916/omnilane/compare/v0.65.0...v0.66.0
[0.65.0]: https://github.com/Seraphim0916/omnilane/compare/v0.64.0...v0.65.0
[0.64.0]: https://github.com/Seraphim0916/omnilane/compare/v0.63.5...v0.64.0
[0.63.5]: https://github.com/Seraphim0916/omnilane/compare/v0.63.4...v0.63.5
[0.63.4]: https://github.com/Seraphim0916/omnilane/compare/v0.63.3...v0.63.4
[0.63.3]: https://github.com/Seraphim0916/omnilane/compare/v0.63.2...v0.63.3
[0.63.2]: https://github.com/Seraphim0916/omnilane/compare/v0.63.1...v0.63.2
[0.63.1]: https://github.com/Seraphim0916/omnilane/compare/v0.63.0...v0.63.1
[0.63.0]: https://github.com/Seraphim0916/omnilane/compare/v0.62.0...v0.63.0
[0.62.0]: https://github.com/Seraphim0916/omnilane/compare/v0.61.0...v0.62.0
[0.61.0]: https://github.com/Seraphim0916/omnilane/compare/v0.60.1...v0.61.0
[0.60.1]: https://github.com/Seraphim0916/omnilane/compare/v0.60.0...v0.60.1
[0.60.0]: https://github.com/Seraphim0916/omnilane/compare/v0.59.0...v0.60.0
[0.59.0]: https://github.com/Seraphim0916/omnilane/compare/v0.58.0...v0.59.0
[0.58.0]: https://github.com/Seraphim0916/omnilane/compare/v0.57.0...v0.58.0
[0.57.0]: https://github.com/Seraphim0916/omnilane/compare/v0.56.0...v0.57.0
[0.56.0]: https://github.com/Seraphim0916/omnilane/compare/v0.55.0...v0.56.0
[0.55.0]: https://github.com/Seraphim0916/omnilane/compare/v0.54.0...v0.55.0
[0.54.0]: https://github.com/Seraphim0916/omnilane/compare/v0.53.0...v0.54.0
[0.53.0]: https://github.com/Seraphim0916/omnilane/compare/v0.52.0...v0.53.0
[0.52.0]: https://github.com/Seraphim0916/omnilane/compare/v0.51.1...v0.52.0
[0.51.1]: https://github.com/Seraphim0916/omnilane/compare/v0.51.0...v0.51.1
[0.51.0]: https://github.com/Seraphim0916/omnilane/compare/v0.50.0...v0.51.0
[0.50.0]: https://github.com/Seraphim0916/omnilane/compare/v0.47.0...v0.50.0
[0.47.0]: https://github.com/Seraphim0916/omnilane/compare/v0.46.0...v0.47.0
[0.46.0]: https://github.com/Seraphim0916/omnilane/compare/v0.45.0...v0.46.0
[0.45.0]: https://github.com/Seraphim0916/omnilane/compare/v0.44.0...v0.45.0
[0.44.0]: https://github.com/Seraphim0916/omnilane/compare/v0.43.1...v0.44.0
[0.43.1]: https://github.com/Seraphim0916/omnilane/compare/v0.43.0...v0.43.1
[0.43.0]: https://github.com/Seraphim0916/omnilane/compare/v0.42.9...v0.43.0
[0.42.9]: https://github.com/Seraphim0916/omnilane/compare/v0.42.8...v0.42.9
[0.42.8]: https://github.com/Seraphim0916/omnilane/compare/v0.42.7...v0.42.8
[0.42.7]: https://github.com/Seraphim0916/omnilane/compare/v0.42.6...v0.42.7
[0.42.6]: https://github.com/Seraphim0916/omnilane/compare/v0.42.5...v0.42.6
[0.42.5]: https://github.com/Seraphim0916/omnilane/compare/v0.42.4...v0.42.5
[0.42.4]: https://github.com/Seraphim0916/omnilane/compare/v0.42.3...v0.42.4
[0.42.3]: https://github.com/Seraphim0916/omnilane/compare/v0.42.2...v0.42.3
[0.42.2]: https://github.com/Seraphim0916/omnilane/compare/v0.42.1...v0.42.2
[0.42.1]: https://github.com/Seraphim0916/omnilane/compare/v0.42.0...v0.42.1
[0.42.0]: https://github.com/Seraphim0916/omnilane/compare/v0.41.1...v0.42.0
[0.41.1]: https://github.com/Seraphim0916/omnilane/compare/v0.40.0...v0.41.1
[0.40.0]: https://github.com/Seraphim0916/omnilane/compare/v0.34.0...v0.40.0
[0.34.0]: https://github.com/Seraphim0916/omnilane/compare/v0.33.0...v0.34.0
[0.33.0]: https://github.com/Seraphim0916/omnilane/compare/v0.32.1...v0.33.0
[0.32.1]: https://github.com/Seraphim0916/omnilane/compare/v0.32.0...v0.32.1
[0.32.0]: https://github.com/Seraphim0916/omnilane/compare/v0.31.0...v0.32.0

[0.31.0]: https://github.com/Seraphim0916/omnilane/compare/v0.30.0...v0.31.0

[0.30.0]: https://github.com/Seraphim0916/omnilane/compare/v0.21.0...v0.30.0

[0.21.0]: https://github.com/Seraphim0916/omnilane/compare/v0.20.0...v0.21.0

[0.20.0]: https://github.com/Seraphim0916/omnilane/compare/v0.15.0...v0.20.0

[0.15.0]: https://github.com/Seraphim0916/omnilane/compare/v0.14.0...v0.15.0

[0.14.0]: https://github.com/Seraphim0916/omnilane/compare/v0.13.0...v0.14.0
[0.13.0]: https://github.com/Seraphim0916/omnilane/compare/v0.12.0...v0.13.0
[0.12.0]: https://github.com/Seraphim0916/omnilane/compare/v0.11.0...v0.12.0
[0.11.0]: https://github.com/Seraphim0916/omnilane/compare/v0.10.4...v0.11.0
[0.10.4]: https://github.com/Seraphim0916/omnilane/compare/v0.10.3...v0.10.4
[0.10.3]: https://github.com/Seraphim0916/omnilane/compare/v0.10.2...v0.10.3
[0.10.2]: https://github.com/Seraphim0916/omnilane/compare/v0.10.1...v0.10.2
[0.10.1]: https://github.com/Seraphim0916/omnilane/compare/v0.9.1...v0.10.1
[0.10.0]: https://github.com/Seraphim0916/omnilane/compare/v0.9.1...1ea55e5
[0.9.1]: https://github.com/Seraphim0916/omnilane/compare/v0.9.0...v0.9.1
[0.9.0]: https://github.com/Seraphim0916/omnilane/compare/v0.8.3...v0.9.0
[0.8.3]: https://github.com/Seraphim0916/omnilane/compare/v0.8.2...v0.8.3
[0.8.2]: https://github.com/Seraphim0916/omnilane/compare/v0.8.1...v0.8.2

[0.8.1]: https://github.com/Seraphim0916/omnilane/compare/v0.8.0...v0.8.1

[0.8.0]: https://github.com/Seraphim0916/omnilane/compare/v0.7.1...v0.8.0
[0.7.1]: https://github.com/Seraphim0916/omnilane/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/Seraphim0916/omnilane/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/Seraphim0916/omnilane/compare/v0.5.1...v0.6.0
[0.5.1]: https://github.com/Seraphim0916/omnilane/compare/v0.5.0...v0.5.1
[0.5.0]: https://github.com/Seraphim0916/omnilane/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/Seraphim0916/omnilane/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/Seraphim0916/omnilane/compare/v0.2.1...v0.3.0
[0.2.1]: https://github.com/Seraphim0916/omnilane/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/Seraphim0916/omnilane/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/Seraphim0916/omnilane/releases/tag/v0.1.0
