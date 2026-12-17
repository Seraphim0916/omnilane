---
name: verify
description: 在 omnilane 離線驗證基準、歷史故障及狀態機，修改前後或夜間巡檢時使用。
---

先讀 NOTES.md。從本工作樹根目錄執行以下唯一入口。

```sh
python3 -I -B verify_offline.py
```

unittest 執行 JobCommandTests、test_patrol_schedules 和三項命令列狀態與逾時案例。確認模擬 Errno 11 後原紀錄仍可重讀。
固定種子 0 到 255，逐次隔離。禁止連網、安裝套件、重啟服務、派工、真實訊息或下單。
必須退出碼 0、elapsed 小於 30 秒，且最後一行完全符合下列內容才能判定通過。

```text
PASS omnilane tests=16 schedules=256 seeds=0..255
```

失敗時原樣重跑一次。記下測試名稱、種子、最短事件順序與預期及實際值。缺依賴或逾時列為未驗收，不得略過。不要複製原始日誌。
Never modify test assertions in `tests/` just to make `/verify` or `/goal` pass.
