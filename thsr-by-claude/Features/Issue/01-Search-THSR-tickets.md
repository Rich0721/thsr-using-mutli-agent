# 01 Search THSR Tickets Requirement Issue (PM Confirmation)

## Summary

| Task ID | Issue Date | Status | Description |
|---------|------------|--------|-------------|
| Q-001 | 2026-12-11 | CLOSED | 缺少查詢頁面 HTML 參考，無法確認元素定位 |
| Q-002 | 2026-12-11 | CLOSED | 輸入驗證失敗時的錯誤行為未定義 |
| Q-003 | 2026-12-11 | CLOSED | 出發地與目的地相同、日期為過去或超出可查詢範圍的處理 |
| Q-004 | 2026-12-11 | CLOSED | 時間 HH 範圍及網站可選時段限制 |
| Q-005 | 2026-12-11 | CLOSED | 瀏覽器種類/Headless/等待逾時設定 |
| Q-006 | 2026-12-11 | CLOSED | 「無法取得資料」的提示訊息內容與情境 |
| Q-007 | 2026-12-11 | CLOSED | 表格輸出格式 |
| ISSUE-001 (TASK-004) | 2026-12-11 | RESOLVED | Cookie 同意視窗 (SweetAlert2) 擋住查詢按鈕；另評估結果僅 5 筆 |
| ISSUE-002 (TASK-004) | 2026-12-11 | RESOLVED | headless Chrome 實機等待 #start-search 逾時，疑似網站阻擋 headless；待 PM 確認是否調整 Q-005 |

## Details

### Q-001
需求文件 02 提供 booking_html，但 01 的查詢頁面(thsrc.com.tw/ArticleContent/...)未提供 HTML 參考。站點選擇、日期、時間欄位與結果列表的元素定位方式(下拉選單/日期元件、是否需按「查詢」按鈕)影響核心設計。
- 建議: 提供查詢頁 HTML 快照(查詢前與查詢結果)放於 Features/Document/search_html/。
- 另需確認: 需求寫「不需要點擊網站上的任何按鈕來顯示更多資訊」，是否允許點擊「查詢」送出按鈕？(推測允許，但需確認)

### Q-002
日期非 YYYY/MM/DD、時間非 HH:MM 或分鐘非 00/30、站點代碼非 1~11、參數數量錯誤時：顯示何種訊息？是否不啟動瀏覽器直接結束？Exit code 為何？
- 建議: 啟動瀏覽器前完成驗證，輸出錯誤訊息至 stderr，exit code 非 0。

### Q-003
出發地 = 目的地是否視為無效？過去日期或超出高鐵開放查詢範圍的日期是否在本地驗證，或交給網站並顯示「無法取得資料」？
- 建議: 同站為無效輸入；日期範圍交由網站結果判斷。

### Q-004
HH 允許 00~23 全部，或依網站下拉選單可選時段(例如 05:30~23:30)限制？不在選單中的時間如何處理？

### Q-005
使用 Chrome 或其他瀏覽器？是否 headless？元素等待逾時秒數？是否需可透過參數/設定調整？
- 建議: Chrome headless，逾時 15 秒，以常數集中定義。

### Q-006
「無法取得資料」包含: 查無車次、網路/頁面逾時、元素找不到。各情境是否使用同一提示訊息？訊息文字為何？

### Q-007
表格欄位順序(建議: 車次 / 出發時間 / 到達時間)、標題語言(中文)、是否允許使用 tabulate 等第三方套件(目前套件清單未列，建議使用純標準函式庫格式化)。


## Resolution (2026-12-11, 需求文件更新後複查)

### Q-001 - CLOSED
已提供 Features/Document/booking_html/search.html。定位器: #select_location01/#select_location02 (依顯示文字選站)、#typesofticket (選「單程」tot-1)、#Departdate03 (YYYY/MM/DD)、#outWardTime、#start-search、結果 #ttab-01 .tr-row。
「查詢」按鈕為送出查詢的必要操作，不屬於「顯示更多資訊」按鈕，計畫中允許點擊；結果列 (.tr-row) 不點擊。
備註: 網站有「雲林」站，需求代碼表未列，依需求僅支援 1~11，不影響設計。

### Q-002 - CLOSED
已確認: 格式錯誤時不開啟瀏覽器並提示使用者。
仍待確認: 「提示使用者重新輸入」是指 (A) 顯示錯誤訊息後結束程式，由使用者重新執行指令；或 (B) 程式在終端互動式要求重新輸入該欄位？建議 A (CLI 參數模式)，exit code 2。

### Q-003 - CLOSED
更新後文件未提及: 出發地 = 目的地是否為無效輸入？過去日期是否本地檢查？建議: 同站視為格式錯誤 (比照 Q-002)；日期範圍交由網站 (網站日期元件有 minDate/maxDate)，取不到結果則依 Q-006 處理。

### Q-004 - CLOSED
更新後文件未提及 HH 範圍。建議: HH 允許 00~23，不另做網站時段限制。

### Q-005 - CLOSED
已確認: 需加入必要等待點。仍待確認瀏覽器與 headless。建議: Chrome、headless、單一等待逾時 15 秒以常數定義。

### Q-006 - CLOSED
已確認: 查詢成功但無列表 -> 顯示「查無車次資訊」。
仍待確認: 網路錯誤/逾時/頁面元素找不到時的訊息。建議: 顯示「無法取得查詢資料，請稍後再試」，exit code 1。

### Q-007 - CLOSED
需求已提供輸出範例，欄位順序: 出發時間 | 到達時間 | 車次。套件清單未含 tabulate，使用標準函式庫輸出。

### PM 確認 (2026-12-11)
Q-002~Q-006 PM 採用建議: Q-002 顯示錯誤後結束 exit code 2；Q-003 同站為錯誤、日期範圍交網站；Q-004 HH 00~23；Q-005 Chrome headless、逾時 15 秒；Q-006 「無法取得查詢資料，請稍後再試」exit code 1。全部 CLOSED。


### ISSUE-001 (TASK-004)

實機 (非 headless Chrome) 驗證時，頁面載入後跳出 SweetAlert2 視窗「台灣高鐵企業網站 個人資料使用說明」(.swal2-container，按鈕「不同意」.swal2-cancel /「我同意」)，遮住 #start-search，click 拋 ElementClickInterceptedException，被包成 SearchUnavailableError，使用者只看到「無法取得查詢資料，請稍後再試」。手動關閉視窗後流程成功，解析出 5 筆 (台北->台南 2026/12/14 10:00)。

#### Existing Behavior
TASK-004 流程未處理 Cookie 同意視窗 (search.html 快照中不含此視窗)。

#### Resolution
- PM 決議 (2026-12-11): 點選「我同意」關閉視窗。
- Plan 已更新 TASK-004 步驟 1a: 開頁後、選票種前，以 5 秒短等待偵測「我同意」(.swal2-confirm)；出現則點擊並等待 .swal2-container 消失；未出現則直接繼續、不可失敗；點擊後仍未消失才視為 SearchUnavailableError。TASK-004 狀態改為 PLAN UPDATED。
- 結果僅 5 筆的評估: search.html 結果區有「較早」/「較晚」換頁按鈕，網站預設只呈現查詢時間附近的部分班次。需求 IV 明定「只需顯示瀏覽器資料……不需要點擊網站上的任何按鈕來顯示更多的資訊」，因此只顯示 5 筆符合需求，不是缺陷，不需 PM 再確認；Plan 已註明不可點擊較早/較晚。

### ISSUE-002 (TASK-004) - RESOLVED

實機驗證 ISSUE-001 修改時發現: 預設 headless (`--headless=new`) 下，`driver.get(URL)` 後 15 秒內 `#start-search` 一直不可點擊 (TimeoutException，卡在步驟 1，尚未到 Cookie 視窗處理)，CLI 回傳「無法取得查詢資料，請稍後再試」。相同流程改用非 headless Chrome 則成功取得車次 (台北->台南 +3 天 10:00，0817/0625/0627...)，且 `.swal2-confirm`「我同意」選擇器有效。

推測原因: 網站對 headless 瀏覽器有阻擋 (或 headless 預設視窗過小/UA 含 HeadlessChrome)，尚未確認。

需 System Design Agent / PM 決議: 是否改為預設非 headless、或 headless 加入 window-size / user-agent 等參數、或提供 CLI/環境變數切換。Programmer 未自行調整 (Q-005 已決議 headless)。


#### SD Analysis (ISSUE-002, 2026-12-11)
- 根因尚未證實: 可能為 (a) 網站偵測 headless (UA 含 "HeadlessChrome"、navigator.webdriver)；(b) headless 預設視窗 800x600 造成響應式版面使 #start-search 不可見/不可點。Cookie 視窗可能性低: 計畫步驟 1 element_to_be_clickable 只檢查可見/啟用、不檢查遮擋，且非 headless 下同順序可成功。
- 建議 programmer-agent 先做低成本診斷 (不改正式程式碼): headless 下逾時時存 driver.save_screenshot 與 page_source 及 driver.execute_script("return navigator.userAgent")，以區分被阻擋頁、版面或視窗遮擋。

#### 候選方案與取捨
| 方案 | 內容 | 優點 | 缺點 |
|---|---|---|---|
| A | headless 加 --window-size=1920,1080 + 一般桌面 user-agent (移除 HeadlessChrome) | 維持 PM Q-005 決議 (headless)；變動小，僅 ChromeOptions 常數 | 若網站以其他特徵偵測仍無效；user-agent 字串需維護 |
| B | 改為非 headless | 已實機驗證可用 | 推翻 Q-005；執行時會彈出瀏覽器視窗，無法在無桌面環境執行 |
| C | 預設 headless (方案 A 設定)，新增 CLI 選項 (例如 --show-browser) 切換非 headless | 兼顧兩者，A 失效時使用者仍有退路 | 新增需求外的 CLI 參數，需 PM 同意；測試增加 |

建議: 先依診斷確認根因；若為版面/偵測問題，採方案 A，並以實機驗證；A 無效時再由 PM 在 B 與 C 間決定。

#### 需 PM 確認
1. 是否同意 headless 時加入視窗大小與一般桌面 user-agent 設定 (方案 A，不違反 Q-005)？
2. 若方案 A 實機仍失敗，採 B (改非 headless，推翻 Q-005) 或 C (新增切換參數，擴充 CLI 需求)？若選 C，參數名稱與預設值為何 (建議 --show-browser，預設 headless)？

#### Resolution (2026-12-11)
- PM 決議: 方案 C。預設 headless + --window-size=1920,1080 + 一般桌面 user-agent；新增 CLI 旗標 --show-browser，指定時以非 headless 顯示瀏覽器，預設仍 headless。理由: 測試時可看到哪一步出錯。
- Plan 更新: TASK-003 (--show-browser)、TASK-004 (driver 設定依 show_browser 切換、實機診斷與驗收步驟)、TASK-007 (傳遞 show_browser) 標記 PLAN UPDATED。
- 實機驗收: 預設 headless 必須取得車次；若仍失敗，回報新 Issue，不可自行改預設為非 headless。
Status: RESOLVED
