# Agent memory with MongoDB for LLM agents

> 狀態：in_review（**未經人工核准，測試貼文，不會發布**）

Agent memory with MongoDB: an explainer

Start by separating state from memory. State is run-bound working data; memory outlives the run. Checkpointing persists state but does not create memory [C17], and conflating them is called the most common architectural mistake in this layer [C18].

Why not just use a bigger context window? Windows reset every session, degrade as they fill, slow as they grow, and bill linearly per token [C21].

MongoDB's Google ADK integration gives you MongoDbSessionService for sessions, events, and scoped state, with optimistic concurrency control [C10][C11]. MongoDBMemoryService ingests session events idempotently and recalls via keyword matching [C12]. Hybrid search merges vector and full-text search with $rankFusion [C13] on Atlas or self-managed MongoDB 8.0+ [C14]. The pitch is no separate vector database and no sync pipeline [C16].

The trade-off: deletion. A request must reach the source row, the vector index, and backup snapshots [C26]. With eventual consistency, a deleted memory can still be returned until the index catches up, a compliance problem if an agent acts on it [C25].

Also, the source calls recall keyword-based yet mentions semantic retrieval, so verify what your setup does [C15].

References: C10, C11, C12, C13, C14, C15, C16, C17, C18, C21, C25, C26

#MongoDB #MongoDBAtlas #LLM #VectorSearch #Database

---

## 繁中對照（僅供閱讀）

# 以 MongoDB 實現代理程式記憶:概念解析

首先要區分狀態與記憶。狀態是綁定於單次執行的工作資料;記憶則在執行結束後仍會留存。檢查點機制(checkpointing)會保存狀態,但並不會產生記憶 [C17],而將兩者混為一談,被認為是這一層最常見的架構錯誤 [C18]。

為什麼不乾脆用更大的上下文視窗?因為視窗每次工作階段都會重置、填得越滿效能越差、越大速度越慢,而且依 token 數線性計費 [C21]。

MongoDB 的 Google ADK 整合提供 MongoDbSessionService,用於管理工作階段、事件與限定範圍的狀態,並具備樂觀並行控制 [C10][C11]。MongoDBMemoryService 會以冪等方式匯入工作階段事件,並透過關鍵字比對來回想記憶 [C12]。混合搜尋以 $rankFusion 合併向量搜尋與全文搜尋 [C13],可用於 Atlas 或自行管理的 MongoDB 8.0+ [C14]。其訴求是不需要另外的向量資料庫,也不需要同步管線 [C16]。

代價在於刪除。刪除請求必須同時觸及來源資料列、向量索引與備份快照 [C26]。在最終一致性下,已刪除的記憶在索引追上之前仍可能被回傳,若代理程式據此採取行動,就會形成合規問題 [C25]。

另外,來源文件將回想機制描述為以關鍵字為基礎,卻又提到語意檢索,因此請自行驗證你的環境實際的運作方式 [C15]。

參考資料:C10、C11、C12、C13、C14、C15、C16、C17、C18、C21、C25、C26
