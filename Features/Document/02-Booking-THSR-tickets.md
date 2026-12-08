# 02 Booking THSR Tickets

## I. 需求簡介

查詢資料表[TB_BOOKING_TICKET](../../../../database/tables/TB_BOOKING_TICKET.sql)進行爬蟲預約訂票，並且將訂票結果存回資料表**TB_BOOKING_TICKET**

## II. 流程圖

## III. 需求說明

1. 查詢資料表[TB_BOOKING_TICKET](../../../../database/tables/TB_BOOKING_TICKET.sql)中**CAN_BOOKING_DATE**為當天的資料，並且根據**BOOKING_ID**排序
2. 計算當天需要訂票的資料數量，並以3的倍數進行分組，透過ThreadPoolExecutor進行多線程訂票，若當天不足3筆則以實際資料數量的線程數進行訂票
3. 啟動Driver進行模擬人為手動訂票的爬蟲功能，讀取
   1. 啟動Driver，並且連線至[高鐵訂票網站](https://irs.thsrc.com.tw)
   2. 如果遇到Cookie確認，需先點選**我同意**
   3. 根據訂票網頁填入對應的訂票資訊，請參考[Step-02](../html/thsr/Step-02.html)
      - 出發站: **START_STATION**
      - 到達站: **END_STATION**
      - 出發日期: **BOOKING_DATE**
      - 出發時間: **BOOKING_TIME**
      - 全票: **ADULT_COUNT**
      - 孩童票: **CHILD_COUNT**
      - 愛心票: **DISABLED_COUNT**
      - 敬老票: **ELDER_COUNT**
      - 大學生票: **STUDENT_COUNT**
   4. 驗證碼辨識透過**2Captcha**的normal進行辨識，將辨識結果回填至輸入框
      - API_KEY:使用os.getenv("CAPTCHA_API_KEY")取得
   5. 點選**開始查詢**
   6. 選擇對應的車次，並且點選**確認車次**，請參考[Step-03](../html/thsr/Step-03.html)
      - 如果IS_EARLY_BIRD為True，則需要確認**Search List**有沒有顯示**早鳥65折**、**早鳥85折**與**早鳥95折**，若有則點選對應的車次，若沒有則選擇與**BOOKING_TIME**最接近的車次為主
      - 如果IS_EARLY_BIRD為False，則選擇沒有顯示**早鳥65折**、**早鳥85折**與**早鳥95折**的車次，若都沒有則選擇與**BOOKING_TIME**最接近的車次為主
   7. 填入訂票人資訊，請參考[Step-04](../html/thsr/Step-04.html)
      - 取票識別碼: **USER_ID**
   8. 填入乘客資訊，請參考[Step-04](../html/thsr/Step-04.html)
      - 如果有IS_EARLY_BIRD為True，則需要填入早鳥票乘客資訊，相關資訊需要透過BOOKING_ID查詢[TB_EARLY_BIRD](../../../../database/tables/TB_EARLY_BIRD.sql)資料表，並且依照**EARLY_BIRD_ID**排序，將乘客資訊依序填入
   9. 填入高鐵會員資訊，請參考[Step-04](../html/thsr/Step-04.html)
      - 如果**IS_MEMBER**為True，則需選擇**高鐵會員 TGo 帳號**，並且輸入**USER_ID**
      - 如果**IS_MEMBER**為False，則不需要進行填寫
   10. 點選**完成訂票**，當訂票送出前會跳出**二次確認視窗**，需要點選送出
   11. 切換畫面前會跳出訂單確認訊息，請點選**關閉**
   12. 抓取**訂票代號**資訊，並且更新回資料表[TB_BOOKING_TICKET](../../../../database/tables/TB_BOOKING_TICKET.sql)的**TICKET_NUMBER**欄位。
4. 應適時使用Sleep()，避免被高鐵網站判定為機器人，導致訂票失敗
5. 如果訂票失敗則需要紀錄至訂票失敗的List，當所有訂票完成後，重新執行訂票流程，若還是失敗，則回填**TICKET_NUMBER**為**Booking Error**.
