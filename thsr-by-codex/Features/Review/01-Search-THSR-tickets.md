# 01 Search THSR Tickets Code Review

## Summary

2026-12-08 完成初版審查與複審。TASK-001 至 TASK-004 均通過。
同日複審出發時間變更，TASK-005 至 TASK-007 均通過。

| Task ID | Issue Date | Status | Description |
| --- | --- | --- | --- |
| TASK-002 | 2026-12-08 | RESOLVED | 日期元件尚未就緒時可能送出錯誤日期。 |
| TASK-002 | 2026-12-08 | RESOLVED | 瀏覽器關閉失敗會覆蓋原本的查詢錯誤。 |
| TASK-004 | 2026-12-08 | RESOLVED | README 的主要使用範例超出官網開放日期。 |
| TASK-005 | 2026-12-08 | RESOLVED | 新增的時間邊界測試超過 Python 行長上限。 |
| TASK-006 | 2026-12-08 | RESOLVED | 新增的表單拒絕測試超過 Python 行長上限。 |

## 驗證紀錄

- 首輪 9 項測試通過。複審執行 `python -B -X utf8 -m unittest discover -s tests -v`，11 項均通過，包含新增的日期元件延遲初始化及逾時後關閉也失敗兩項回歸測試。
- 複審獨立執行 `python -B -X utf8 main.py -m search 2 11 2026/12/09`，結束代碼為 0。台北至左營共回傳 5 筆初始資料，三欄標題正確，首筆為 06:26、08:40、0803，符合 README 的驗證紀錄。
- 已比對官網的去程表格模板、班次定位及無班次字樣。連線驗證涵蓋一筆成功查詢。[台灣高鐵時刻表與票價查詢](https://www.thsrc.com.tw/ArticleContent/a3b630bb-1066-4352-a1ef-58c7b4e8ef7c)
- 出發時間變更獨立執行 `python -B -X utf8 -m unittest discover -s tests -v`，13 項均通過。程式在啟動瀏覽器前拒絕無效或缺漏的時間，並將有效時間傳入表單腳本。開發階段嘗試官網查詢時遇到 `NoSuchDriverException`，新版官網查詢尚未完成驗證。

## Details

### TASK-002 等待日期元件就緒

**Review Issue（P1）**　程式只等待起點下拉選單，接著分別設定日期、讀回日期與點擊查詢。如果官網取得開放日期的非同步請求在讀回之後、送出之前完成，頁面會銷毀並重建日期元件，預設值改回當日。此時程式可能回傳當日車次，使用者無法從三欄結果分辨日期錯誤。此風險由官網初始化程式及目前的 Selenium 指令順序確認。[查詢流程](../../src/thsr_crawler.py#L100)

**Expected Behavior**　遵守官網日期上下限，查詢使用者輸入的日期。

**Suggested Area To Fix**　等待官網的日期元件完成開放區間設定，再設定及讀回日期。提交前確認實際表單仍使用指定日期。以延遲完成日期初始化的測試情境確認查詢不會送出預設日期。

**Resolution（RESOLVED）**　等待日期元件套用日期上下限，並在同一次瀏覽器指令中設定日期、檢查欄位及送出。延遲初始化測試與官網查詢均通過。

### TASK-002 保留查詢錯誤

**Review Issue（P2）**　`finally` 中的 `driver.quit()` 例外會蓋過查詢失敗的 `TimetableSearchError`。以瀏覽器替身使等待先逾時，再讓關閉拋出 `WebDriverException` 即可重現，呼叫端最後收到關閉例外。CLI 因此無法沿用既定失敗提示，並會輸出 Python traceback。[瀏覽器清理](../../src/thsr_crawler.py#L132)

**Expected Behavior**　查詢無法完成時，CLI 顯示有上下文的錯誤訊息並以代碼 1 結束。

**Suggested Area To Fix**　處理與記錄關閉瀏覽器時的例外。查詢也失敗時，保留原本的錯誤。加入逾時和關閉同時失敗的回歸驗證。

**Resolution（RESOLVED）**　關閉瀏覽器時的 `WebDriverException` 已記入日誌。回歸測試確認原本的逾時仍由 `TimetableSearchError` 傳給呼叫端。

### TASK-004 提供可執行的使用範例

**Review Issue（P2）**　README 的主要使用指令指定 `2028/02/29`，在交付時超出官網開放區間，讀者直接執行範例會查詢失敗。[README 使用方式](../../README.md#L13)

**Expected Behavior**　讀者可以依 README 完成實際查詢，並理解官網日期範圍的限制。

**Suggested Area To Fix**　使用動態日期，或在主要範例明確要求替換成官網開放的日期。保留已驗證的歷史紀錄。

**Resolution（RESOLVED）**　README 已明確要求將範例日期替換為官網開放日期，並保留實測指令與結果。

### TASK-005、TASK-006 新增測試的行長

**Review Issue（P3）**　時間邊界測試新增的 `with` 行有 86 字元，表單拒絕測試新增的 `with` 行有 83 字元。[時間邊界測試](../../tests/test_main.py#L41) [表單拒絕測試](../../tests/test_thsr_crawler.py#L125)

**Expected Behavior**　依專案 Python 開發規範，每行程式碼最多 79 字元。[Python 開發規範](../../.codex/skills/python-skill/SKILL.md)

**Suggested Area To Fix**　使用括號將這兩段 `with` 的 context manager 分行。

**Resolution（RESOLVED）**　兩處新增的 `with` 都已分行。複審重跑離線測試，13 項均通過。
