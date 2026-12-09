# LangChain MongoDB Atlas vector store retriever

> 狀態：in_review（**未經人工核准，測試貼文，不會發布**）

Small chunks embed well, but each one gives an LLM little surrounding context. [C3] A parent child retriever is one way around that, because it improves RAG retrieval by giving the LLM broader context. [C2] MongoDB implemented a native version in LangChain, called MongoDBAtlasParentDocumentRetriever. [C1]

How it works:

1. Documents are split into small chunks, and each chunk is embedded and stored in MongoDB. Small chunks help embedding models better reflect meaning. [C3]
2. Parent and child documents are stored in a single collection. Embeddings are computed and indexed only for the chunks. [C4]
3. That one collection serves as both the vector store and the document store. [C1]

A supporting piece is MongoDBDocStore, which lets documents be used as a key-value store with insert, update, and delete operations. [C6]

Trade-off to keep in mind: the design relies on small chunks for matching, so the parent step is what restores the broader context. [C2][C3] Also, the benefit of avoiding table joins and schema migrations by keeping vectors next to documents is a claim from the source, so test it against your own workload. [C5]

References: C1, C2, C3, C4, C5, C6

#VectorSearch #MongoDB #LLM #MongoDBAtlas #RAG

---

## 繁中對照（僅供閱讀）

小區塊（chunk）的嵌入效果很好，但每個區塊能提供給 LLM 的周邊脈絡很少。[C3] 父子檢索器（parent child retriever）是解決這個問題的方法之一，因為它能為 LLM 提供更廣泛的脈絡，進而改善 RAG 的檢索效果。[C2] MongoDB 在 LangChain 中實作了原生版本，名為 MongoDBAtlasParentDocumentRetriever。[C1]

運作方式：

1. 文件會被切分成小區塊，每個區塊都會被嵌入並儲存在 MongoDB 中。小區塊有助於嵌入模型更準確地反映語意。[C3]
2. 父文件與子文件儲存在同一個集合中，只有區塊會被計算嵌入並建立索引。[C4]
3. 這個單一集合同時作為向量儲存庫與文件儲存庫。[C1]

另一個輔助元件是 MongoDBDocStore，它讓文件可以作為鍵值儲存來使用，支援插入、更新與刪除操作。[C6]

需要留意的取捨：這個設計依賴小區塊來進行比對，因此由父文件這一步來還原更廣泛的脈絡。[C2][C3] 此外，將向量與文件放在一起，就能避免資料表連接與結構遷移，這項好處是來源的說法，請以你自己的工作負載進行測試。[C5]

參考資料：C1, C2, C3, C4, C5, C6
