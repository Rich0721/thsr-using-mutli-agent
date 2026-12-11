# 01 Search THSR Tickets Implementation Plan

> Status: FINAL (2026-12-11) - Q-001~Q-007 皆已 CLOSED，可開始實作。

## I. Requirement Information

Feature Name: 01-Search-THSR-tickets.md

```text
Requirement Source: Features/Document/01-Search-THSR-tickets.md
Requirement Date: 2026-12-11
Requirement Summary: 以 CLI `python main.py -m search <出發地> <目的地> <出發日期> <出發時間>` 透過 Selenium 查詢高鐵時刻，終端以表格顯示 出發時間/到達時間/車次。
Requirement Type: New Requirement (專案目前無 src/、tests/、main.py)
```

## II. Requirement Summary

```text
1. CLI 參數: -m search + 4 個位置參數。
2. 站點代碼 1~11 轉換為站名 (南港...左營)。
3. 日期格式 YYYY/MM/DD；時間格式 HH:MM 且 MM 僅 00/30。
4. 以 Selenium 操作 https://www.thsrc.com.tw/ArticleContent/a3b630bb-1066-4352-a1ef-58c7b4e8ef7c 選擇站點/日期/時間並取得結果。
5. 僅顯示頁面已呈現資料(不點擊更多)，以表格列出 出發時間、到達時間、車次；無資料時顯示提示訊息。
非功能: Python 3.14.5、selenium 4.15.2、beautifulsoup4 4.12.2；不新增其他依賴。
驗收以 Unit Test 為主 (Selenium 以 mock 隔離)。
```

## III. Requirement List

| Task ID  | Component Name | Plan Type | Plan Date  | Implementation Status | Development Date | Code Review Date |
| -------- | -------------- | --------- | ---------- | --------------------- | ---------------- | ---------------- |
| TASK-001 | StationCatalog | ADD | 2026-12-11 | DONE | 2026-12-11 | 2026-12-11 |
| TASK-002 | SearchInputValidator | ADD | 2026-12-11 | DONE | 2026-12-11 | 2026-12-11 |
| TASK-003 | CLI Entry (main.py) | MODIFY | 2026-12-11 | DONE | 2026-12-11 | 2026-12-11 |
| TASK-004 | ThsrSearchCrawler | MODIFY | 2026-12-11 | DONE | 2026-12-11 | 2026-12-11 |
| TASK-005 | TimetableParser | ADD | 2026-12-11 | DONE | 2026-12-11 | 2026-12-11 |
| TASK-006 | ResultTableRenderer | ADD | 2026-12-11 | DONE | 2026-12-11 | 2026-12-11 |
| TASK-007 | SearchService | MODIFY | 2026-12-11 | DONE | 2026-12-11 | 2026-12-11 |

## IV. Technical Stack

- Python: 3.14.5
- Framework: 無 (argparse 標準函式庫)
- Database: 無
- Other Dependencies: selenium 4.15.2, beautifulsoup4 4.12.2 (requests 本功能不使用)
- Test: unittest (標準函式庫)，Selenium WebDriver 以 unittest.mock 取代

建議結構 (station 與 validator 設計為共用，供 02-Booking 重用):

```text
main.py
src/__init__.py
src/common/stations.py
src/common/validators.py
src/search/crawler.py
src/search/parser.py
src/search/renderer.py
src/search/service.py
tests/common/test_stations.py
tests/common/test_validators.py
tests/search/test_parser.py
tests/search/test_renderer.py
tests/search/test_service.py
tests/test_main.py
```

## V. Implementation Steps

### TASK-001 StationCatalog

```text
File: src/common/stations.py
Target: STATIONS: dict[int, str]; get_station_name(code: str) -> str
Reuse: 無 (新專案)
Impact: 02-Booking 可重用
Current Behavior: 不存在
Expected Behavior: "1"~"11" 轉為 南港/台北/板橋/桃園/新竹/苗栗/台中/彰化/嘉義/台南/左營
Implementation: 常數 dict；get_station_name 接受字串，非整數或不在 1~11 拋 ValueError
Error Handling: ValueError(訊息含無效代碼)
Testing: 11 個代碼皆正確對應；"0"、"12"、"a"、"" 拋 ValueError
```

### TASK-002 SearchInputValidator

```text
File: src/common/validators.py
Target: parse_date(value) -> datetime.date; parse_time(value) -> datetime.time
Reuse: datetime 標準函式庫
Current Behavior: 不存在
Expected Behavior:
- 日期須嚴格符合 YYYY/MM/DD 且為合法日期
- 時間須嚴格符合 HH:MM，MM 僅 00 或 30
- HH 允許 00~23 (Q-004)
- validate_route(origin_code, destination_code): 同站拋 ValueError (Q-003)；日期範圍不本地檢查
Implementation: 正規表示式驗證格式後以 datetime.strptime 轉換
Error Handling: 無效時拋 ValueError
Testing: 同站 1,1 失敗；23:30、00:00 OK；2026/12/31 OK；2026-12-31、2026/2/30、2026/13/01 失敗；08:00、08:30 OK；08:15、8:00、24:00 失敗
```

### TASK-003 CLI Entry

```text
File: main.py
Target: build_parser() -> argparse.ArgumentParser; main(argv: list[str] | None = None) -> int
Reuse: TASK-001, TASK-002, TASK-007
Current Behavior: 不存在
Expected Behavior: `-m search 出發 目的 日期 時間` -> 驗證 -> 呼叫 SearchService -> 輸出表格；回傳 exit code
Implementation: argparse 定義 -m/--mode (choices 目前僅 search，保留擴充 book)，4 個位置參數；驗證在啟動瀏覽器前完成
Error Handling:
- 驗證失敗 (參數數量、站點代碼、同站、日期、時間): 錯誤訊息 (含正確格式提示) 輸出至 stderr，不建立瀏覽器，回傳 2 (Q-002)
- SearchUnavailableError: 輸出「無法取得查詢資料，請稍後再試」，回傳 1 (Q-006)
- 成功: 輸出表格 (或「查無車次資訊」)，回傳 0
- 檔尾 if __name__ == "__main__": sys.exit(main())
Testing: mock SearchService；正常流程回傳 0 且參數正確；各類無效輸入回傳 2 且未呼叫 SearchService；SearchUnavailableError 回傳 1 並輸出指定訊息
ISSUE-002 修改 (PM 決議方案 C):
- build_parser 新增選用旗標 --show-browser (action="store_true", default=False, help: 以非 headless 顯示瀏覽器，便於除錯)
- main 將 args.show_browser 以 keyword 傳給 search_tickets(..., show_browser=args.show_browser)
- 不影響既有 4 個位置參數、驗證流程與 exit code
- 新增測試: 未指定時 search_tickets 收到 show_browser=False；指定 --show-browser 時收到 True；--show-browser 搭配無效輸入仍回傳 2 且未呼叫 search_tickets
```

### TASK-004 ThsrSearchCrawler

```text
File: src/search/crawler.py
Target: class ThsrSearchCrawler; fetch_timetable_html(origin: str, destination: str, date, time) -> str
Reuse: selenium WebDriverWait / expected_conditions
Current Behavior: 不存在
Expected Behavior: 開啟查詢頁，選擇出發站、到達站、日期、時間，送出查詢，等待結果區塊出現後回傳結果 HTML；結束時 quit driver
Implementation: 建構子注入 driver factory (便於 mock)，預設 Chrome headless (ChromeOptions --headless=new)；URL、WAIT_TIMEOUT_SECONDS = 15、元素定位器集中為模組常數 (Q-005)
  ISSUE-002 修改 (PM 決議方案 C):
  - 新增模組常數 WINDOW_SIZE_ARGUMENT = "--window-size=1920,1080"、DESKTOP_USER_AGENT (一般桌面 Chrome UA 字串，不含 "HeadlessChrome")
  - _create_chrome_driver(show_browser: bool = False):
      show_browser=False: 加入 HEADLESS_ARGUMENT、WINDOW_SIZE_ARGUMENT、f"--user-agent={DESKTOP_USER_AGENT}"
      show_browser=True: 不加 HEADLESS_ARGUMENT，加入 WINDOW_SIZE_ARGUMENT (UA 不覆寫)
  - ThsrSearchCrawler.__init__(self, driver_factory=None, show_browser: bool = False)；未注入 driver_factory 時使用
    functools.partial(_create_chrome_driver, show_browser=show_browser)；注入時 show_browser 不影響注入的 factory
  - 1a 之後的查詢流程不變
  依 Features/Document/booking_html/search.html:
  1. driver.get(URL)；WebDriverWait 等待 #start-search 可點擊
  1a. (ISSUE-001, PM 決議) Cookie 同意視窗處理: 以短等待 (COOKIE_DIALOG_WAIT_SECONDS = 5，模組常數) 偵測
      .swal2-container 內的「我同意」按鈕 (.swal2-confirm) 是否可點擊；
      - 出現: 點擊「我同意」，再以 WAIT_TIMEOUT_SECONDS 等待 .swal2-container 消失 (invisibility_of_element_located)
      - 未出現 (短等待 TimeoutException): 視為正常，直接繼續後續步驟，不可拋錯
      - 出現但點擊後逾時未消失: 包裝為 SearchUnavailableError
      「我同意」為 SweetAlert2 標準確認鈕 .swal2-confirm (實機回報僅提供文字，實作時請以實機確認；若 class 不符，改以按鈕文字「我同意」定位並回報 Issue)。
      不可點擊「不同意」(.swal2-cancel)。此為關閉阻擋視窗，不屬於「顯示更多資訊」按鈕
  2. Select(#typesofticket).select_by_value("tot-1") (單程，需求 V)
  3. Select(#select_location01).select_by_visible_text(出發站名)；Select(#select_location02) 同理
  4. #Departdate03、#outWardTime 為 datetimepicker 文字欄 (onkeydown 阻擋輸入)，以
     driver.execute_script("arguments[0].value = arguments[1];", el, value) 設值；日期 "YYYY/MM/DD"、時間 "HH:MM"
  5. 點擊 #start-search (送出查詢；非「顯示更多」按鈕)
  6. 等待 #search-loading 隱藏 (invisibility_of_element_located)，再回傳 driver.page_source
  不點擊任何 .tr-row 或其他按鈕，包含結果區「較早」/「較晚」班次按鈕 (需求 IV: 只顯示瀏覽器已呈現資料)。
Error Handling: TimeoutException / NoSuchElementException / WebDriverException 包裝為自訂 SearchUnavailableError；finally 確保 driver.quit()
Testing: mock driver，驗證定位器操作順序、例外包裝、quit 必被呼叫；另新增 (ISSUE-001):
  - Cookie 視窗出現: 點擊 .swal2-confirm 且在選票種 (#typesofticket) 之前；等待視窗消失被呼叫
  - Cookie 視窗未出現 (短等待逾時): 不拋例外，流程繼續並回傳 page_source
  - 視窗點擊後未消失: 拋 SearchUnavailableError 且 driver.quit() 仍被呼叫
  - 不得點擊 .swal2-cancel
  新增 (ISSUE-002，patch webdriver.Chrome 驗證 options.arguments):
  - _create_chrome_driver() 預設: 含 --headless=new、--window-size=1920,1080、--user-agent=DESKTOP_USER_AGENT
  - _create_chrome_driver(show_browser=True): 不含 --headless=new，含 --window-size
  - ThsrSearchCrawler(show_browser=True) 未注入 factory 時建立 driver 帶 show_browser=True；注入 factory 時使用注入者

實機驗證步驟 (非單元測試，不進正式程式碼):
  1. 診斷: 先以預設 headless 執行 python main.py -m search 2 10 <近期日期> 10:00；若逾時，以暫時性腳本
     (放 scratch，不提交) 在逾時當下保存 driver.save_screenshot、driver.page_source 及
     driver.execute_script("return navigator.userAgent")，記錄判斷結果 (被阻擋頁/版面/其他) 於 Issue。
  2. 驗收: 實作 ISSUE-002 後，預設 headless (不加 --show-browser) 實機須取得至少 1 筆車次並以表格輸出，exit code 0。
  3. 驗收: 加 --show-browser 實機可見瀏覽器且取得車次。
  4. 若步驟 2 仍失敗: 保存步驟 1 診斷資料並建立 Issue 回報，不可自行把預設改為非 headless 或加入其他規避手段。
```

### TASK-005 TimetableParser

```text
File: src/search/parser.py
Target: @dataclass(frozen=True) TrainSchedule(train_no, departure_time, arrival_time); parse_timetable(html: str) -> list[TrainSchedule]
Reuse: beautifulsoup4
Current Behavior: 不存在
Expected Behavior: 只解析頁面已呈現的結果列，取出車次/出發/到達；無結果回傳空 list
Implementation: BeautifulSoup(html, "html.parser")；選取 "#ttab-01 .tr-row"；
  出發時間 = 第 1 個 .tr-td 內 span.font-16r；到達時間 = 第 3 個 .tr-td 內 span.font-16r；車次 = .tr-td.train 文字 strip()
Error Handling: 單列缺欄位時略過該列
Testing: 以 tests/fixtures/search_result.html (依 search.html 模板 tr-row 結構建立) 驗證多筆、零筆 (#ttab-01 為空)、欄位缺失
```

### TASK-006 ResultTableRenderer

```text
File: src/search/renderer.py
Target: render_table(schedules: list[TrainSchedule]) -> str
Reuse: 標準函式庫 (不引入 tabulate)
Expected Behavior: 欄位順序 出發時間 | 到達時間 | 車次 (依需求 IV 範例)；考慮中文全形寬度對齊 (unicodedata.east_asian_width)；空 list 回傳「查無車次資訊」
Error Handling: 無
Testing: 字串比對 多筆、空 list 輸出
```

### TASK-007 SearchService

```text
File: src/search/service.py
Target: search_tickets(origin_code, destination_code, date, time, crawler=None) -> list[TrainSchedule]
Reuse: TASK-001, TASK-004, TASK-005
Expected Behavior: 代碼轉站名 -> crawler 取 HTML -> parser 解析 -> 回傳結果
Error Handling: SearchUnavailableError 往上拋，由 main 輸出「無法取得查詢資料，請稍後再試」並回傳 1
Testing: mock crawler 回傳 fixture HTML，驗證結果；crawler 拋例外時正確傳遞
ISSUE-002 修改:
- search_tickets 新增 keyword 參數 show_browser: bool = False (置於 crawler 之後)，docstring 同步
- crawler 為 None 時建立 ThsrSearchCrawler(show_browser=show_browser)；有注入 crawler 時直接使用、忽略 show_browser
- 新增測試: patch ThsrSearchCrawler，未注入時以 show_browser=True/False 建立；注入 crawler 時不建立新 crawler
```

## VI. Open Questions

無。Features/Issue/01-Search-THSR-tickets.md Q-001~Q-007 皆 CLOSED (2026-12-11)。

## VII. Plan Validation

- [x] Requirement Type: New Requirement
- [x] 不新增套件清單外依賴
- [x] 無 API/Database 變更；Configuration 以模組常數集中
- [x] TASK-004/005 元素定位器已依 search.html 確認
- [x] Error 行為、驗證規則、瀏覽器設定已依 PM 確認定義
- [x] 議題皆已處理

## VIII. Review Status

- [ ] Implementation Plan 已完成人工審核
- [x] Development 完成
- [x] Code Review 通過
