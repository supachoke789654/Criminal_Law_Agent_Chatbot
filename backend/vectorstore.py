from langchain_community.vectorstores import FAISS

def make_retriever_tool(db: FAISS, k: int = 10): #default k = 10
    def retrieve_fn(query: str):
        docs = db.similarity_search(query, k=k)
        items = []

        for d in docs:
            items.append({
                "section": d.metadata.get("section"),
                "chunk_id": d.metadata.get("chunk_id"),
                "content": d.page_content
            })

        return {
            "tool": "retriever",
            "query": query,
            "results": items
        }

    return retrieve_fn

