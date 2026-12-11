# 台灣高鐵時刻表查詢

## 環境與安裝

需要 Python 3.14.5、Google Chrome，以及與 Chrome 版本相容的
ChromeDriver。Selenium Manager 可以自動準備驅動；若自動下載不可用，
請自行安裝相容版本的 ChromeDriver 並加入 PATH。

```powershell
python -m pip install -r requirements.txt
```

## 使用方式

```powershell
python main.py -m search 2 11 <出發日期> 07:30
```

依序指定出發站代碼、到達站代碼、`YYYY/MM/DD` 格式的出發日期，
以及 24 小時制 `HH:MM` 格式的出發時間。分鐘僅接受 `00` 或 `30`，
例如 `07:30`；時間為必填參數。
請將 `<出發日期>` 替換成官網開放範圍內的日期，例如明日日期。
程式查詢官網單程班次，顯示首次結果頁的班次。

| 代碼 | 車站 | 代碼 | 車站 |
| --- | --- | --- | --- |
| 1 | 南港 | 7 | 台中 |
| 2 | 台北 | 8 | 彰化 |
| 3 | 板橋 | 9 | 嘉義 |
| 4 | 桃園 | 10 | 台南 |
| 5 | 新竹 | 11 | 左營 |
| 6 | 苗栗 | | |

輸出示例（僅供格式參考）：

```text
出發時間  到達時間  車次
06:00     07:30     001
```

官網明確回報無班次時顯示「查無符合條件的班次」；
瀏覽器、網路或網站異常時則顯示查詢失敗原因。

## 測試

```powershell
python -m unittest discover -s tests -v
```

初版官網驗證紀錄（2026-12-08，當時無時間參數）：以
`python main.py -m search 2 11 2026/12/09` 查詢台北至左營，
初次結果包含五筆，首筆為 06:26、08:40、0803。此紀錄為當時查詢
結果，實際班次依官網為準。

新增時間參數驗證（2026-12-08）：Python 3.14.5 的 13 項離線測試
通過。執行 `python main.py -m search 2 11 2026/12/09 07:30` 時，
因 ChromeDriver 無法取得（`NoSuchDriverException`），未能完成官網查詢。

