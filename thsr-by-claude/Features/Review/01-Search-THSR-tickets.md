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
