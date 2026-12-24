# 03 Return Search THSR Code Review

## 審查摘要

| 任務 | 建議狀態 | 審查結果 |
| --- | --- | --- |
| TASK-001 | DONE | 來回程參數、分段表格與單程及訂票相容性均有測試。 |
| TASK-002 | REVIEW FIX | 去程容器先於內容出現時，整筆查詢提早失敗。 |
| TASK-003 | REVIEW FIX | 補測去程先顯示空容器、隨後渲染班次的行為。 |

## 審查議題

### P2 去程結果尚在渲染時，來回程查詢立即失敗

狀態為 `OPEN`。`_read_return_result` 沿用 `_read_result`。當 `#timeTableTrain_S` 已可見但尚無車次列或無班次提示時，`_parse_rows` 拋出 `TimetableSearchError`，使 `WebDriverWait` 無法再輪詢。計畫要求尚未渲染時繼續等待。建議在來回程讀取流程區分「等待結果」、「明確無班次」及「已出現但不合法的列」，並以實際讀取去程容器的替身測試覆蓋此情形。[結果讀取](../../src/thsr_crawler.py#L115)

## 驗證

- `venv\Scripts\python.exe -m unittest discover -s tests` 共 40 項通過。
- 官網公開頁可確認有回程日期、回程時間及回程分頁。現有測試模擬 Selenium 回傳值，尚未確認選項文字、欄位關聯、日期元件、分頁定位器及回程結果結構能否在實際提交後匹配。[台灣高鐵時刻表與票價查詢](https://www.thsrc.com.tw/ArticleContent/a3b630bb-1066-4352-a1ef-58c7b4e8ef7c)
