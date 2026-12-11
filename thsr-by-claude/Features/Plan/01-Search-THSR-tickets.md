# 01 Search THSR Tickets Implementation Plan

> Status: DRAFT - 待 PM 確認 Features/Issue/01-Search-THSR-tickets.md (Q-001~Q-007) 後定稿，確認前不得開始實作。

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
| TASK-001 | StationCatalog | ADD | 2026-12-11 | TODO | | |
| TASK-002 | SearchInputValidator | ADD | 2026-12-11 | TODO | | |
| TASK-003 | CLI Entry (main.py) | ADD | 2026-12-11 | TODO | | |
| TASK-004 | ThsrSearchCrawler | ADD | 2026-12-11 | TODO | | |
| TASK-005 | TimetableParser | ADD | 2026-12-11 | TODO | | |
| TASK-006 | ResultTableRenderer | ADD | 2026-12-11 | TODO | | |
| TASK-007 | SearchService | ADD | 2026-12-11 | TODO | | |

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
- (待 Q-003/Q-004) 同站檢查、HH 範圍
Implementation: 正規表示式驗證格式後以 datetime.strptime 轉換
Error Handling: 無效時拋 ValueError
Testing: 2026/12/31 OK；2026-12-31、2026/2/30、2026/13/01 失敗；08:00、08:30 OK；08:15、8:00、24:00 失敗
```

### TASK-003 CLI Entry

```text
File: main.py
Target: build_parser() -> argparse.ArgumentParser; main(argv: list[str] | None = None) -> int
Reuse: TASK-001, TASK-002, TASK-007
Current Behavior: 不存在
Expected Behavior: `-m search 出發 目的 日期 時間` -> 驗證 -> 呼叫 SearchService -> 輸出表格；回傳 exit code
Implementation: argparse 定義 -m/--mode (choices 目前僅 search，保留擴充 book)，4 個位置參數；驗證在啟動瀏覽器前完成
Error Handling: 驗證失敗輸出訊息並回傳非 0 (訊息/exit code 待 Q-002)
Testing: mock SearchService，驗證正常流程呼叫參數正確；無效輸入不呼叫 SearchService 且回傳非 0
```

### TASK-004 ThsrSearchCrawler

```text
File: src/search/crawler.py
Target: class ThsrSearchCrawler; fetch_timetable_html(origin: str, destination: str, date, time) -> str
Reuse: selenium WebDriverWait / expected_conditions
Current Behavior: 不存在
Expected Behavior: 開啟查詢頁，選擇出發站、到達站、日期、時間，送出查詢，等待結果區塊出現後回傳結果 HTML；結束時 quit driver
Implementation: 建構子注入 driver factory (便於 mock)；URL、逾時、元素定位器集中為模組常數
  *** 元素定位器、日期/時間格式轉換、是否點擊查詢按鈕待 Q-001 提供 HTML 後補齊 ***
Error Handling: TimeoutException / NoSuchElementException / WebDriverException 包裝為自訂 SearchUnavailableError；finally 確保 driver.quit()
Testing: mock driver，驗證定位器操作順序、例外包裝、quit 必被呼叫
```

### TASK-005 TimetableParser

```text
File: src/search/parser.py
Target: @dataclass(frozen=True) TrainSchedule(train_no, departure_time, arrival_time); parse_timetable(html: str) -> list[TrainSchedule]
Reuse: beautifulsoup4
Current Behavior: 不存在
Expected Behavior: 只解析頁面已呈現的結果列，取出車次/出發/到達；無結果回傳空 list
Implementation: BeautifulSoup(html, "html.parser")；selector 待 Q-001
Error Handling: 單列缺欄位時略過該列 (待確認是否應整體視為失敗)
Testing: 以 HTML fixture (tests/fixtures/) 驗證多筆、零筆、欄位缺失
```

### TASK-006 ResultTableRenderer

```text
File: src/search/renderer.py
Target: render_table(schedules: list[TrainSchedule]) -> str
Reuse: 標準函式庫 (不引入 tabulate)
Expected Behavior: 欄位 車次/出發時間/到達時間 (順序待 Q-007)；需考慮中文全形寬度對齊 (unicodedata.east_asian_width)；空 list 回傳無資料提示 (文字待 Q-006)
Error Handling: 無
Testing: 字串比對 多筆、空 list 輸出
```

### TASK-007 SearchService

```text
File: src/search/service.py
Target: search_tickets(origin_code, destination_code, date, time, crawler=None) -> list[TrainSchedule]
Reuse: TASK-001, TASK-004, TASK-005
Expected Behavior: 代碼轉站名 -> crawler 取 HTML -> parser 解析 -> 回傳結果
Error Handling: SearchUnavailableError 往上拋，由 main 轉為提示訊息 (Q-006)
Testing: mock crawler 回傳 fixture HTML，驗證結果；crawler 拋例外時正確傳遞
```

## VI. Open Questions

見 Features/Issue/01-Search-THSR-tickets.md Q-001 ~ Q-007。Q-001 (查詢頁 HTML) 為核心阻塞項。

## VII. Plan Validation

- [x] Requirement Type: New Requirement
- [x] 不新增套件清單外依賴
- [x] 無 API/Database 變更；Configuration 以模組常數集中
- [ ] TASK-004/005 元素定位器待 Q-001
- [ ] Error 行為待 Q-002/Q-006

## VIII. Review Status

- [ ] Implementation Plan 已完成人工審核
- [ ] Development 完成
- [ ] Code Review 通過
