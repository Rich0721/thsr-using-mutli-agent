# THSR-USING-MULTIPLE-AGENTS

這是一個練習使用不同的AI供應商(如 Codex、Claude) 進行台灣高鐵時刻表查詢與訂票的專案。
主要是為了練習自己設計使用的多代理架構，Sub Agents間可以互相協作完成需求，確認不同的供應商在專案同一個情境下的表現。

| 資料夾 | AI供應商 | 說明 |
| thsr-by-codex | Codex | 使用 Codex 實作的高鐵時刻表查詢與訂票工具 |
| thsr-by-claude | Claude | 使用 Claude 實作的高鐵時刻表查詢與訂票工具 |

## 使用方法

### 環境安裝
```bash
python -m venv venv
```
### 啟用虛擬環境
```bash
source venv/bin/activate  # Linux 或 macOS
venv\Scripts\activate     # Windows
```
### 安裝依賴
```bash
pip install -r requirements.txt
```

### 執行查詢功能
```bash
python main.py -m search <start_station> <end_station> <yyyy/mm/dd> <hh:mm>
```

### 執行訂票功能
```bash
python main.py -m book <start_station> <end_station> <yyyy/mm/dd> <hh:mm> <id> <2captcha-token>
```

## 額外說明

### 車站代碼
| 代碼 | 車站名稱 |
| --- | --- |
| 1   | 南港 |
| 2   | 台北 |
| 3   | 板橋 |
| 4   | 桃園 |
| 5   | 新竹 |
| 6   | 苗栗 |
| 7   | 台中 |
| 8   | 彰化 |
| 9   | 嘉義 |
| 10  | 台南 |
| 11  | 左營 |

### 訂票說明
訂票會使用2captcha 進行驗證，因此需要提供有效的2captcha-token，是屬於付費服務，所以請確保您已經擁有可用的2captcha帳號與餘額。