# 03 Return Search THSR Code Review

## 審查摘要

| 任務 | 建議狀態 | 審查結果 |
| --- | --- | --- |
| TASK-001 | DONE | 來回程參數、分段表格與單程及訂票相容性均有測試。 |
| TASK-002 | DONE | 去程容器先顯示時會繼續等待班次，欄位錯誤仍會回報。 |
| TASK-003 | DONE | 測試涵蓋去程容器延遲渲染、回程無班次及去程欄位錯誤。 |

## 審查議題

### P2 去程結果尚在渲染時，來回程查詢立即失敗

狀態為 `RESOLVED`。原先去程容器已可見但尚無班次列或提示時，查詢會提前失敗。來回程模式現在會等待去程容器出現可見列或明確的無班次訊息。若已出現班次但欄位不合法，仍會拋出 `TimetableSearchError`。複審確認回歸測試覆蓋上述行為。[結果讀取](../../src/thsr_crawler.py#L122)

## 驗證

- `venv\Scripts\python.exe -m unittest discover -s tests` 共 42 項通過。
- 官網公開頁可確認有回程日期、回程時間及回程分頁。現有測試模擬 Selenium 回傳值，尚未確認選項文字、欄位關聯、日期元件、分頁定位器及回程結果結構能否在實際提交後匹配。[台灣高鐵時刻表與票價查詢](https://www.thsrc.com.tw/ArticleContent/a3b630bb-1066-4352-a1ef-58c7b4e8ef7c)
