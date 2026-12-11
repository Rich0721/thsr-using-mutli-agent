# 01-Search-THSR-tickets Code Review

## Summary

Review Date: 2026-12-11。TASK-001 ~ TASK-007 全部通過，無 Review Issue、無實作議題。
重新執行 `python -m unittest discover`：21 tests OK。

| Task ID | Issue Date | Status | Description |
|---------|-----------|--------|-------------|
| - | - | - | 無 Review Issue |

## Details

### TASK-001 StationCatalog
通過。STATIONS 對照與計畫一致；非整數、超出範圍、空字串、非正規寫法 (如 "01") 拋 ValueError。

### TASK-002 SearchInputValidator
通過。日期以正規表示式 + strptime 嚴格驗證；時間 HH 00~23、MM 僅 00/30 (Q-004)；同站拋 ValueError (Q-003)，日期範圍未本地檢查。

### TASK-003 CLI Entry
通過。`_CliParser.error()` 改拋例外，使參數數量錯誤、mode 無效亦回傳 2 而非 argparse 預設 exit，符合 Q-002；驗證於呼叫 SearchService 前完成；SearchUnavailableError 輸出指定訊息並回傳 1 (Q-006)。

### TASK-004 ThsrSearchCrawler
通過。定位器、URL、逾時 15 秒、headless 皆集中為模組常數 (Q-005)；操作順序依 search.html；未點擊「顯示更多」；例外包裝為 SearchUnavailableError 且 finally 必呼叫 quit()。額外新增 tests/search/test_crawler.py 為計畫 Testing 要求之覆蓋，未超出範圍。

### TASK-005 TimetableParser
通過。選擇器與欄位索引符合計畫；缺欄位列略過；零筆回傳空 list。

### TASK-006 ResultTableRenderer
通過。欄位順序 出發時間 | 到達時間 | 車次；以 east_asian_width 處理全形寬度；空 list 回傳「查無車次資訊」；未引入 tabulate。

### TASK-007 SearchService
通過。代碼轉站名 -> crawler -> parser；crawler 可注入；例外向上傳遞。

### Code Standard (python-skill)
- 行長 <= 79 字元、匯入每行一個且順序正確、命名與 docstring 格式符合規範。
- 無殘留 debug code、無新增套件清單外依賴。

### Resolution

```text
Status: N/A (無 Review Issue)
```

## Re-Review (2026-12-11) - ISSUE-001 / ISSUE-002 修正

結果：TASK-003、TASK-004、TASK-007 通過，無新 Review Issue。重新執行 `python -m unittest discover`：33 tests OK；所有檔案行長 <= 79 字元。

### TASK-004 ThsrSearchCrawler
- ISSUE-001：`_accept_cookie_dialog` 以 COOKIE_DIALOG_WAIT_SECONDS=5 短等待 `.swal2-confirm`，未出現時直接 return；點擊後以 WAIT_TIMEOUT_SECONDS 等待 `.swal2-container` 消失，逾時由外層包裝為 SearchUnavailableError 且 quit 必被呼叫；位於選票種之前；不使用 `.swal2-cancel`。符合 PM 決議。
- ISSUE-002：WINDOW_SIZE_ARGUMENT 永遠加入；只有 headless 時才加入 HEADLESS_ARGUMENT 與桌面 UA，show_browser 時不覆寫 UA；預設 factory 使用 functools.partial，注入的 factory 優先。符合方案 C。
- 測試涵蓋計畫要求：Cookie 視窗出現/未出現/未消失、cancel 按鈕、options 參數、factory 優先順序。

### TASK-003 CLI Entry
- `--show-browser` 為 store_true，以 keyword 傳入 search_tickets；不影響既有驗證流程與 exit code；測試涵蓋 False/True 與「旗標 + 無效輸入」的情況。

### TASK-007 SearchService
- `show_browser` 參數位於 crawler 之後，docstring 已同步；未注入 crawler 時以 show_browser 建立 crawler，注入時直接使用注入的 crawler；測試完整。

```text
Status: N/A (無 Review Issue)
```
