# 01 Search THSR Tickets Implementation Issue

## Summary

| Task ID | Issue Date | Status | Description |
| --- | --- | --- | --- |
| TASK-002 | 2026-12-08 | RESOLVED | 已取得官網原始碼及結果模板，可在核准連線下執行 Selenium 驗證 |

## Details

### TASK-002

#### Existing Behavior

本機 PowerShell 直連官網失敗，瀏覽器控制服務回報 unavailable。
公開網頁文字可見表單標籤，但不包含元素定位資訊或查詢結果結構。

#### Plan Definition

計畫要求檢查實際欄位與結果 DOM、設定並確認日期生效，讀取初始可見結果。

#### Why Implementation Cannot Continue

無法確認網站控制項、結果欄位與空結果訊息，依猜測撰寫定位器不能證明功能可用。

#### Suggested Area To Review

請確認可存取的官網 DOM 與結果樣本或可行的整合驗證途徑。

#### Resolution

核准連線後，以 `Invoke-WebRequest` 讀取需求指定的官網獲 HTTP 200，原始碼包含表單、日期格式、去程結果模板及無班次提示。實作代理人亦確認 Selenium Chrome 158 可啟動並載入官網。已在[實作計畫](../Plan/01-Search-THSR-tickets.md)補上定位依據，TASK-002 可繼續。

官網原始碼與已驗證的瀏覽器載入可作為實作依據。以開放日期提交實際查詢並核對初始可見資料仍是實作驗收項目。
