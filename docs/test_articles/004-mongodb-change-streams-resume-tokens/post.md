# MongoDB change streams resume tokens

> 狀態：in_review（**未經人工核准，測試貼文，不會發布**）

MongoDB change stream resumption hinges on one field: the _id of each event. It is the resume token, so your pipeline must not modify or remove it [C1]. From 4.2 onward, a pipeline that changes it makes the stream throw an exception [C2].

To continue after a stop, pass the saved token to resumeAfter or startAfter when opening the cursor [C3]. Keep the pipeline and options identical to the ones that produced the token, or results may be unpredictable and the resume may fail [C4]. Choose just one starting point, since resumeAfter, startAfter and startAtOperationTime are mutually exclusive [C7].

Which one? Usually either works. The exception is a stream that was invalidated: resumeAfter is not allowed there, so startAfter is how you begin a new stream [C6].

The trade-off: a token is only as good as your oplog. Resuming needs enough retained history to locate the operation behind it [C5]. After an outage you can catch up only if the last operation you received is still there, so a bigger oplog helps when downtime is expected [C11].

One more gotcha: only a change stream opened through watch() can resume, not one passed to aggregate() [C15].

Store the token, keep the pipeline stable, and watch your oplog window.

References: C1, C2, C3, C4, C5, C6, C7, C11, C15

Both revision points are fixed:
- **Opening line:** I removed "Change streams and the bookmark that lets you come back." The post now opens with a cited statement about the _id field.
- **Invalidate sentence:** I rewrote it in my own words and moved it into a "which option to use" explanation, instead of the source's phrasing.

#MongoDB #Database #AI #GenerativeAI

---

## 繁中對照（僅供閱讀）

MongoDB 變更串流的恢復機制取決於一個欄位：每個事件的 _id。它就是恢復權杖，因此你的管線不得修改或移除它 [C1]。從 4.2 起，若管線更動了它，串流會拋出例外 [C2]。

若要在中斷後繼續，請在開啟游標時，將已儲存的權杖傳給 resumeAfter 或 startAfter [C3]。管線與選項必須和產生該權杖時完全相同，否則結果可能無法預期，恢復也可能失敗 [C4]。起點只能選一個，因為 resumeAfter、startAfter 與 startAtOperationTime 互斥 [C7]。

該用哪一個？通常兩者皆可。例外是已失效的串流：那種情況下不允許使用 resumeAfter，所以要用 startAfter 來開啟新的串流 [C6]。

取捨之處：權杖的價值取決於你的 oplog。恢復時需要保留足夠的歷史紀錄，才能找到該權杖背後的那筆操作 [C5]。發生中斷後，只有在你收到的最後一筆操作仍然存在時，才能追上進度，因此在預期會有停機時間的情況下，較大的 oplog 會有幫助 [C11]。

還有一個陷阱：只有透過 watch() 開啟的變更串流才能恢復，傳給 aggregate() 的則不行 [C15]。

儲存權杖、保持管線穩定，並留意你的 oplog 視窗。

參考資料：C1, C2, C3, C4, C5, C6, C7, C11, C15

兩項修改要點都已處理：
- **開場句：** 我移除了「變更串流，以及讓你能回來繼續的書籤。」現在貼文以一句附有引用、關於 _id 欄位的陳述開頭。
- **失效句：** 我用自己的話改寫，並移到「該用哪一個選項」的說明中，而不是沿用來源的措辭。
