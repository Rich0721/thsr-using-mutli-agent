# 02 Booking THSR Tickets Implementation Plan

## I. Requirement Information

需求來源為 [02 Booking THSR Tickets](../Document/02-Booking-THSR-tickets.md)、Step-02 至 Step-05 HTML 樣本及 PM 補充。類型為 `New Requirement`。PM 已確認本期範圍，計畫可交付實作。

## II. Requirement Summary

在現有 Python CLI 新增 `book` 模式。驗證車站、日期與時間後，以 Selenium 開啟訂票表單，使用單程、標準車廂、全票 1 張。使用者在瀏覽器內親自輸入 CAPTCHA 並送出查詢。程式接續依優惠與出發時間選擇車次，將同一個 ID 填入取票識別碼、TGo 帳號及需要的早鳥記名欄位，完成已授權的勾選及網站確認流程，輸出本次訂位代號。

`search` 目前透過 `main.py` 呼叫獨立的 `src/thsr_crawler.py`，使用時刻表站點及專用表單。訂票使用不同站點、表單與頁面狀態，因此新增訂票模組。共用車站代碼與輸入格式，沿用既有 Selenium 等待、例外轉換與資源清理模式。

## III. Requirement List

| Task ID | Component Name | Plan Type | Plan Date | Implementation Status | Development Date | Code Review Date |
| --- | --- | --- | --- | --- | --- | --- |
| TASK-001 | CLI 參數與輸入驗證 | MODIFY | 2026-12-08 | DONE | 2026-12-08 | 2026-12-08 |
| TASK-002 | 訂票表單與網站驗證 | ADD | 2026-12-08 | DONE | 2026-12-08 | 2026-12-08 |
| TASK-003 | 車次排序與確認 | ADD | 2026-12-08 | DONE | 2026-12-08 | 2026-12-08 |
| TASK-004 | 乘客資料、送出與代號 | ADD | 2026-12-08 | DONE | 2026-12-08 | 2026-12-08 |
| TASK-005 | Chrome 逾時配置與車次頁轉場 | MODIFY | 2026-12-09 | DONE | 2026-12-09 | 2026-12-09 |
| TASK-006 | 出發時間選單重設 | MODIFY | 2026-12-10 | DONE | 2026-12-10 | 2026-12-10 |

## IV. Technical Stack

依專案規範採用 Python 3.14.5、`requirements.txt` 已設定的 Selenium 4.15.2、Chrome 與既有 `unittest`。沿用現有套件即可支援建議的人工作業流程。應用介面變更限於 CLI 與新模組，資料在當次執行記憶體內傳遞。無資料庫、遷移或持久化設定需求。唯一外部整合為高鐵訂票站。

## V. Implementation Steps

### TASK-001 CLI 參數與輸入驗證

- **File / Target** `main.py` 的 `main`、`_parse_date`、`_parse_time`，以及 `tests/test_main.py`。
- **Current / Expected Behavior** 目前只接受 `-m search`。新增 `python main.py -m book <出發地> <目的地> <出發日期> <出發時間> <ID>` 與模式專屬參數檢查，保留 `search` 原有語法、輸出及回傳碼。本期 `book` 不接受 `<token>`。
- **Implementation / Reuse** 共用 `STATIONS`、原有日期與時段驗證、不同站檢查。將日期與時段合併後，以台灣目前時間判斷是否已過，並在任何 WebDriver 操作前完成驗證。成功將訂位代號輸出至 stdout。錯誤以 stderr 與非零回傳碼處理。
- **Error Handling** 不符格式或不在整點或半點的時間輸出 `無效的出發時間`。無效日期或已過的出發時間輸出 `無效的出發日期或時間`。訂票模組的已分類錯誤一律轉成需求指定訊息。避免將識別碼寫入例外、日誌與測試輸出。
- **Testing** Mock 訂票模組並固定時鐘，驗證合法閏日、已過時刻、格式錯誤、無效車站、模式參數、成功輸出及驗證失敗時未啟動瀏覽器。執行既有搜尋測試。

### TASK-002 訂票表單與網站驗證

#### Chrome 啟動修正

- **現象與範圍** PM 回報 `webdriver.Chrome()` 啟動時拋出 `SessionNotCreatedException`。目前觀察到 Chrome `158.0.8127.108`，另在快取看到 ChromeDriver `149.0.7827.155`。快取檔不等同於本次採用的執行檔，需先取得失敗環境的實際解析結果。修正位於 `src/thsr_booking.py` 的 Chrome 啟動與錯誤處理，以及對應的 `tests/test_thsr_booking.py`。
- **診斷** 以同一 Python 環境、同一 Selenium 版本和可見模式執行獨立 WebDriver 啟動，只載入 `about:blank`。核對 Selenium Manager 解析的 Chrome 與 ChromeDriver，以及 PATH 的候選執行檔與版本。若成功建立 session，可由 capabilities 交叉核對已載入版本。保留版本、來源類別、錯誤類型與已辨識原因即可；診斷不得輸出 CLI 原始輸入、ID、憑證、完整個人路徑、原始例外訊息、頁面內容或瀏覽器設定資料。
- **相容性** 只有實際證據顯示版本不符才回報版本問題。依 [ChromeDriver 版本選擇](https://developer.chrome.com/docs/chromedriver/downloads/version-selection) 核對 Chrome 的 `MAJOR.MINOR.BUILD`，以 Chrome for Testing 的官方資料解析相容驅動程式。保留 [Selenium Manager](https://www.selenium.dev/documentation/selenium_manager/) 的預設解析；如果解析被錯版 PATH 或快取阻礙，優先提供專案內可選的本機相容 ChromeDriver 路徑，透過 Selenium `Service` 指定。避免硬編版本、全域清除 PATH 或快取；保留 Chrome 可見模式及既有 Python／Selenium 套件版本。
- **錯誤處理與驗收** 明確辨識到 session 無法建立時，保留 `訂票失敗` 與非零回傳碼，另附取自固定文字的啟動提示；只有已驗證的版本不符才提示核對驅動程式版本。單元測試以 mock 驗證預設與必要的可選設定、啟動例外不洩漏敏感字串、未建立 session 時不導向官網或進入後續流程。用實際相容的 Chrome 與 driver 執行一次 `about:blank` 啟動並關閉；若環境未取得相容配對，記錄限制並保留實機驗收待完成。

- **File / Target** 新增 `src/thsr_booking.py` 的 `book_ticket` 與表單階段，新增 `tests/test_thsr_booking.py`。
- **Current / Expected Behavior** 現有爬蟲只查時刻表。訂票流程在可見 Chrome 使用官網提供的表單及驗證介面。使用者在同一視窗輸入網站驗證碼並送出查詢，程式等待車次頁或明確錯誤結果。
- **Implementation / Reuse** 參考 Step-02 的起訖站、日期控制項及時間選單，選取並核對單程、標準車廂、全票 1 張。若無 Cookie 對話框即繼續。等 UI 初始化後選值並核對表單值，透過可選狀態判定日期是否開放，沿用顯式等待及 `finally` 關閉瀏覽器模式。站名比對原則沿用 `_normalize_station`，訂票的錯誤轉換留在新模組。
- **Error Handling** 網站明確顯示日期不可選時輸出 `尚未開放訂票`。官網明確回報驗證碼錯誤才計入次數，第三次失敗（含首次）輸出 `驗證碼錯誤`。載入錯誤、未辨識頁面或終止流程輸出 `訂票失敗`。日誌只記階段與例外類型。
- **Testing** 用假 WebDriver 驗證 Cookie 有無、日期可選與不可選、轉頁、兩次驗證失敗後仍可續辦、第三次失敗立即輸出指定訊息，以及成功和例外路徑都釋放瀏覽器。

### TASK-003 車次排序與確認

- **File / Target** `src/thsr_booking.py` 的車次解析與選擇，`tests/test_thsr_booking.py`。
- **Current / Expected Behavior** 搜尋車次模型只有車號和時刻。訂票需讀取每筆可見、可選結果的出發時間及優惠標示，並保留對應選擇控制項。
- **Implementation / Reuse** 依 Step-03 結果區與 radio 群組解析目前頁面，將列資料傳給可單獨測試的排序函式。固定順位為早鳥 65 折、85 折、9 折、95 折、一般票。同一順位以列表車次與指定時間的絕對差距排序，等距時保留網站列序。確認同一列的 radio 已選取後送出一次，等待乘客資訊頁。
- **Error Handling** 無可選列、欄位解析失敗或無法確認選取時輸出 `訂票失敗`。依固定順位只比較已定義的票種；未定義標籤不視為一般票。若網站僅回傳未定義的優惠，回報 `訂票失敗`。
- **Testing** 使用去識別樣本驗證折扣優先於時間、同折扣比較時間、原價候補、平手、較早車次、未知優惠及無可選結果。

### TASK-004 乘客資料、送出與代號

- **File / Target** `src/thsr_booking.py` 的乘客資訊、確認送出及結果讀取，`tests/test_thsr_booking.py`。
- **Current / Expected Behavior** Step-04 有取票識別碼、預設未選的 TGo 欄位、早鳥記名項目及條款勾選。依 PM 補充，由程式填寫同一 ID 並執行訂票流程相關勾選與二次確認。成功須能讀到本次交易的新訂位代號。
- **Implementation / Reuse** Step-04 的 `idNumber` 用於取票識別碼。選取 TGo 後，待 `msNumber` 啟用再填同一 ID。有早鳥記名欄位時填同一 ID，核對必要勾選後點選完成訂票。依 Step-04 可見對話框及流程狀態辨識真正的確認送出按鈕，僅送出一次。以 Step-05 訂單確認提示的關閉動作及 `.booking-status` 訂位區內的 `.pnr-code` 為依據，等待本次訂位代號出現，輸出時保留前導零。樣本中可能含個資，測試改用合成資料。
- **Error Handling** 送出後若結果超時或網路中斷，輸出 `訂票失敗` 並提示使用者先核對官方訂位紀錄。結果未知時禁止重送，以免重複訂位。識別碼、頁面原始碼及截圖不寫入診斷日誌。
- **Testing** 以合成乘客資料與模擬頁面覆蓋 TGo 欄位啟用、記名同 ID、條款勾選、二次確認、關閉提示、成功讀取代號、送出後超時不重送及日誌不含 ID。執行 `python -m unittest discover -s tests`，單元測試使用本機資料，不建立真實訂位。

### TASK-005 Chrome 逾時配置與車次頁轉場

- **需求類型與現象** Bug / Behavior Correction。PM 回報可見 Chrome 在完成手動查詢後可能未能銜接車次選擇頁面。現有樣本可確認成功頁面標記為 `BookingS2Form`，現場根因尚無可重現的紀錄。
- **Chrome 配置** 修改 `src/thsr_booking.py` 的 `_start_browser`。參考 `CWebDriver.py` 集中 WebDriver 啟動配置，使用可見 Chrome 與標準 Selenium 設定，將頁面載入逾時設為獨立的 30 秒上限，在兩條 ChromeDriver 解析路徑使用同一套配置。保留 `THSR_CHROMEDRIVER`、Selenium 預設解析、相容性診斷與資源清理。維持正常載入策略，因為 Step-02 樣本在 `window.load` 時才移除遮罩。
- **車次頁等待** 修改 `_wait_for_trains`。使用者手動驗證並送出後，等待 `BookingS2Form`。若當下讀取的元素因頁面更新失效，當次輪詢重新查找元素。已完成讀取的明確驗證錯誤仍依現有計次與處理，避免因同一通知重複計次。
- **逾時與診斷** `DriverTimeoutManager.py` 的 30 秒是閒置計時，與瀏覽器頁面載入逾時不同。人工驗證沿用 600 秒等待，不啟用背景 watchdog。附件內隱藏自動化識別的設定不納入。逾時可提示發生階段，既有日誌只記階段與例外類型。
- **驗收** 更新 `tests/test_thsr_booking.py` 測試兩條 Chrome 啟動路徑、轉頁期間元素失效後辨識車次頁面，以及人工驗證等待與計次行為。執行 `python -m unittest discover -s tests`。若本機有可用的 Chrome 與驅動，可用合成頁面驗證轉場；測試不送出官網訂位。

### TASK-006 出發時間選單重設

- **需求類型與目標** Bug / Behavior Correction。修改 `src/thsr_booking.py` 的 `_prepare_form` 與 `tests/test_thsr_booking.py`。PM 觀察到 Selenium 選到指定時間後，選單隨即回到初始值。程式應在確認指定日期及時間保留後，再進入人工驗證階段。
- **現有證據** Step-02 的日期 `change` 事件與頁面初始化都會呼叫 `Calendar.load()`，車廂變更也可能送出 Wicket AJAX。保存的 HTML 不足以確認哪個流程重設時間，亦未確認 Chrome 參數與重設有直接關係。
- **實作與重用** 日期設定後沿用既有 `WebDriverWait` 和 Selenium `Select`。每次檢查都重新定位目前的 `toTimeTable`，等選單及指定時間可選再選取。跨輪詢核對目前日期、選單節點及已選時間。若選單暫時缺失、元素失效或回到初始值，在同一等待上限內重新定位並視需要再選一次。若尚未取得可辨識的頁面更新完成訊號，應以相隔的輪詢確認值穩定。使用既有人工驗證流程及瀏覽器配置。
- **錯誤處理** 日期不在開放範圍，沿用 `尚未開放訂票`。等待逾時由既有表單階段錯誤處理回報 `訂票失敗`，不進入人工驗證階段。
- **驗收** 使用本機合成頁面或模擬 WebDriver 驗證正常選取、選單原地重設後恢復、選單節點替換後恢復，以及欄位持續無法保留而逾時。確認成功才進入人工驗證，並執行 `python -m unittest discover -s tests`。實機驗收僅核對表單值，不送出查詢或訂位。

## VI. PM 已確認的交付範圍

- 本期使用可見瀏覽器，使用者在官網親自完成 CAPTCHA 並送出查詢，程式從車次選擇接續。CLI 移除 `<token>`。需求文件中的第三方驗證服務說明保留供日後參考，本期不導入服務、套件或金鑰。
- 網站驗證失敗共允許三次，包含第一次。單程、標準車廂、全票 1 張。取票識別碼、TGo 與早鳥記名使用同一 ID，相關勾選與二次確認由程式處理。
- 車次順位為早鳥 65 折、85 折、9 折、95 折、一般票。同順位選網站列表中最接近指定時間的車次。等距時保留列表順序。

## VII. Review Status

- [x] 檢查需求、現有架構、測試和本機 HTML 樣本，已記錄待確認項目。
- [x] PM 確認本期範圍並更新計畫。
- [x] Development 完成。
- [x] Code Review 通過。
