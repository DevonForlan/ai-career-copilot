# Embedding models and reranking with Voyage AI in MongoDB Atlas

> 狀態：in_review（**未經人工核准，測試貼文，不會發布**）

Want semantic search and reranking over data that already lives in MongoDB Atlas? Here is how the pieces fit.

Voyage AI's embedding and reranking models can now run on AWS infrastructure, though it is still a public preview [C1]. There are two ways in: call the API with a key limited to AWS, or switch on Automated Embedding in Vector Search and skip managing pipelines, keys and endpoints [C2]. In the automated route, you point to a text field and choose a Voyage model, and MongoDB creates the vectors [C8].

Using a different model family? BYOC accepts embeddings you generate yourself, so non-Voyage models work [C9].

The bigger shift is what goes away. Previously, someone had to keep a separate retrieval copy current [C14]. Mastra v1.28 can now run hybrid search, pre-filtering and native reranking in one query against the collection you already have, with no duplicate or sync job [C7].

Two handy details: fields declared in filterFields narrow the candidates inside $vectorSearch and also constrain keyword matches [C11]. You can also hand over plain search text and let MongoDB embed it for the query [C12].

Trade-off to plan for: native reranking requires an Atlas cluster on version 9.0 with reranking enabled [C13].

References
C1, C2, C7, C8, C9, C11, C12, C13, C14

#VectorSearch #MongoDB #MongoDBAtlas #AWS #Database

---

## 繁中對照（僅供閱讀）

想在已經存放於 MongoDB Atlas 的資料上做語意搜尋與重排序嗎？以下說明各個環節如何搭配。

Voyage AI 的嵌入與重排序模型現在可以在 AWS 基礎架構上執行，不過目前仍處於公開預覽階段 [C1]。有兩種使用方式：使用限定於 AWS 的金鑰呼叫 API，或在 Vector Search 中啟用 Automated Embedding，省去管理管線、金鑰與端點的麻煩 [C2]。在自動化的方式中，你只需指定一個文字欄位並選擇一個 Voyage 模型，MongoDB 就會建立向量 [C8]。

使用其他模型系列？BYOC 接受你自行產生的嵌入，因此非 Voyage 的模型也能使用 [C9]。

更大的轉變在於哪些工作不必再做。過去，必須有人讓另一份獨立的檢索副本保持最新 [C14]。Mastra v1.28 現在能在單一查詢中，針對你既有的集合執行混合搜尋、預先篩選與原生重排序，不需要重複的資料副本或同步作業 [C7]。

兩個實用的細節：在 filterFields 中宣告的欄位，可在 $vectorSearch 內縮小候選範圍，同時也會限制關鍵字比對 [C11]。你也可以直接提供一般的搜尋文字，讓 MongoDB 為查詢產生嵌入 [C12]。

需要事先規劃的取捨：原生重排序需要版本為 9.0 且已啟用重排序的 Atlas 叢集 [C13]。

參考資料
C1, C2, C7, C8, C9, C11, C12, C13, C14
