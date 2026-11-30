# 簡報生成流程（loop / graph）

節點：收集原始資料 → 討論 → 生成 Wiki 頁 → lint（不過就回上一步）→ 擬簡報大綱 → 查詢 Wiki → 草稿 JSON → check_slides（逐張）→ 只重寫失敗的張數（最多 3 輪）→ 新手通讀 → build HTML → 截圖檢查 → 發布

迴圈：
1. 每次 ingest 後跑 lint，不過就修，直到通過。
2. 草稿 → check_slides → 重寫失敗張，最多 3 輪；超過就停下來由人決定。

規則：每個論點必須有 refs 指向 Wiki 頁；數字須出現在被引用頁；名詞須先定義再使用。
