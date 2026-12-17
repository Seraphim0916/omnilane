# omnilane 從磁碟接手

從 bin/omnilane、scripts/dispatch.sh、scripts/jobs.sh 進入。路由依 routing.yaml 和 config/aa-model-policy.json 選可用執行者，不替操作者增加權限。保留 Bash 3.2、預設 advise、明確的 work 授權、caller-context、模型和強度精確配對及 Artificial Analysis 評分上限。繼承執行環境不等於滿足目標。禁止偽造人工身分。

- scripts/lib/common.sh 的 depth_guard 拒絕 OMNILANE_DEPTH ≥ 1，退出碼 86。格式錯誤回 2。不要清掉上游深度後重派。
- scripts/lib/native.py 以 jobs/<id>/native.lock 序列化 complete-native 與 cancel，以原子替換發布 native.json。pending 可轉 completed 或 cancelled，公開狀態分別是 done 和 cancelled。expired 是唯讀觀察，遲到結果仍能結案。命令列工作另有 running 與逾時退出碼 124，別把兩套狀態混寫。
- scripts/lib/probe_failure.py 的額外重試以同一輪的列名和 answered_again 計數。改寫內容不能重領。暫時性錯誤由另一層處理。沒有跨新工作識別碼的全域語意重試保證。
- tests/test_patrol_schedules.py 用假能力、假回應和真檔案鎖。完整檢查另見 AGENTS.md。不要匯入私人 local.sh 或呼叫供應商。

## 隔離驗證

新工作樹先執行一次 `bash scripts/link-verify.sh`，在本機建立 .claude/skills/verify 指向 .agents/skills/verify。發版稽核禁止任何受追蹤的符號連結，故只追蹤正本與建置腳本。腳本遇到不同目標會保留現場並退出。夜間驗證不建立或修改連結。

從根目錄執行 `python3 -I -B verify_offline.py`，判定見 .agents/skills/verify/SKILL.md。
每次建立新的 HOME 和 TMPDIR。OMNILANE_HOME 須指向暫存區內的假家目錄。測試使用獨立的 jobs/，禁止沿用正式目錄。
驗證不開連接埠。另做本機測試時用 PORT=0 讓系統配置，明確傳給支援的測試程式，不假設產品會讀 PORT。僅複製 .worktreeinclude 清單中的公開範本或依賴清單。

2026-12-14 至 12-15 曾發生 iCloud CloudDocs 整目錄移動協調失敗（Errno 11）。先確認來源已下載、大小及內容相符，再逐檔複製並回讀，保留原件。空檔或暫時鎖定不能當作已完成。離線測試只模擬故障條件。
