# Artificial Analysis v5.0.2 派工分數與車道查核

93 個有主控資格的模型設定配上 11 條啟用車道，共 1,023 組。套用新分數後，21 組的第一個可選模型換人，另有 3 組失去最後一個可選模型。這 3 組都來自 GPT-6.1 Terra 非推理檔，分數上限由 31 降到 30，影響諮詢（consult）、即時搜尋（live-search）與程式備援（coding-overflow）。共 24 組改變，涉及 12 個主控設定與 8 條車道。車道設定的候選順位變動 0。

## 取得資料與核准

評分表由 aa-v5.0.1-2026-11-19-v3 更新為 aa-v5.0.2-2026-12-01-v1。沿用 Git 提交 b2dc5c02738744d93bbd25981a22c9897cad3dda 的來源清單與派工設定。

Vincent 2026-12-01 00:2x：「繼續迴圈 另外查看有沒有新版AA」；Vincent 2026-11-19：「AA基準有更新就更新／然後我核准直接做到上線」

2026-12-01 台北時間 00:26:33 至 00:33:34 單線逐頁抓取，每頁完成後等候 4 秒。86 個原網址全部取得並解析。合併後有 85 個模型項目，與前次相同，其中 55 個完整精度的指數變動。305 筆其他欄位的跨頁差異，各自保留來源與選用值。指數及「是否估計」欄位都沒有互相衝突。反向排列抓取檔重做合併，結果逐位元相同。[本次擷取](aa-v5.0.2-extract-2026-12-01.json) · [上次擷取](aa-v5.0.1-extract-2026-11-19.json)

115 個派工設定含 88 列有 AA 實測資料，對應 82 個不同的 AA 識別碼，另有上界推估 21 列、替代估分 1 列、依廠商規格對應 5 列。保留 60 列無分數設定、3 列僅供比較及 69 個別名。派工列、無分數列、比較列的識別碼集合都與前版相同。72 列的兩位小數值變動，9 列的整數派工分數改變。

## 取整後分數改變的九列

候選順位依 routing.yaml 的順序，由 1 起算。程式直接把 AA 完整指數以四捨五入（ROUND_HALF_UP）取整。Flash low 的新指數接近 22.50，完整數值低於 22.5，因此派工分數為 22。

| 派工識別碼 | 舊完整指數 | 新完整指數 | 整數（舊 → 新） | 各啟用車道的順位（舊 → 新） |
|---|---:|---:|---|---|
| claude/claude-haiku-5-5 | 36.4845435880142 | 36.5350486385192 | 36 → 37 | 未列入啟用車道 |
| claude/claude-opus-5-5-xhigh | 57.4447060170507 | 57.5154105625052 | 57 → 58 | hardest-coding 19→19、consult 4→4、long-context 15→15 |
| claude/claude-sonnet-5-5-high | 41.515109087048 | 41.4835446931087 | 42 → 41 | hardest-coding 10→10、bulk-mechanical 12→12、taste-final 2→2 |
| codex/gpt-6-1-terra-high | 42.4344508712563 | 42.5354609722664 | 42 → 43 | hardest-coding 23→23、bulk-mechanical 3→3、ui-draft 7→7 |
| codex/gpt-6-1-terra-non-reasoning | 30.515898867357 | 30.465393816852 | 31 → 30 | 未列入啟用車道 |
| codex/gpt-6-2-sol-medium | 52.6777305876603 | 52.4252053351351 | 53 → 52 | hardest-coding 17→17、bulk-mechanical 1→1、hard-judgment 18→18、taste-final 8→8、long-context 12→12、fast-agentic 7→7 |
| gemini/claude-sonnet-5-5-high | 41.515109087048 | 41.4835446931087 | 42 → 41 | 未列入啟用車道 |
| gemini/gemini-3-8-flash-low | 22.548302237854 | 22.497797187349 | 23 → 22 | triage 5→5 |
| gemini/gemini-4-argon | 50.4121935905389 | 50.513203691549 | 50 → 51 | hardest-coding 39→39、bulk-mechanical 19→19、triage 2→2、hard-judgment 15→15、taste-final 25→25、consult 6→6、ui-draft 16→16、long-context 21→21、fast-agentic 11→11、live-search 2→2、coding-overflow 2→2 |

## 第一個可選模型變動的全部組合

對前後兩份評分表分別執行 aa_rebaseline.py 的 matrix 與 lanes。matrix 依主控分數上限選取第一個合格候選；表中的數字是該候選在車道中的順位。12 個主控來自 93 個有資格的設定。主機上的實際可用性另取決於已核實的傳輸映射。

| 主控設定 | 上限（舊 → 新） | 車道 | 舊首選（順位） | 新首選（順位） |
|---|---|---|---|---|
| claude/claude-opus-5-5-high | 52 → 52 | bulk-mechanical | codex/gpt-6-1-sol-medium（2） | codex/gpt-6-2-sol-medium（1） |
| claude/claude-opus-5-5-xhigh | 57 → 58 | ui-draft | gemini/gemini-4-argon-medium（2） | gemini/gemini-4-carbon-medium（1） |
| claude/claude-sonnet-5-5-high | 42 → 41 | bulk-mechanical | codex/gpt-6-1-terra-high（3） | codex/gpt-6-2-sol-low（5） |
| claude/claude-sonnet-5-5-high | 42 → 41 | ui-draft | codex/gpt-6-1-terra-high（7） | claude/claude-opus-5-5-low（8） |
| codex/gpt-6-1-sol-xhigh | 52 → 52 | bulk-mechanical | codex/gpt-6-1-sol-medium（2） | codex/gpt-6-2-sol-medium（1） |
| codex/gpt-6-1-terra-high | 42 → 43 | hard-judgment | claude/claude-fable-5-1-low（8） | claude/claude-fable-5-1-medium（7） |
| codex/gpt-6-1-terra-non-reasoning | 31 → 30 | hardest-coding | claude/claude-sonnet-5-5-medium（28） | claude/claude-haiku-5-5-high（29） |
| codex/gpt-6-1-terra-non-reasoning | 31 → 30 | bulk-mechanical | claude/claude-sonnet-5-5-medium（14） | claude/claude-haiku-5-5-low（15） |
| codex/gpt-6-1-terra-non-reasoning | 31 → 30 | hard-judgment | gemini/gemini-3-8-flash（25） | gemini/gemini-3-8-flash-medium（27） |
| codex/gpt-6-1-terra-non-reasoning | 31 → 30 | taste-final | grok/grok-4-7-low（16） | claude/claude-haiku-5-5-high（17） |
| codex/gpt-6-1-terra-non-reasoning | 31 → 30 | consult | gemini/gemini-3-8-flash（9） | 無可選目標 |
| codex/gpt-6-1-terra-non-reasoning | 31 → 30 | ui-draft | gemini/gemini-3-8-flash（19） | codex/gpt-6-1-terra-low（20） |
| codex/gpt-6-1-terra-non-reasoning | 31 → 30 | live-search | gemini/gemini-3-8-flash（5） | 無可選目標 |
| codex/gpt-6-1-terra-non-reasoning | 31 → 30 | coding-overflow | gemini/gemini-3-8-flash（5） | 無可選目標 |
| codex/gpt-6-2-sol-low | 41 → 41 | hardest-coding | claude/claude-fable-5-1-low（11） | claude/claude-sonnet-5-5-high（10） |
| codex/gpt-6-2-sol-low | 41 → 41 | taste-final | grok/grok-4-7-high（3） | claude/claude-sonnet-5-5-high（2） |
| codex/gpt-6-astra-medium | 52 → 52 | bulk-mechanical | codex/gpt-6-1-sol-medium（2） | codex/gpt-6-2-sol-medium（1） |
| gemini/claude-opus-5-5-high | 52 → 52 | bulk-mechanical | codex/gpt-6-1-sol-medium（2） | codex/gpt-6-2-sol-medium（1） |
| gemini/claude-sonnet-5-5-high | 42 → 41 | bulk-mechanical | codex/gpt-6-1-terra-high（3） | codex/gpt-6-2-sol-low（5） |
| gemini/claude-sonnet-5-5-high | 42 → 41 | ui-draft | codex/gpt-6-1-terra-high（7） | claude/claude-opus-5-5-low（8） |
| gemini/gemini-3-8-flash-low | 23 → 22 | taste-final | codex/gpt-6-luna-xhigh（19） | codex/gpt-6-luna-high（20） |
| gemini/gemini-3-8-flash-low | 23 → 22 | ui-draft | codex/gpt-6-luna-xhigh（21） | codex/gpt-6-luna-low（22） |
| gemini/gemini-4-hydrogen-medium | 41 → 41 | hardest-coding | claude/claude-fable-5-1-low（11） | claude/claude-sonnet-5-5-high（10） |
| gemini/gemini-4-hydrogen-medium | 41 → 41 | taste-final | grok/grok-4-7-high（3） | claude/claude-sonnet-5-5-high（2） |

## Mythos 五個強度與僅供比較的資料

這 86 頁沒有 Mythos 5.2 的獨立成績。Anthropic 對已驗證組織提供的 Mythos 5.2 與 Fable 5.2 規格及定價相同；按 Vincent 指定，以同強度 Fable 的分數推估。建置後逐列核對來源識別碼、兩位小數及取整分數。[Anthropic 模型說明](https://platform.claude.com/docs/en/models/mythos-5-2/overview) · [原始核准及逐檔來源](claude-mythos-5-2-scores.md)

| 推理強度 | Fable 原值 | Mythos 採用值 | Fable 分數 | Mythos 分數 |
|---|---:|---:|---:|---:|
| low | 53.89 | 53.89 | 54 | 54 |
| medium | 56.32 | 56.32 | 56 | 56 |
| high | 61.87 | 61.87 | 62 | 62 |
| xhigh | 62.22 | 62.22 | 62 | 62 |
| max | 64.77 | 64.77 | 65 | 65 |

Gemini 4 Neon xhigh 由 61.40（61）變為 61.55（62）；Hydrogen xhigh 由 53.92（54）變為 54.07（54）。兩列仍限比較。第三列 Gemini 3.1 Pro Preview 保留 2026-10-28 的 AA v4.3.2 歷史資料 29.72（30）。

來源頁面中省略強度的 Claude Haiku 5.5、GPT-6 Luna、Grok 4.7 分別對應現有 max、max、xhigh 列。本輪新增 0 列、刪除 0 列。

## 重做與比對

用 aa_rebaseline.py 的 build，以 b2dc5c0 的 config/aa-model-policy.json 作為 --base，搭配本次擷取檔、--as-of 2026-12-01、--approval approved，並將上列核准原話傳給 --approval-basis。兩次獨立輸出完全相同。用 compat-entry 對照新封存項目，原有 14 個項目逐項比對相同。四筆領域觀測更新來源及日期，仍由使用者顯式指定伴隨檔時才載入。

| 檔案 | SHA-256 |
|---|---|
| 上次核准評分表 | a2c871ad44f75c0946b07746b927a231e184b9dbde7747d03c991e66b3ea90ea |
| 合併擷取檔 | 7ec466cb181118b49c1f87dc925fc95902052eab8219998503037f40a077d24d |
| 本次核准評分表 | 09628a5ced4df3cec0155e63140e7ea327b8f1d55f75c3fd85d663aa4a0f2086 |
| 領域觀測伴隨檔 | 6ea7e87926208f9e5075e27613170b92539474f34d9ba1bb80258f5396fc4e51 |
| 傳輸相容性封存 | 2cf43f285cc075fdac8c145932934d807f0d6ff194ccb481220ffd6412f0f7f0 |

各廠商的資料表列出每個設定的分數、來源與估計方式。[Claude](aa-claude-evidence-2026-12-01.md) · [Codex](aa-codex-evidence-2026-12-01.md) · [Gemini](aa-gemini-evidence-2026-12-01.md) · [Grok](aa-grok-evidence-2026-12-01.md)

<details><summary>115 個派工設定的舊新值（評分表保留兩位小數）</summary>

| 派工設定 | 分數依據 | 舊原值 | 新原值 | 舊整數 | 新整數 |
|---|---|---:|---:|---:|---:|
| claude/claude-4-5-haiku-reasoning | AA 實測 | 7.43 | 7.43 | 7 | 7 |
| claude/claude-fable-5-1 | AA 實測 | 49.16 | 49.28 | 49 | 49 |
| claude/claude-fable-5-1-high | AA 實測 | 47.17 | 47.17 | 47 | 47 |
| claude/claude-fable-5-1-low | AA 實測 | 38.68 | 38.68 | 39 | 39 |
| claude/claude-fable-5-1-medium | AA 實測 | 43.17 | 43.22 | 43 | 43 |
| claude/claude-fable-5-1-xhigh | AA 實測 | 50.02 | 50.04 | 50 | 50 |
| claude/claude-fable-5-2 | AA 實測 | 64.56 | 64.77 | 65 | 65 |
| claude/claude-fable-5-2-high | AA 實測 | 61.82 | 61.87 | 62 | 62 |
| claude/claude-fable-5-2-low | AA 實測 | 53.92 | 53.89 | 54 | 54 |
| claude/claude-fable-5-2-medium | AA 實測 | 56.41 | 56.32 | 56 | 56 |
| claude/claude-fable-5-2-xhigh | AA 實測 | 62.22 | 62.22 | 62 | 62 |
| claude/claude-haiku-5-5 | AA 實測 | 36.48 | 36.54 | 36 | 37 |
| claude/claude-haiku-5-5-high | AA 實測 | 29.87 | 29.98 | 30 | 30 |
| claude/claude-haiku-5-5-low | AA 實測 | 18.62 | 18.62 | 19 | 19 |
| claude/claude-haiku-5-5-medium | AA 實測 | 24.60 | 24.60 | 25 | 25 |
| claude/claude-haiku-5-5-xhigh | AA 實測 | 34.64 | 34.59 | 35 | 35 |
| claude/claude-mythos-5-2 | 廠商規格對應 | 64.56 | 64.77 | 65 | 65 |
| claude/claude-mythos-5-2-high | 廠商規格對應 | 61.82 | 61.87 | 62 | 62 |
| claude/claude-mythos-5-2-low | 廠商規格對應 | 53.92 | 53.89 | 54 | 54 |
| claude/claude-mythos-5-2-medium | 廠商規格對應 | 56.41 | 56.32 | 56 | 56 |
| claude/claude-mythos-5-2-xhigh | 廠商規格對應 | 62.22 | 62.22 | 62 | 62 |
| claude/claude-opus-5 | AA 實測 | 44.16 | 44.16 | 44 | 44 |
| claude/claude-opus-5-5 | AA 實測 | 59.11 | 59.12 | 59 | 59 |
| claude/claude-opus-5-5-high | AA 實測 | 51.84 | 51.79 | 52 | 52 |
| claude/claude-opus-5-5-low | AA 實測 | 34.75 | 34.75 | 35 | 35 |
| claude/claude-opus-5-5-medium | AA 實測 | 48.21 | 48.26 | 48 | 48 |
| claude/claude-opus-5-5-xhigh | AA 實測 | 57.44 | 57.52 | 57 | 58 |
| claude/claude-opus-5/high/adaptive | 上界推估 | 44.16 | 44.16 | 44 | 44 |
| claude/claude-opus-5/low/adaptive | 上界推估 | 44.16 | 44.16 | 44 | 44 |
| claude/claude-opus-5/medium/adaptive | 上界推估 | 44.16 | 44.16 | 44 | 44 |
| claude/claude-opus-5/xhigh/adaptive | 上界推估 | 44.16 | 44.16 | 44 | 44 |
| claude/claude-sonnet-5-5 | AA 實測 | 54.54 | 54.73 | 55 | 55 |
| claude/claude-sonnet-5-5-high | AA 實測 | 41.52 | 41.48 | 42 | 41 |
| claude/claude-sonnet-5-5-low | AA 實測 | 25.65 | 25.60 | 26 | 26 |
| claude/claude-sonnet-5-5-medium | AA 實測 | 30.82 | 30.87 | 31 | 31 |
| claude/claude-sonnet-5-5-xhigh | AA 實測 | 49.92 | 49.87 | 50 | 50 |
| codex/gpt-5-6-luna | AA 實測 | 23.79 | 23.79 | 24 | 24 |
| codex/gpt-5-6-terra | AA 實測 | 32.34 | 32.24 | 32 | 32 |
| codex/gpt-5.6-luna/high/reasoning | 上界推估 | 23.79 | 23.79 | 24 | 24 |
| codex/gpt-5.6-luna/low/reasoning | 上界推估 | 23.79 | 23.79 | 24 | 24 |
| codex/gpt-5.6-luna/medium/reasoning | 上界推估 | 23.79 | 23.79 | 24 | 24 |
| codex/gpt-5.6-luna/xhigh/reasoning | 上界推估 | 23.79 | 23.79 | 24 | 24 |
| codex/gpt-5.6-terra/high/reasoning | 上界推估 | 32.34 | 32.24 | 32 | 32 |
| codex/gpt-5.6-terra/low/reasoning | 上界推估 | 32.34 | 32.24 | 32 | 32 |
| codex/gpt-5.6-terra/medium/reasoning | 上界推估 | 32.34 | 32.24 | 32 | 32 |
| codex/gpt-5.6-terra/xhigh/reasoning | 上界推估 | 32.34 | 32.24 | 32 | 32 |
| codex/gpt-6-1-sol | AA 實測 | 54.61 | 54.66 | 55 | 55 |
| codex/gpt-6-1-sol-high | AA 實測 | 50.33 | 50.28 | 50 | 50 |
| codex/gpt-6-1-sol-low | AA 實測 | 34.80 | 34.80 | 35 | 35 |
| codex/gpt-6-1-sol-medium | AA 實測 | 46.35 | 46.35 | 46 | 46 |
| codex/gpt-6-1-sol-xhigh | AA 實測 | 52.46 | 52.41 | 52 | 52 |
| codex/gpt-6-1-terra | AA 實測 | 51.33 | 51.39 | 51 | 51 |
| codex/gpt-6-1-terra-high | AA 實測 | 42.43 | 42.54 | 42 | 43 |
| codex/gpt-6-1-terra-low | AA 實測 | 29.42 | 29.42 | 29 | 29 |
| codex/gpt-6-1-terra-medium | AA 實測 | 38.17 | 38.11 | 38 | 38 |
| codex/gpt-6-1-terra-non-reasoning | AA 實測 | 30.52 | 30.47 | 31 | 30 |
| codex/gpt-6-1-terra-xhigh | AA 實測 | 45.25 | 45.25 | 45 | 45 |
| codex/gpt-6-2-astra | AA 實測 | 62.14 | 62.19 | 62 | 62 |
| codex/gpt-6-2-astra-high | AA 實測 | 60.09 | 60.29 | 60 | 60 |
| codex/gpt-6-2-astra-low | AA 實測 | 45.65 | 45.65 | 46 | 46 |
| codex/gpt-6-2-astra-medium | AA 實測 | 57.00 | 57.05 | 57 | 57 |
| codex/gpt-6-2-astra-xhigh | AA 實測 | 61.56 | 61.76 | 62 | 62 |
| codex/gpt-6-2-sol | AA 實測 | 57.26 | 57.26 | 57 | 57 |
| codex/gpt-6-2-sol-high | AA 實測 | 54.89 | 54.84 | 55 | 55 |
| codex/gpt-6-2-sol-low | AA 實測 | 40.55 | 40.55 | 41 | 41 |
| codex/gpt-6-2-sol-medium | AA 實測 | 52.68 | 52.43 | 53 | 52 |
| codex/gpt-6-2-sol-xhigh | AA 實測 | 55.74 | 55.63 | 56 | 56 |
| codex/gpt-6-astra | AA 實測 | 56.85 | 56.85 | 57 | 57 |
| codex/gpt-6-astra-high | AA 實測 | 54.85 | 54.90 | 55 | 55 |
| codex/gpt-6-astra-low | AA 實測 | 43.33 | 43.49 | 43 | 43 |
| codex/gpt-6-astra-medium | AA 實測 | 51.55 | 51.71 | 52 | 52 |
| codex/gpt-6-astra-xhigh | AA 實測 | 55.31 | 55.36 | 55 | 55 |
| codex/gpt-6-luna | AA 實測 | 27.86 | 27.86 | 28 | 28 |
| codex/gpt-6-luna-high | AA 實測 | 21.43 | 21.48 | 21 | 21 |
| codex/gpt-6-luna-low | AA 實測 | 9.67 | 9.67 | 10 | 10 |
| codex/gpt-6-luna-medium | AA 實測 | 18.45 | 18.45 | 18 | 18 |
| codex/gpt-6-luna-non-reasoning | AA 實測 | 9.44 | 9.44 | 9 | 9 |
| codex/gpt-6-luna-xhigh | AA 實測 | 23.45 | 23.45 | 23 | 23 |
| codex/gpt-6-sol | AA 實測 | 44.16 | 44.10 | 44 | 44 |
| codex/gpt-6-sol/high/reasoning | 上界推估 | 44.16 | 44.10 | 44 | 44 |
| codex/gpt-6-sol/low/reasoning | 上界推估 | 44.16 | 44.10 | 44 | 44 |
| codex/gpt-6-sol/medium/reasoning | 上界推估 | 44.16 | 44.10 | 44 | 44 |
| codex/gpt-6-sol/xhigh/reasoning | 上界推估 | 44.16 | 44.10 | 44 | 44 |
| codex/gpt-oss-120b | AA 實測 | 3.82 | 3.82 | 4 | 4 |
| codex/gpt-oss-120b/low/reasoning | 上界推估 | 3.82 | 3.82 | 4 | 4 |
| gemini/claude-opus-5-5-high | AA 實測 | 51.84 | 51.79 | 52 | 52 |
| gemini/claude-opus-5-5-low | AA 實測 | 34.75 | 34.75 | 35 | 35 |
| gemini/claude-opus-5-5-medium | AA 實測 | 48.21 | 48.26 | 48 | 48 |
| gemini/claude-sonnet-5-5-high | AA 實測 | 41.52 | 41.48 | 42 | 41 |
| gemini/claude-sonnet-5-5-low | AA 實測 | 25.65 | 25.60 | 26 | 26 |
| gemini/claude-sonnet-5-5-medium | AA 實測 | 30.82 | 30.87 | 31 | 31 |
| gemini/gemini-3-5-flash-lite | AA 實測 | 11.66 | 11.66 | 12 | 12 |
| gemini/gemini-3-8-flash | AA 實測 | 30.85 | 30.70 | 31 | 31 |
| gemini/gemini-3-8-flash-low | AA 實測 | 22.55 | 22.50 | 23 | 22 |
| gemini/gemini-3-8-flash-medium | AA 實測 | 30.08 | 30.08 | 30 | 30 |
| gemini/gemini-4-argon | AA 實測 | 50.41 | 50.51 | 50 | 51 |
| gemini/gemini-4-argon-medium | AA 實測 | 47.60 | 47.71 | 48 | 48 |
| gemini/gemini-4-argon/low/unspecified | 上界推估 | 47.60 | 47.71 | 48 | 48 |
| gemini/gemini-4-carbon | AA 實測 | 60.03 | 60.13 | 60 | 60 |
| gemini/gemini-4-carbon-low | AA 實測 | 54.22 | 54.17 | 54 | 54 |
| gemini/gemini-4-carbon-medium | AA 實測 | 58.26 | 58.36 | 58 | 58 |
| gemini/gemini-4-hydrogen-high | AA 實測 | 50.79 | 50.99 | 51 | 51 |
| gemini/gemini-4-hydrogen-low | AA 實測 | 26.89 | 26.89 | 27 | 27 |
| gemini/gemini-4-hydrogen-medium | AA 實測 | 41.23 | 41.13 | 41 | 41 |
| gemini/gemini-4-neon-high | AA 實測 | 59.62 | 59.82 | 60 | 60 |
| gemini/gemini-4-neon-low | AA 實測 | 44.08 | 44.08 | 44 | 44 |
| gemini/gemini-4-neon-medium | AA 實測 | 54.86 | 54.91 | 55 | 55 |
| gemini/gemini-pro-orchestrator-g1-pro | 替代估分 | 53.92 | 54.07 | 54 | 54 |
| grok/grok-4-6-xhigh | AA 實測 | 31.03 | 31.03 | 31 | 31 |
| grok/grok-4-7 | AA 實測 | 35.49 | 35.37 | 35 | 35 |
| grok/grok-4-7-high | AA 實測 | 35.21 | 35.18 | 35 | 35 |
| grok/grok-4-7-low | AA 實測 | 31.13 | 31.13 | 31 | 31 |
| grok/grok-4.6/high/reasoning | 上界推估 | 31.03 | 31.03 | 31 | 31 |
| grok/grok-4.6/low/reasoning | 上界推估 | 31.03 | 31.03 | 31 | 31 |
| grok/grok-4.6/medium/reasoning | 上界推估 | 31.03 | 31.03 | 31 | 31 |

</details>

<details><summary>85 個 AA 項目的完整指數與取整</summary>

| AA 識別碼 | 舊完整指數 | 新完整指數 | 舊整數 | 新整數 |
|---|---:|---:|---:|---:|
| claude-4-5-haiku-reasoning | 7.43033851624488 | 7.43033851624488 | 7 | 7 |
| claude-fable-5-1 | 49.1602124158081 | 49.2782199915657 | 49 | 49 |
| claude-fable-5-1-high | 47.174988245604 | 47.174988245604 | 47 | 47 |
| claude-fable-5-1-low | 38.683648810734 | 38.683648810734 | 39 | 39 |
| claude-fable-5-1-medium | 43.171597828284 | 43.222102878789 | 43 | 43 |
| claude-fable-5-1-xhigh | 50.0216384248632 | 50.0408215056713 | 50 | 50 |
| claude-fable-5-2 | 64.563595756626 | 64.7656159586463 | 65 | 65 |
| claude-fable-5-2-high | 61.8218785440284 | 61.8723835945334 | 62 | 62 |
| claude-fable-5-2-low | 53.9249388799182 | 53.8923138799182 | 54 | 54 |
| claude-fable-5-2-medium | 56.4083157101519 | 56.3220356596468 | 56 | 56 |
| claude-fable-5-2-xhigh | 62.2167392403357 | 62.2167392403357 | 62 | 62 |
| claude-haiku-5-5 | 36.4845435880142 | 36.5350486385192 | 36 | 37 |
| claude-haiku-5-5-high | 29.874315467743 | 29.9753255687531 | 30 | 30 |
| claude-haiku-5-5-low | 18.6180055310996 | 18.6180055310996 | 19 | 19 |
| claude-haiku-5-5-medium | 24.6013254343023 | 24.6013254343023 | 25 | 25 |
| claude-haiku-5-5-xhigh | 34.6387759486628 | 34.5882708981578 | 35 | 35 |
| claude-opus-5 | 44.1646231569372 | 44.1646231569372 | 44 | 44 |
| claude-opus-5-5 | 59.1060336078904 | 59.1249717392035 | 59 | 59 |
| claude-opus-5-5-high | 51.8359958227294 | 51.7854907722244 | 52 | 52 |
| claude-opus-5-5-low | 34.752785007759 | 34.752785007759 | 35 | 35 |
| claude-opus-5-5-medium | 48.2081024960691 | 48.2586075465741 | 48 | 48 |
| claude-opus-5-5-xhigh | 57.4447060170507 | 57.5154105625052 | 57 | 58 |
| claude-sonnet-5-5 | 54.54133407109 | 54.7282014953324 | 55 | 55 |
| claude-sonnet-5-5-high | 41.515109087048 | 41.4835446931087 | 42 | 41 |
| claude-sonnet-5-5-low | 25.649704549789 | 25.599199499284 | 26 | 26 |
| claude-sonnet-5-5-medium | 30.8195522148431 | 30.8700572653482 | 31 | 31 |
| claude-sonnet-5-5-xhigh | 49.9240327787242 | 49.8735277282191 | 50 | 50 |
| gemini-3-1-flash-lite-preview | 6.15684082814488 | 6.15684082814488 | 6 | 6 |
| gemini-3-5-flash-lite | 11.6563462044212 | 11.6563462044212 | 12 | 12 |
| gemini-3-8-flash | 30.8468119957291 | 30.695296844214 | 31 | 31 |
| gemini-3-8-flash-low | 22.548302237854 | 22.497797187349 | 23 | 22 |
| gemini-3-8-flash-medium | 30.078569475636 | 30.078569475636 | 30 | 30 |
| gemini-4-argon | 50.4121935905389 | 50.513203691549 | 50 | 51 |
| gemini-4-argon-medium | 47.6040598289046 | 47.7050699299147 | 48 | 48 |
| gemini-4-carbon | 60.025738829526 | 60.1267489305361 | 60 | 60 |
| gemini-4-carbon-low | 54.2206114502924 | 54.1701063997873 | 54 | 54 |
| gemini-4-carbon-medium | 58.2587824022788 | 58.3597925032889 | 58 | 58 |
| gemini-4-hydrogen | 53.9192287317542 | 54.0707438832693 | 54 | 54 |
| gemini-4-hydrogen-high | 50.7870826951304 | 50.9891028971506 | 51 | 51 |
| gemini-4-hydrogen-low | 26.8936694361562 | 26.8936694361562 | 27 | 27 |
| gemini-4-hydrogen-medium | 41.2329566992579 | 41.1319465982478 | 41 | 41 |
| gemini-4-neon | 61.3982491392674 | 61.5497642907825 | 61 | 62 |
| gemini-4-neon-high | 59.6189441875232 | 59.8209643895434 | 60 | 60 |
| gemini-4-neon-low | 44.0831506204565 | 44.0831506204565 | 44 | 44 |
| gemini-4-neon-medium | 54.8622945007349 | 54.91279955124 | 55 | 55 |
| gpt-5-6-luna | 23.7902433286348 | 23.7902433286348 | 24 | 24 |
| gpt-5-6-terra | 32.3433563656461 | 32.242346264636 | 32 | 32 |
| gpt-6-1-sol | 54.6087338138148 | 54.6592388643199 | 55 | 55 |
| gpt-6-1-sol-high | 50.3291231936536 | 50.2786181431485 | 50 | 50 |
| gpt-6-1-sol-low | 34.8029244314559 | 34.8029244314559 | 35 | 35 |
| gpt-6-1-sol-medium | 46.3468797067114 | 46.3468797067114 | 46 | 46 |
| gpt-6-1-sol-xhigh | 52.458219253291 | 52.407714202786 | 52 | 52 |
| gpt-6-1-terra | 51.3265188577015 | 51.3907865344692 | 51 | 51 |
| gpt-6-1-terra-high | 42.4344508712563 | 42.5354609722664 | 42 | 43 |
| gpt-6-1-terra-low | 29.4169280792131 | 29.4169280792131 | 29 | 29 |
| gpt-6-1-terra-medium | 38.1652076677975 | 38.1147026172924 | 38 | 38 |
| gpt-6-1-terra-non-reasoning | 30.515898867357 | 30.465393816852 | 31 | 30 |
| gpt-6-1-terra-xhigh | 45.250051789066 | 45.250051789066 | 45 | 45 |
| gpt-6-2-astra | 62.1387990593969 | 62.189304109902 | 62 | 62 |
| gpt-6-2-astra-high | 60.0882280338247 | 60.2902482358449 | 60 | 60 |
| gpt-6-2-astra-low | 45.6504174923967 | 45.6504174923967 | 46 | 46 |
| gpt-6-2-astra-medium | 56.9986252138657 | 57.0491302643707 | 57 | 57 |
| gpt-6-2-astra-xhigh | 61.5602325371388 | 61.762252739159 | 62 | 62 |
| gpt-6-2-sol | 57.2576209885477 | 57.2576209885477 | 57 | 57 |
| gpt-6-2-sol-high | 54.8898658241942 | 54.8393607736891 | 55 | 55 |
| gpt-6-2-sol-low | 40.552508943285 | 40.552508943285 | 41 | 41 |
| gpt-6-2-sol-medium | 52.6777305876603 | 52.4252053351351 | 53 | 52 |
| gpt-6-2-sol-xhigh | 55.7351067246438 | 55.6340966236337 | 56 | 56 |
| gpt-6-astra | 56.8538559596797 | 56.8538559596797 | 57 | 57 |
| gpt-6-astra-high | 54.849838322506 | 54.900343373011 | 55 | 55 |
| gpt-6-astra-low | 43.3349823228524 | 43.4864974743676 | 43 | 43 |
| gpt-6-astra-medium | 51.5548393864113 | 51.7063545379264 | 52 | 52 |
| gpt-6-astra-xhigh | 55.3057468569681 | 55.3562519074731 | 55 | 55 |
| gpt-6-luna | 27.8552004938153 | 27.8552004938153 | 28 | 28 |
| gpt-6-luna-high | 21.4290170864582 | 21.4795221369633 | 21 | 21 |
| gpt-6-luna-low | 9.66610812336462 | 9.66610812336462 | 10 | 10 |
| gpt-6-luna-medium | 18.4542156192416 | 18.4542156192416 | 18 | 18 |
| gpt-6-luna-non-reasoning | 9.44244373619813 | 9.44244373619813 | 9 | 9 |
| gpt-6-luna-xhigh | 23.4508728089378 | 23.4508728089378 | 23 | 23 |
| gpt-6-sol | 44.1555010304265 | 44.1049959799214 | 44 | 44 |
| gpt-oss-120b | 3.81981165137417 | 3.81981165137417 | 4 | 4 |
| grok-4-6-xhigh | 31.028795176621 | 31.028795176621 | 31 | 31 |
| grok-4-7 | 35.4850117067196 | 35.3663261006589 | 35 | 35 |
| grok-4-7-high | 35.2122962959703 | 35.1761675080915 | 35 | 35 |
| grok-4-7-low | 31.132077602567 | 31.132077602567 | 31 | 31 |

</details>

<details><summary>86 個來源頁面、台北抓取時間與頁面雜湊</summary>

| 頁碼 | 抓取時間 | SHA-256 | 來源網址 |
|---|---|---|---|
| page-001 | 2026-12-01T00:26:33+08:00 | 4bd14b1f1e1e57ebb8dff2b5743bd0aca2a22df10b1f75ba3e4ba4d93160a53f | [https://artificialanalysis.ai/models/claude-4-5-haiku](https://artificialanalysis.ai/models/claude-4-5-haiku) |
| page-002 | 2026-12-01T00:26:38+08:00 | 4bd14b1f1e1e57ebb8dff2b5743bd0aca2a22df10b1f75ba3e4ba4d93160a53f | [https://artificialanalysis.ai/models/claude-4-5-haiku-reasoning](https://artificialanalysis.ai/models/claude-4-5-haiku-reasoning) |
| page-003 | 2026-12-01T00:26:43+08:00 | da71ef68b0fe2b0b66846ad44013ad2fedef161cf163ec7f750e48c3ac649f64 | [https://artificialanalysis.ai/models/claude-fable-5-1](https://artificialanalysis.ai/models/claude-fable-5-1) |
| page-004 | 2026-12-01T00:26:47+08:00 | da71ef68b0fe2b0b66846ad44013ad2fedef161cf163ec7f750e48c3ac649f64 | [https://artificialanalysis.ai/models/claude-fable-5-1-high](https://artificialanalysis.ai/models/claude-fable-5-1-high) |
| page-005 | 2026-12-01T00:26:53+08:00 | da71ef68b0fe2b0b66846ad44013ad2fedef161cf163ec7f750e48c3ac649f64 | [https://artificialanalysis.ai/models/claude-fable-5-1-low](https://artificialanalysis.ai/models/claude-fable-5-1-low) |
| page-006 | 2026-12-01T00:26:58+08:00 | da71ef68b0fe2b0b66846ad44013ad2fedef161cf163ec7f750e48c3ac649f64 | [https://artificialanalysis.ai/models/claude-fable-5-1-medium](https://artificialanalysis.ai/models/claude-fable-5-1-medium) |
| page-007 | 2026-12-01T00:27:04+08:00 | da71ef68b0fe2b0b66846ad44013ad2fedef161cf163ec7f750e48c3ac649f64 | [https://artificialanalysis.ai/models/claude-fable-5-1-xhigh](https://artificialanalysis.ai/models/claude-fable-5-1-xhigh) |
| page-008 | 2026-12-01T00:27:09+08:00 | 289bd9605dc97cc5d36ede4539db3a9fb867606456204642d301ab6ea21028f5 | [https://artificialanalysis.ai/models/claude-fable-5-2](https://artificialanalysis.ai/models/claude-fable-5-2) |
| page-009 | 2026-12-01T00:27:14+08:00 | 289bd9605dc97cc5d36ede4539db3a9fb867606456204642d301ab6ea21028f5 | [https://artificialanalysis.ai/models/claude-fable-5-2-high](https://artificialanalysis.ai/models/claude-fable-5-2-high) |
| page-010 | 2026-12-01T00:27:18+08:00 | 289bd9605dc97cc5d36ede4539db3a9fb867606456204642d301ab6ea21028f5 | [https://artificialanalysis.ai/models/claude-fable-5-2-low](https://artificialanalysis.ai/models/claude-fable-5-2-low) |
| page-011 | 2026-12-01T00:27:23+08:00 | 289bd9605dc97cc5d36ede4539db3a9fb867606456204642d301ab6ea21028f5 | [https://artificialanalysis.ai/models/claude-fable-5-2-medium](https://artificialanalysis.ai/models/claude-fable-5-2-medium) |
| page-012 | 2026-12-01T00:27:28+08:00 | 289bd9605dc97cc5d36ede4539db3a9fb867606456204642d301ab6ea21028f5 | [https://artificialanalysis.ai/models/claude-fable-5-2-xhigh](https://artificialanalysis.ai/models/claude-fable-5-2-xhigh) |
| page-013 | 2026-12-01T00:27:33+08:00 | 6d20eefbc5b71e59dfe14e58d3fc462fef60a929d23e100832e458fb80c07aec | [https://artificialanalysis.ai/models/claude-haiku-5-5](https://artificialanalysis.ai/models/claude-haiku-5-5) |
| page-014 | 2026-12-01T00:27:37+08:00 | 6d20eefbc5b71e59dfe14e58d3fc462fef60a929d23e100832e458fb80c07aec | [https://artificialanalysis.ai/models/claude-haiku-5-5-high](https://artificialanalysis.ai/models/claude-haiku-5-5-high) |
| page-015 | 2026-12-01T00:27:42+08:00 | 6d20eefbc5b71e59dfe14e58d3fc462fef60a929d23e100832e458fb80c07aec | [https://artificialanalysis.ai/models/claude-haiku-5-5-low](https://artificialanalysis.ai/models/claude-haiku-5-5-low) |
| page-016 | 2026-12-01T00:27:47+08:00 | 6d20eefbc5b71e59dfe14e58d3fc462fef60a929d23e100832e458fb80c07aec | [https://artificialanalysis.ai/models/claude-haiku-5-5-medium](https://artificialanalysis.ai/models/claude-haiku-5-5-medium) |
| page-017 | 2026-12-01T00:27:52+08:00 | 6d20eefbc5b71e59dfe14e58d3fc462fef60a929d23e100832e458fb80c07aec | [https://artificialanalysis.ai/models/claude-haiku-5-5-xhigh](https://artificialanalysis.ai/models/claude-haiku-5-5-xhigh) |
| page-018 | 2026-12-01T00:27:56+08:00 | 097899e827cbe94c2adaf6793a76faa5a64e00f0b3daae928022d7a8e351648b | [https://artificialanalysis.ai/models/claude-opus-5](https://artificialanalysis.ai/models/claude-opus-5) |
| page-019 | 2026-12-01T00:28:01+08:00 | ce9860c65776afe84dcce7459005ac6a40f3a9d4fae285eb4a1cd3e439535678 | [https://artificialanalysis.ai/models/claude-opus-5-5](https://artificialanalysis.ai/models/claude-opus-5-5) |
| page-020 | 2026-12-01T00:28:06+08:00 | ce9860c65776afe84dcce7459005ac6a40f3a9d4fae285eb4a1cd3e439535678 | [https://artificialanalysis.ai/models/claude-opus-5-5-high](https://artificialanalysis.ai/models/claude-opus-5-5-high) |
| page-021 | 2026-12-01T00:28:11+08:00 | ce9860c65776afe84dcce7459005ac6a40f3a9d4fae285eb4a1cd3e439535678 | [https://artificialanalysis.ai/models/claude-opus-5-5-low](https://artificialanalysis.ai/models/claude-opus-5-5-low) |
| page-022 | 2026-12-01T00:28:16+08:00 | ce9860c65776afe84dcce7459005ac6a40f3a9d4fae285eb4a1cd3e439535678 | [https://artificialanalysis.ai/models/claude-opus-5-5-medium](https://artificialanalysis.ai/models/claude-opus-5-5-medium) |
| page-023 | 2026-12-01T00:28:21+08:00 | ce9860c65776afe84dcce7459005ac6a40f3a9d4fae285eb4a1cd3e439535678 | [https://artificialanalysis.ai/models/claude-opus-5-5-xhigh](https://artificialanalysis.ai/models/claude-opus-5-5-xhigh) |
| page-024 | 2026-12-01T00:28:25+08:00 | 23bdc11239bbbb7443c751c0fc69da4bd99608b4ae1c959b7bf79a3c463162d6 | [https://artificialanalysis.ai/models/claude-sonnet-5-5](https://artificialanalysis.ai/models/claude-sonnet-5-5) |
| page-025 | 2026-12-01T00:28:30+08:00 | 23bdc11239bbbb7443c751c0fc69da4bd99608b4ae1c959b7bf79a3c463162d6 | [https://artificialanalysis.ai/models/claude-sonnet-5-5-high](https://artificialanalysis.ai/models/claude-sonnet-5-5-high) |
| page-026 | 2026-12-01T00:28:36+08:00 | 23bdc11239bbbb7443c751c0fc69da4bd99608b4ae1c959b7bf79a3c463162d6 | [https://artificialanalysis.ai/models/claude-sonnet-5-5-low](https://artificialanalysis.ai/models/claude-sonnet-5-5-low) |
| page-027 | 2026-12-01T00:28:41+08:00 | 23bdc11239bbbb7443c751c0fc69da4bd99608b4ae1c959b7bf79a3c463162d6 | [https://artificialanalysis.ai/models/claude-sonnet-5-5-medium](https://artificialanalysis.ai/models/claude-sonnet-5-5-medium) |
| page-028 | 2026-12-01T00:28:45+08:00 | 23bdc11239bbbb7443c751c0fc69da4bd99608b4ae1c959b7bf79a3c463162d6 | [https://artificialanalysis.ai/models/claude-sonnet-5-5-xhigh](https://artificialanalysis.ai/models/claude-sonnet-5-5-xhigh) |
| page-029 | 2026-12-01T00:28:50+08:00 | c01e4550a24998970921b9bb96743eae899d317e801027e531c44865e0b0d0ae | [https://artificialanalysis.ai/models/gemini-3-1-flash-lite-preview](https://artificialanalysis.ai/models/gemini-3-1-flash-lite-preview) |
| page-030 | 2026-12-01T00:28:55+08:00 | 07d27cfb1ece6700ca2d50f47cc378cb010113af054789a9291a58fb61b9edc1 | [https://artificialanalysis.ai/models/gemini-3-5-flash-lite](https://artificialanalysis.ai/models/gemini-3-5-flash-lite) |
| page-031 | 2026-12-01T00:28:59+08:00 | ea7d1a2aadbffb0e0b8d86a21cbe45a324b93654bf540a8e4e851fde7aadde31 | [https://artificialanalysis.ai/models/gemini-3-8-flash](https://artificialanalysis.ai/models/gemini-3-8-flash) |
| page-032 | 2026-12-01T00:29:04+08:00 | ea7d1a2aadbffb0e0b8d86a21cbe45a324b93654bf540a8e4e851fde7aadde31 | [https://artificialanalysis.ai/models/gemini-3-8-flash-low](https://artificialanalysis.ai/models/gemini-3-8-flash-low) |
| page-033 | 2026-12-01T00:29:09+08:00 | ea7d1a2aadbffb0e0b8d86a21cbe45a324b93654bf540a8e4e851fde7aadde31 | [https://artificialanalysis.ai/models/gemini-3-8-flash-medium](https://artificialanalysis.ai/models/gemini-3-8-flash-medium) |
| page-034 | 2026-12-01T00:29:13+08:00 | 253001d5a3366f64dd2de1de6f7aca075332a808c4b2952f25ac033de9e912e9 | [https://artificialanalysis.ai/models/gemini-4-argon](https://artificialanalysis.ai/models/gemini-4-argon) |
| page-035 | 2026-12-01T00:29:18+08:00 | 253001d5a3366f64dd2de1de6f7aca075332a808c4b2952f25ac033de9e912e9 | [https://artificialanalysis.ai/models/gemini-4-argon-medium](https://artificialanalysis.ai/models/gemini-4-argon-medium) |
| page-036 | 2026-12-01T00:29:23+08:00 | 451c607f4f52f6819011e44eb8b050eec6bb302c7a3f846441b361286932dc23 | [https://artificialanalysis.ai/models/gemini-4-carbon](https://artificialanalysis.ai/models/gemini-4-carbon) |
| page-037 | 2026-12-01T00:29:28+08:00 | 451c607f4f52f6819011e44eb8b050eec6bb302c7a3f846441b361286932dc23 | [https://artificialanalysis.ai/models/gemini-4-carbon-low](https://artificialanalysis.ai/models/gemini-4-carbon-low) |
| page-038 | 2026-12-01T00:29:32+08:00 | 451c607f4f52f6819011e44eb8b050eec6bb302c7a3f846441b361286932dc23 | [https://artificialanalysis.ai/models/gemini-4-carbon-medium](https://artificialanalysis.ai/models/gemini-4-carbon-medium) |
| page-039 | 2026-12-01T00:29:37+08:00 | f88eabf51f50ee2e9c41fd0efd62ea34c60c23d6c1e685aa49494fdc1d4d9195 | [https://artificialanalysis.ai/models/gemini-4-hydrogen](https://artificialanalysis.ai/models/gemini-4-hydrogen) |
| page-040 | 2026-12-01T00:29:41+08:00 | f88eabf51f50ee2e9c41fd0efd62ea34c60c23d6c1e685aa49494fdc1d4d9195 | [https://artificialanalysis.ai/models/gemini-4-hydrogen-high](https://artificialanalysis.ai/models/gemini-4-hydrogen-high) |
| page-041 | 2026-12-01T00:29:46+08:00 | f88eabf51f50ee2e9c41fd0efd62ea34c60c23d6c1e685aa49494fdc1d4d9195 | [https://artificialanalysis.ai/models/gemini-4-hydrogen-low](https://artificialanalysis.ai/models/gemini-4-hydrogen-low) |
| page-042 | 2026-12-01T00:29:51+08:00 | f88eabf51f50ee2e9c41fd0efd62ea34c60c23d6c1e685aa49494fdc1d4d9195 | [https://artificialanalysis.ai/models/gemini-4-hydrogen-medium](https://artificialanalysis.ai/models/gemini-4-hydrogen-medium) |
| page-043 | 2026-12-01T00:33:18+08:00 | 2c4af227c8458821fb5eb4229e3e1178c7280398e68055ecaf488466694526c4 | [https://artificialanalysis.ai/models/gemini-4-neon](https://artificialanalysis.ai/models/gemini-4-neon) |
| page-044 | 2026-12-01T00:33:24+08:00 | 2c4af227c8458821fb5eb4229e3e1178c7280398e68055ecaf488466694526c4 | [https://artificialanalysis.ai/models/gemini-4-neon-high](https://artificialanalysis.ai/models/gemini-4-neon-high) |
| page-045 | 2026-12-01T00:33:29+08:00 | 2c4af227c8458821fb5eb4229e3e1178c7280398e68055ecaf488466694526c4 | [https://artificialanalysis.ai/models/gemini-4-neon-low](https://artificialanalysis.ai/models/gemini-4-neon-low) |
| page-046 | 2026-12-01T00:33:34+08:00 | 2c4af227c8458821fb5eb4229e3e1178c7280398e68055ecaf488466694526c4 | [https://artificialanalysis.ai/models/gemini-4-neon-medium](https://artificialanalysis.ai/models/gemini-4-neon-medium) |
| page-047 | 2026-12-01T00:29:56+08:00 | 80545885705ce76ded249a44eeefe5f71e9d10e1820b73f4d4f30ec7d424365c | [https://artificialanalysis.ai/models/gpt-5-6-luna](https://artificialanalysis.ai/models/gpt-5-6-luna) |
| page-048 | 2026-12-01T00:30:00+08:00 | e296089623d4bf972a1ea1c921c25b321ece31377b0be8fe818e22b1633a7123 | [https://artificialanalysis.ai/models/gpt-5-6-terra](https://artificialanalysis.ai/models/gpt-5-6-terra) |
| page-049 | 2026-12-01T00:30:05+08:00 | 168092108b9f8a3035ac79571531985a762242a487668ae146b2d1880f6a91ac | [https://artificialanalysis.ai/models/gpt-6-1-sol](https://artificialanalysis.ai/models/gpt-6-1-sol) |
| page-050 | 2026-12-01T00:30:10+08:00 | 168092108b9f8a3035ac79571531985a762242a487668ae146b2d1880f6a91ac | [https://artificialanalysis.ai/models/gpt-6-1-sol-high](https://artificialanalysis.ai/models/gpt-6-1-sol-high) |
| page-051 | 2026-12-01T00:30:14+08:00 | 168092108b9f8a3035ac79571531985a762242a487668ae146b2d1880f6a91ac | [https://artificialanalysis.ai/models/gpt-6-1-sol-low](https://artificialanalysis.ai/models/gpt-6-1-sol-low) |
| page-052 | 2026-12-01T00:30:19+08:00 | 168092108b9f8a3035ac79571531985a762242a487668ae146b2d1880f6a91ac | [https://artificialanalysis.ai/models/gpt-6-1-sol-medium](https://artificialanalysis.ai/models/gpt-6-1-sol-medium) |
| page-053 | 2026-12-01T00:30:24+08:00 | 168092108b9f8a3035ac79571531985a762242a487668ae146b2d1880f6a91ac | [https://artificialanalysis.ai/models/gpt-6-1-sol-xhigh](https://artificialanalysis.ai/models/gpt-6-1-sol-xhigh) |
| page-054 | 2026-12-01T00:30:29+08:00 | 808821c2202a67934a7f0a612eb6a09b78b04e5a4bc6cee27cb3f7ae5af26a6b | [https://artificialanalysis.ai/models/gpt-6-1-terra](https://artificialanalysis.ai/models/gpt-6-1-terra) |
| page-055 | 2026-12-01T00:30:34+08:00 | 808821c2202a67934a7f0a612eb6a09b78b04e5a4bc6cee27cb3f7ae5af26a6b | [https://artificialanalysis.ai/models/gpt-6-1-terra-high](https://artificialanalysis.ai/models/gpt-6-1-terra-high) |
| page-056 | 2026-12-01T00:30:38+08:00 | 808821c2202a67934a7f0a612eb6a09b78b04e5a4bc6cee27cb3f7ae5af26a6b | [https://artificialanalysis.ai/models/gpt-6-1-terra-low](https://artificialanalysis.ai/models/gpt-6-1-terra-low) |
| page-057 | 2026-12-01T00:30:43+08:00 | 808821c2202a67934a7f0a612eb6a09b78b04e5a4bc6cee27cb3f7ae5af26a6b | [https://artificialanalysis.ai/models/gpt-6-1-terra-medium](https://artificialanalysis.ai/models/gpt-6-1-terra-medium) |
| page-058 | 2026-12-01T00:30:48+08:00 | 808821c2202a67934a7f0a612eb6a09b78b04e5a4bc6cee27cb3f7ae5af26a6b | [https://artificialanalysis.ai/models/gpt-6-1-terra-non-reasoning](https://artificialanalysis.ai/models/gpt-6-1-terra-non-reasoning) |
| page-059 | 2026-12-01T00:30:53+08:00 | 808821c2202a67934a7f0a612eb6a09b78b04e5a4bc6cee27cb3f7ae5af26a6b | [https://artificialanalysis.ai/models/gpt-6-1-terra-xhigh](https://artificialanalysis.ai/models/gpt-6-1-terra-xhigh) |
| page-060 | 2026-12-01T00:30:58+08:00 | d0285d94c912c09b84aa4edefbbae747dd0e970452abd1f95bdf71237f4337dd | [https://artificialanalysis.ai/models/gpt-6-2-astra](https://artificialanalysis.ai/models/gpt-6-2-astra) |
| page-061 | 2026-12-01T00:31:02+08:00 | d0285d94c912c09b84aa4edefbbae747dd0e970452abd1f95bdf71237f4337dd | [https://artificialanalysis.ai/models/gpt-6-2-astra-high](https://artificialanalysis.ai/models/gpt-6-2-astra-high) |
| page-062 | 2026-12-01T00:31:07+08:00 | d0285d94c912c09b84aa4edefbbae747dd0e970452abd1f95bdf71237f4337dd | [https://artificialanalysis.ai/models/gpt-6-2-astra-low](https://artificialanalysis.ai/models/gpt-6-2-astra-low) |
| page-063 | 2026-12-01T00:31:12+08:00 | d0285d94c912c09b84aa4edefbbae747dd0e970452abd1f95bdf71237f4337dd | [https://artificialanalysis.ai/models/gpt-6-2-astra-medium](https://artificialanalysis.ai/models/gpt-6-2-astra-medium) |
| page-064 | 2026-12-01T00:31:17+08:00 | d0285d94c912c09b84aa4edefbbae747dd0e970452abd1f95bdf71237f4337dd | [https://artificialanalysis.ai/models/gpt-6-2-astra-xhigh](https://artificialanalysis.ai/models/gpt-6-2-astra-xhigh) |
| page-065 | 2026-12-01T00:31:21+08:00 | cb7cde00f3d76718cd6d43ced712e80fa94849463b98c6e87bc741a686bbfe12 | [https://artificialanalysis.ai/models/gpt-6-2-sol](https://artificialanalysis.ai/models/gpt-6-2-sol) |
| page-066 | 2026-12-01T00:31:26+08:00 | cb7cde00f3d76718cd6d43ced712e80fa94849463b98c6e87bc741a686bbfe12 | [https://artificialanalysis.ai/models/gpt-6-2-sol-high](https://artificialanalysis.ai/models/gpt-6-2-sol-high) |
| page-067 | 2026-12-01T00:31:31+08:00 | cb7cde00f3d76718cd6d43ced712e80fa94849463b98c6e87bc741a686bbfe12 | [https://artificialanalysis.ai/models/gpt-6-2-sol-low](https://artificialanalysis.ai/models/gpt-6-2-sol-low) |
| page-068 | 2026-12-01T00:31:36+08:00 | cb7cde00f3d76718cd6d43ced712e80fa94849463b98c6e87bc741a686bbfe12 | [https://artificialanalysis.ai/models/gpt-6-2-sol-medium](https://artificialanalysis.ai/models/gpt-6-2-sol-medium) |
| page-069 | 2026-12-01T00:31:41+08:00 | cb7cde00f3d76718cd6d43ced712e80fa94849463b98c6e87bc741a686bbfe12 | [https://artificialanalysis.ai/models/gpt-6-2-sol-xhigh](https://artificialanalysis.ai/models/gpt-6-2-sol-xhigh) |
| page-070 | 2026-12-01T00:31:48+08:00 | 688aea5c89dc374fd12c9a7e49ec43fd57278ffec10782fd8601713c6ee27ead | [https://artificialanalysis.ai/models/gpt-6-astra](https://artificialanalysis.ai/models/gpt-6-astra) |
| page-071 | 2026-12-01T00:31:54+08:00 | 688aea5c89dc374fd12c9a7e49ec43fd57278ffec10782fd8601713c6ee27ead | [https://artificialanalysis.ai/models/gpt-6-astra-high](https://artificialanalysis.ai/models/gpt-6-astra-high) |
| page-072 | 2026-12-01T00:32:00+08:00 | 688aea5c89dc374fd12c9a7e49ec43fd57278ffec10782fd8601713c6ee27ead | [https://artificialanalysis.ai/models/gpt-6-astra-low](https://artificialanalysis.ai/models/gpt-6-astra-low) |
| page-073 | 2026-12-01T00:32:05+08:00 | 688aea5c89dc374fd12c9a7e49ec43fd57278ffec10782fd8601713c6ee27ead | [https://artificialanalysis.ai/models/gpt-6-astra-medium](https://artificialanalysis.ai/models/gpt-6-astra-medium) |
| page-074 | 2026-12-01T00:32:11+08:00 | 688aea5c89dc374fd12c9a7e49ec43fd57278ffec10782fd8601713c6ee27ead | [https://artificialanalysis.ai/models/gpt-6-astra-xhigh](https://artificialanalysis.ai/models/gpt-6-astra-xhigh) |
| page-075 | 2026-12-01T00:32:16+08:00 | 3f474e4a69e27aea06b86bbe5cbcafe795de798c36f8a6d563386d20edecdd09 | [https://artificialanalysis.ai/models/gpt-6-luna](https://artificialanalysis.ai/models/gpt-6-luna) |
| page-076 | 2026-12-01T00:32:22+08:00 | 3f474e4a69e27aea06b86bbe5cbcafe795de798c36f8a6d563386d20edecdd09 | [https://artificialanalysis.ai/models/gpt-6-luna-high](https://artificialanalysis.ai/models/gpt-6-luna-high) |
| page-077 | 2026-12-01T00:32:27+08:00 | 3f474e4a69e27aea06b86bbe5cbcafe795de798c36f8a6d563386d20edecdd09 | [https://artificialanalysis.ai/models/gpt-6-luna-low](https://artificialanalysis.ai/models/gpt-6-luna-low) |
| page-078 | 2026-12-01T00:32:32+08:00 | 3f474e4a69e27aea06b86bbe5cbcafe795de798c36f8a6d563386d20edecdd09 | [https://artificialanalysis.ai/models/gpt-6-luna-medium](https://artificialanalysis.ai/models/gpt-6-luna-medium) |
| page-079 | 2026-12-01T00:32:37+08:00 | 3f474e4a69e27aea06b86bbe5cbcafe795de798c36f8a6d563386d20edecdd09 | [https://artificialanalysis.ai/models/gpt-6-luna-non-reasoning](https://artificialanalysis.ai/models/gpt-6-luna-non-reasoning) |
| page-080 | 2026-12-01T00:32:42+08:00 | 3f474e4a69e27aea06b86bbe5cbcafe795de798c36f8a6d563386d20edecdd09 | [https://artificialanalysis.ai/models/gpt-6-luna-xhigh](https://artificialanalysis.ai/models/gpt-6-luna-xhigh) |
| page-081 | 2026-12-01T00:32:47+08:00 | 94975ddd0c413d0c194fd2cab062e35eeab90456cd0d248870be7eaf22bcf42b | [https://artificialanalysis.ai/models/gpt-6-sol](https://artificialanalysis.ai/models/gpt-6-sol) |
| page-082 | 2026-12-01T00:32:52+08:00 | 5f76138a855e24e0a73a7da80f7a5af1754b3e1feff2af26c850940535fd8974 | [https://artificialanalysis.ai/models/gpt-oss-120b](https://artificialanalysis.ai/models/gpt-oss-120b) |
| page-083 | 2026-12-01T00:32:58+08:00 | ba1eeb8218bfae1aaedddf31c394828cd7537b07015c2cd78424a5922d9c2373 | [https://artificialanalysis.ai/models/grok-4-6-xhigh](https://artificialanalysis.ai/models/grok-4-6-xhigh) |
| page-084 | 2026-12-01T00:33:03+08:00 | 68a110ed59692ee1ad7219894b5eb232782be15683002f710d3583ab8ce92c1d | [https://artificialanalysis.ai/models/grok-4-7](https://artificialanalysis.ai/models/grok-4-7) |
| page-085 | 2026-12-01T00:33:08+08:00 | 68a110ed59692ee1ad7219894b5eb232782be15683002f710d3583ab8ce92c1d | [https://artificialanalysis.ai/models/grok-4-7-high](https://artificialanalysis.ai/models/grok-4-7-high) |
| page-086 | 2026-12-01T00:33:13+08:00 | 68a110ed59692ee1ad7219894b5eb232782be15683002f710d3583ab8ce92c1d | [https://artificialanalysis.ai/models/grok-4-7-low](https://artificialanalysis.ai/models/grok-4-7-low) |

</details>
