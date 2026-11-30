# Claude Mythos 5.2 分數來源

Anthropic 提供 Claude Mythos 5.2 給通過驗證的組織，代號為 `claude-mythos-5-2`。官方說明它與 Claude Fable 5.2 的規格及定價相同。預設推理強度為 `high`。[模型說明](https://platform.claude.com/docs/en/models/mythos-5-2/overview) · [推理強度](https://platform.claude.com/docs/en/build-with-claude/effort)

2026-11-30 查核時，Artificial Analysis（AA）的網站地圖與公開模型資料均未列出 Mythos 5.2 的獨立成績。當天以 Fable 相同的五種網址格式查 Mythos，五頁均回 HTTP 404。[AA 網站地圖](https://artificialanalysis.ai/sitemap.xml) · [AA 的 Fable 5.2 資料](https://artificialanalysis.ai/models/claude-fable-5-2)

Vincent 2026-11-30：「修omnilane 把mythos加入 分數跟fable一樣 不然就去查AA」。快照 `aa-v5.0.1-2026-11-19-v3` 因此採用 11-19 已釘選的 Fable 逐檔分數。右欄是 11-30 在 AA 查到的 Fable 原值，供複核資料日期。[前版 Claude 評分明細](aa-claude-evidence-2026-11-19-v2.md)

| 推理強度 | 11-19 Fable 原表 | Mythos 派工分數 | 11-30 AA 公開 Fable 原值 |
|---|---:|---:|---:|
| low | 53.92 | 54 | 53.8923138799182 |
| medium | 56.41 | 56 | 56.3220356596468 |
| high | 61.82 | 62 | 61.8723835945334 |
| xhigh | 62.22 | 62 | 62.2167392403357 |
| max | 64.56 | 65 | 64.7656159586463 |

2026-12-01 重抓的 86 個來源頁面也沒有獨立的 Mythos 成績。AA v5.0.2 快照採用同檔 Fable 原值，依 low、medium、high、xhigh、max 順序，表內記為 53.89、56.32、61.87、62.22、64.77，整數分別為 54、56、62、62、65。[本次 Claude 評分明細](aa-claude-evidence-2026-12-01.md)

五列均設 `estimated=true`、`aa_slug=null`。`score_source=vendor-equivalent` 記錄本專案核准的分數對應，`proxy_of` 指向相同強度的 Fable 實測列。載入時核對原值與整數分數。呼叫者可用的上限取本身分數與繼承上限的較小值。

身分與傳輸分開驗證。目標代號始終為 `claude-mythos-5-2`，在每台主機上都需要自己的供應商權限及該強度的傳輸證明。[主機傳輸驗證](../transport-overlay.md)
