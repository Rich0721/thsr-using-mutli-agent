# 01 Search THSR Tickets Implementation Plan

## I. Requirement Information

- 需求來源：[01 Search THSR Tickets](../Document/01-Search-THSR-tickets.md)
- 需求類型：New Requirement（初版）、Requirement Change（出發時間）
- 交付：Python 命令列程式、自動化測試與 README 使用說明。

## II. Requirement Summary

以 `python main.py -m search <出發地> <目的地> <出發日期> <出發時間>` 查詢官方高鐵網站的單程時刻表。出發地與目的地使用需求文件定義的代碼。日期必須是有效的 `YYYY/MM/DD`。出發時間為必填，採 24 小時制 `HH:MM`，`HH` 為 `00` 至 `23`，`MM` 為 `00` 或 `30`。終端依官網初次查詢結果的順序顯示「出發時間」、「到達時間」、「車次」三欄，無班次或無法取得資料時顯示對應提示。

程式選擇單程，將使用者指定的日期與時間填入官網去程表單。提交「查詢」後只讀取初始顯示的去程班次，保留車次前導零和原始排序。功能範圍限於時刻表查詢。[台灣高鐵時刻表與票價查詢](https://www.thsrc.com.tw/ArticleContent/a3b630bb-1066-4352-a1ef-58c7b4e8ef7c)

輸入代碼使用下列契約。網站下拉選項透過站名對應，避免依網站順序或索引選站。官方另有雲林站，需求未提供雲林的代碼。[台灣高鐵雲林站資訊](https://www.thsrc.com.tw/ArticleContent/5f4c7bb0-c676-4e39-8d3c-f12fc188ee5f)

| 代碼 | 車站 | 代碼 | 車站 |
| --- | --- | --- | --- |
| 1 | 南港 | 7 | 台中 |
| 2 | 台北 | 8 | 彰化 |
| 3 | 板橋 | 9 | 嘉義 |
| 4 | 桃園 | 10 | 台南 |
| 5 | 新竹 | 11 | 左營 |
| 6 | 苗栗 | | |

## III. Requirement List

| Task ID | Component Name | Plan Type | Plan Date | Implementation Status | Development Date | Code Review Date |
| --- | --- | --- | --- | --- | --- | --- |
| TASK-001 | 查詢指令與參數驗證 | ADD | 2026-12-08 | DONE | 2026-12-08 | 2026-12-08 |
| TASK-002 | 高鐵網頁查詢與初次結果讀取 | ADD | 2026-12-08 | DONE | 2026-12-08 | 2026-12-08 |
| TASK-003 | 終端表格與提示 | ADD | 2026-12-08 | DONE | 2026-12-08 | 2026-12-08 |
| TASK-004 | 執行環境與使用說明 | ADD | 2026-12-08 | DONE | 2026-12-08 | 2026-12-08 |
| TASK-005 | 出發時間參數與驗證 | MODIFY | 2026-12-08 | DONE | 2026-12-08 | 2026-12-08 |
| TASK-006 | 官網表單使用指定的出發時間 | MODIFY | 2026-12-08 | DONE | 2026-12-08 | 2026-12-08 |
| TASK-007 | 使用說明與驗證紀錄 | MODIFY | 2026-12-08 | DONE | 2026-12-08 | 2026-12-08 |

## IV. Technical Stack

- Python 3.14.5，Selenium 4.15.2，依 `AGENTS.md`。由 Chrome 與版本相容的 ChromeDriver 執行瀏覽器自動化。以 Selenium 讀取渲染後的元素，單元測試使用 `unittest` 與 `unittest.mock`。
- 初始專案只有需求、代理人指引及 README。沒有既有入口、應用程式碼、測試、HTTP API 或資料庫。依專案規範將功能放在 `src/`、測試放在 `tests/`。主要設定限於官網 URL、頁面定位器及等待上限。直接相依僅安裝 Selenium。
- 本工作區已確認 Python 3.14.5 與 Chrome 存在。預設網路權限下無法直連官網。實作階段已透過核准連線取得官網原始碼，並由 Selenium 啟動 Chrome、設定出發日期、提交查詢及取得初始結果。[TASK-002 整合議題](../Issue/01-Search-THSR-tickets.md)

## V. Implementation Steps

下列 TASK-001 至 TASK-004 為初版交付紀錄。出發時間變更依 TASK-005 至 TASK-007 實作。

### TASK-001 查詢指令與參數驗證

- **檔案與目標**　新增 `main.py` 的 `main(argv)`、參數解析與驗證，及 `src/__init__.py` 作為套件入口。以標準函式庫 `argparse`、`datetime` 重用既有能力。
- **目前與預期行為**　目前無命令列入口。完成後接受 `-m search` 與三個位置參數，將站碼轉換成站名、日期轉換成 `date`，再傳給 TASK-002。先檢查四位年、兩位月和日及斜線，再驗證日曆日期。
- **錯誤處理**　缺少或多餘參數、未知模式、未知站碼、起訖同站與日期格式或日期值錯誤，均在啟動瀏覽器前提示，並依 `argparse` 慣例回傳代碼 `2`。日期是否在官網開放區間由官網處理。
- **測試**　新增 `tests/test_main.py`。驗證 `2 11 2028/02/29` 傳入台北、左營和正確日期，驗證無效日期、未補零日期、站碼 `12`、同站及缺少參數時不啟動查詢。

### TASK-002 高鐵網頁查詢與初次結果讀取

- **檔案與目標**　新增 `src/thsr_crawler.py` 的 `search_timetable(origin, destination, departure_date)`、`TrainSchedule` 三欄資料型別和 `TimetableSearchError`。由此模組集中管理網站互動，命令列層只依賴查詢及結果。
- **目前與預期行為**　目前無資料擷取流程。使用 Selenium WebDriver 瀏覽官網，依站名選取起訖、設定去程日期與表單所需條件，提交一次標準「查詢」。若站名僅有台／臺或「站」字尾差異，於網站比對層正規化。
- **實作**　依已查閱的官網原始碼，起訖下拉選單為 `#select_location01` 和 `#select_location02`，單程是 `#typesofticket` 的 `tot-1`，提交是 `#start-search`。透過日期元件設定 `#Departdate03` 並讀回確認 `YYYY/MM/DD`，遵守網站元件的日期上下限。官網會讀取必填的 `#outWardTime` 篩選班次，使用當日可用的最早時刻。以 `WebDriverWait` 等待表單和查詢完成。
- **結果定位**　官網原始碼將 `#tempTimeTable` 的初始分頁渲染至 `#ttab-01`。每筆班次是 `a.tr-row[name="timeTable"]`，兩個 `.tr-td > span.font-16r.darkgray` 依序放置出發與到達時刻，`.tr-td.train` 放置車次。維持初始可見範圍，省略更多車次、車次詳情、購票等後續動作。無班次判斷以去程結果中的官網明確訊息為準。以上為原始碼證據，需以實際提交確認渲染結果。
- **錯誤處理**　官網明確顯示無班次時回傳空清單。啟動、逾時、表單拒絕及預期資料結構變動時拋出有上下文的 `TimetableSearchError`。瀏覽器成功建立後在所有處理路徑釋放資源。若紀錄供除錯的資訊，以 `logging` 記錄查詢階段和例外類型。
- **測試**　新增 `tests/test_thsr_crawler.py`，用瀏覽器替身或代表性 DOM 測試表單選值、單次提交、初始結果欄位與順序，以及車次前導零。驗證隱藏列排除、無班次、逾時及關閉瀏覽器。保留一筆可重跑的官網驗證紀錄，標明指令、結果或環境阻礙。

### TASK-003 終端表格與提示

- **檔案與目標**　新增 `src/timetable_output.py` 的 `format_timetable(rows)`，由 `main.py` 使用 TASK-002 的資料型別和錯誤。
- **目前與預期行為**　目前無顯示功能。成功時標題依序為「出發時間」、「到達時間」、「車次」，輸出至標準輸出，保持全形標題及內容對齊。可用標準函式庫 `unicodedata` 計算中文字元顯示寬度。
- **錯誤處理**　有效查詢且官網回報沒有班次時，輸出「查無符合條件的班次」，回傳代碼 `0`。無法完成查詢時將可理解的失敗提示寫至標準錯誤，回傳代碼 `1`。
- **測試**　沿用 `tests/test_main.py`，驗證三個欄位依序輸出並保留列順序與前導零。分別測空結果、查詢失敗的訊息、輸出串流及結束代碼。

### TASK-004 執行環境與使用說明

- **檔案與目標**　新增 `requirements.txt` 固定 `selenium==4.15.2`，修改 `README.md`。
- **目前與預期行為**　README 目前只有標題。加入環境與相依安裝方式、相容 ChromeDriver 的準備方式、站碼表、日期格式、指令、三欄輸出示例與測試命令。辨別「查無班次」與瀏覽器或網站故障。
- **驗證**　於 Python 3.14.5 執行 `python -m unittest discover -s tests -v`。環境可連線時，使用網站開放的日期執行一筆實際查詢，比對終端資料與官網初次去程結果。環境受限時保留實際錯誤與離線驗證結果。

### TASK-005 出發時間參數與驗證

- **檔案與目標**　修改 `main.py` 的 `main(argv)`，新增出發時間解析，並更新 `tests/test_main.py`。
- **目前與預期行為**　初版接受起站、訖站、日期三個位置參數。新增第四個必填位置參數 `departure_time`，接受兩位小時、半形冒號、兩位分鐘的 24 小時制 `HH:MM`。小時限 `00` 至 `23`，分鐘限 `00` 或 `30`。將驗證後的時間與既有日期一起傳入 TASK-006。
- **實作與錯誤處理**　沿用 `argparse` 的參數型別驗證及錯誤提示。時間缺漏、格式或數值無效時回傳代碼 `2`，且不啟動瀏覽器。原有三參數指令需補上時間。沿用站碼、日期驗證及查詢錯誤處理。
- **驗證**　確認有效時間能傳給查詢函式，涵蓋 `00:00`、`23:30` 及非午夜半點。缺少時間、`7:30`、`24:00`、`07:15` 皆須在查詢前拒絕。調整既有測試輸入，維持日期、站碼、輸出及錯誤行為的驗證。

### TASK-006 官網表單使用指定的出發時間

- **檔案與目標**　修改 `src/thsr_crawler.py` 的 `search_timetable(origin, destination, departure_date, departure_time)`，並更新 `tests/test_thsr_crawler.py`。
- **目前與預期行為**　表單原先固定使用 `00:00`。改用 TASK-005 驗證後的出發時間，以 `HH:MM` 填入 `#outWardTime`。
- **實作**　沿用日期元件與 `WebDriverWait`。日期元件就緒後，將日期與時間當作 Selenium 腳本參數傳入，在同一次 JavaScript 執行中設定日期與時間、觸發時間欄位的 `change`、核對兩個欄位的讀回值，並提交一次查詢。沿用初始去程結果和官網無班次訊息的讀取方式。
- **錯誤處理與驗證**　官網欄位讀回值與輸入不符時停止提交並沿用 `TimetableSearchError`，仍須釋放瀏覽器。驗證非午夜的時間確實傳入表單腳本、日期元件就緒後只提交一次，以及設定失敗時正確回報並關閉瀏覽器。

### TASK-007 使用說明與驗證紀錄

- **檔案與目標**　更新 `README.md` 的命令範例與必填時間規則。原有官網實測紀錄可保留並標示為初版。
- **驗證**　以 Python 3.14.5 執行 `python -m unittest discover -s tests -v`。環境可連線時，以官網開放的未來日期及非午夜半點查詢一次，比對初始去程結果。若無法連線，記錄阻礙及離線測試結果。
- **影響範圍**　命令列與內部查詢函式新增必填參數。沿用現有瀏覽器、Selenium、資料型別及設定，不需新增相依或遷移資料。

## VI. Review Status

初版交付紀錄（TASK-001 至 TASK-004）

- 複審確認 11 項離線測試通過，並以 Selenium 實際提交官網查詢，取得首批 5 筆去程班次。[程式碼審查與驗證紀錄](../Review/01-Search-THSR-tickets.md)
- [x] Development 完成
- [x] Code Review 通過

出發時間變更（TASK-005 至 TASK-007）

- 複審後 13 項離線測試通過。官網查詢嘗試因無法取得 ChromeDriver 而停止。[程式碼審查與驗證紀錄](../Review/01-Search-THSR-tickets.md)
- [x] Development 完成
- [x] Code Review 通過
