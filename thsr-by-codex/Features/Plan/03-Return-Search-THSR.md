# 03 Return Search THSR Implementation Plan

## I. Requirement Information

- 需求類型：New Requirement。
- 需求來源：[03 Return Search THSR](../Document/03-Return-Search-THSR.md) 與 [01 Search THSR Tickets](../Document/01-Search-THSR-tickets.md)。
- 新增 `python main.py -m return-search <出發地> <目的地> <出發日期> <出發時間> <回程日期> <回程時間>`。使用官網的去回程表單，在終端依序顯示去程、回程的初始查詢結果。

## II. Requirement List

| Task ID | Component Name | Plan Type | Plan Date | Implementation Status | Development Date | Code Review Date |
| --- | --- | --- | --- | --- | --- | --- |
| TASK-001 | CLI 參數與分段輸出 | MODIFY | 2026-12-24 | DONE | 2026-12-24 | 2026-12-24 |
| TASK-002 | 官網來回程表單與初始結果 | ADD | 2026-12-24 | DEVELOPED DONE | 2026-12-24 | 2026-12-24 |
| TASK-003 | 行為驗證 | MODIFY | 2026-12-24 | DEVELOPED DONE | 2026-12-24 | 2026-12-24 |

## III. Implementation Steps

### TASK-001 CLI 參數與分段輸出

- **檔案與目標**：修改 `main.py` 的 `main(argv)`。目前共用位置參數強制要求訂票的 `token`。按模式驗證尾端參數，讓 `search` 接受四個位置參數、`return-search` 與 `book` 各接受六個。維持原有站名轉換及訂票參數語意。
- **驗證與執行**：沿用 `_parse_date` 和 `_parse_time` 驗證去回程，缺項、額外參數或格式不正確時以 argparse 錯誤結束。官網負責檢查查詢日期的可用範圍與去回程限制。傳入兩組已驗證的日期及時間給 TASK-002。
- **輸出**：依序以「去程:」、「回程:」為標題，重用 `src/timetable_output.py` 的 `format_timetable` 顯示出發時間、到達時間、車次。個別旅程無班次時顯示「查無符合條件的班次」，另一段照常顯示。官網或瀏覽器錯誤沿用 `TimetableSearchError`、標準錯誤輸出及結束代碼 1。

### TASK-002 官網來回程表單與初始結果

- **檔案與目標**：修改 `src/thsr_crawler.py`，新增 `search_return_timetable(origin, destination, departure_date, departure_time, return_date, return_time)`，回傳去程、回程兩個 `TrainSchedule` 清單。沿用 `search_timetable` 的瀏覽器生命週期、等待與錯誤處理。
- **表單**：在同一頁選擇「去回程」，等兩個日期元件就緒後填入並核對兩組日期及時刻，提交一次查詢。保持去程設定後再設定回程，避免去程更新回程可用日期時清除輸入。既有官網起訖欄位、提交與去程結果可作為定位依據。公開頁已確認有回程日期、回程時間和去回程結果標籤。實作時以官網原始碼或渲染 DOM 核對回程欄位與結果容器的實際 ID。若實際 ID 無法驗證，可用票種文字、欄位標籤及分頁連結的目標來定位。
- **結果**：等待兩段初始結果都就緒，沿用列解析與 `TrainSchedule`，保留列順序與車次前導零。若回程分頁因未啟用而隱藏，將解析限制在初始渲染的回程容器，讀取其已存在的列及文字。保留對單程隱藏列的過濾。無班次是有效空清單，未渲染的容器應繼續等待，不能當作查無班次。無須點擊結果分頁、展開班次、查閱詳情或更多資料。[台灣高鐵時刻表與票價查詢](https://www.thsrc.com.tw/ArticleContent/a3b630bb-1066-4352-a1ef-58c7b4e8ef7c)

### TASK-003 行為驗證

- **檔案與目標**：擴充 `tests/test_main.py`、`tests/test_thsr_crawler.py`。驗證站名轉換、回程時間格式、缺少或多餘參數、雙段表格、單段無班次、官網錯誤和瀏覽器釋放。以瀏覽器替身驗證選去回程、欄位值傳遞、初始回程結果位於隱藏分頁、只提交一次。
- **驗收**：執行 `python -m unittest discover -s tests -v`，含原有單程與訂票測試。若網路可用，可用開放日期執行一次官網查詢驗證定位器並記錄結果。單元測試涵蓋核心驗收。

## IV. Impact and Open Questions

- 新增 CLI 模式與內部查詢介面，沿用既有 Selenium 和格式化程式，無新的依賴、設定或資料遷移。
- 去回程欄位與初始結果容器的 DOM 識別方式為整合驗證項目。需求本身無待 PM 確認事項。

## V. Development Verification

- 使用專案虛擬環境執行 `python -m unittest discover -s tests`，40 項測試通過。
- 審查修正後重新執行同一測試命令，42 項測試通過。
- 沙箱無法連線官網，回程欄位與分頁定位採用標籤及分頁連結，尚未以實際網站 DOM 驗證。
