After `/compact` or cold start, read `NOTES.md` first before planning edits.

# AGENTS.md — omnilane 專案工作規範

跨執行期模型路由與派工工具（支援 Claude Code、Codex、Grok Build、Antigravity），依任務類型與當下可用供應商將工作派往對應車道（lane）。修改前請先對照實際程式碼與測試，勿憑印象假設介面。

## 關鍵路徑
- `bin/omnilane`、`scripts/dispatch.sh`：CLI 主入口與跨執行期派工核心。
- `routing.yaml`、`config/aa-model-policy.json`：車道定義與模型評分政策正本。
- `scripts/aa_rebaseline.py`、`scripts/ui.py`、`scripts/mcp-server.sh`：評分重算、本機標準函式庫介面與 MCP 伺服器。
- `adapters/`、`hooks/`、`plugins/`：各執行期轉接器、阻擋掛鉤與外掛包裝。
- `tests/run.sh`、`tests/offline_env.py`、`tests/test_*.py`：離線環境隔離整合測試與單元測試。

## 相容性與安全硬邊界
- **殼層與直譯器相容性**：所有 `.sh` 腳本必須相容 macOS 內建 **Bash 3.2**（禁止使用 Bash 4+ 專屬語法如關聯陣列 `declare -A`、`readarray`、`${var,,}`）；`scripts/ui.py` 僅限使用 Python 3.9+ 標準函式庫，核心路由路徑不依賴 Node.js 或外部 API 金鑰。
- **預設安全模式**：未顯式指定時預設為唯讀建議模式（`advise`），不得在未授權下自動升格為寫入模式（`work`）。
- **身分與深度防偽**：代理執行期嚴禁自行設定或偽造 `OMNILANE_AA_OPERATOR_ASSERTED_HUMAN=1`，亦不得繞過 `OMNILANE_DEPTH` 與 `caller-context` 檢查。
- **私密與本機狀態隔離**：嚴禁將 `~/.omnilane`、`local.sh`、個人路徑、API 金鑰、權杖或真實對話紀錄寫入版控。
- **公開介面同步**：若變更公開 CLI 旗標、車道語意或安裝流程，須同步檢視並更新根目錄五語系 `README*.md`。

## 驗證指令（改碼後必跑）
1. 快速靜態與語法檢查（`bash -n`、`shellcheck`、`py_compile`、版號同步）：`rtk bash scripts/check.sh --quick`
2. 完整離線驗證（含 `unittest` 與 `tests/offline_env.py` 隔離之端到端 `tests/run.sh`，不打真實外部模型）：`rtk bash scripts/check.sh`
- 回報變更時請附上實際跑過的檢查指令與結果摘要；未跑完整 `scripts/check.sh` 前不得宣稱測試全綠。
