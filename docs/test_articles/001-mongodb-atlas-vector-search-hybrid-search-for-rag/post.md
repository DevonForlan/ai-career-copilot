# MongoDB Atlas Vector Search hybrid search for RAG

> 狀態：in_review（**未經人工核准，測試貼文，不會發布**）

Vector search alone isn't always enough for RAG. Here's how hybrid search works in MongoDB Atlas.

The basic flow: vectorize the prompt, retrieve similar documents, and pass them with the prompt to the LLM as context [C16].

Hybrid search aggregates different search methods and uses ranking algorithms to return unified results. $rankFusion and $scoreFusion do this [C1].

How they differ:
- $rankFusion ranks by position using RRF; $scoreFusion ranks by scores from the input pipelines [C14].
- RRF is 1 / (r + rank_constant), and the rank_constant is fixed at 60 [C3][C2].
- $scoreFusion supports none, sigmoid, and minMaxScaler normalization [C4]. It's needed because score scales differ, e.g. vector vs BM25 [C5].

Practical notes: MongoDB recommends per-query weighting of lexical and vector queries over static weights [C7], and limiting results per sub-pipeline [C12]. $rerank can reorder results afterward [C15].

Trade-off: sub-pipelines must run against the same collection [C8], and pagination isn't supported [C10]. Versions differ too: $rankFusion needs 8.0+, $scoreFusion 8.3+ [C11].

References: C1, C2, C3, C4, C5, C7, C8, C10, C11, C12, C14, C15, C16

#MongoDB #MongoDBAtlas #RAG #VectorSearch #LLM

---

## 繁中對照（僅供閱讀）

僅靠向量搜尋，並不總是足以支撐 RAG。以下說明混合搜尋在 MongoDB Atlas 中的運作方式。

基本流程：將提示詞向量化、檢索相似文件，再把這些文件連同提示詞一起作為上下文傳給 LLM [C16]。

混合搜尋會整合不同的搜尋方法，並透過排名演算法回傳統一的結果。$rankFusion 與 $scoreFusion 就是用來做這件事 [C1]。

兩者的差異：
- $rankFusion 依據名次位置，使用 RRF 進行排名；$scoreFusion 則依據各輸入管線的分數進行排名 [C14]。
- RRF 的公式為 1 / (r + rank_constant)，其中 rank_constant 固定為 60 [C3][C2]。
- $scoreFusion 支援 none、sigmoid 與 minMaxScaler 三種正規化方式 [C4]。這是必要的，因為不同搜尋的分數尺度並不相同，例如向量搜尋與 BM25 [C5]。

實務建議：MongoDB 建議針對每次查詢分別調整詞彙查詢與向量查詢的權重，而非使用靜態權重 [C7]，同時也建議限制每個子管線回傳的結果數量 [C12]。之後還可以使用 $rerank 重新排序結果 [C15]。

取捨：各子管線必須在同一個集合上執行 [C8]，且不支援分頁 [C10]。版本需求也不同：$rankFusion 需要 8.0 以上，$scoreFusion 則需要 8.3 以上 [C11]。

參考資料：C1, C2, C3, C4, C5, C7, C8, C10, C11, C12, C14, C15, C16
