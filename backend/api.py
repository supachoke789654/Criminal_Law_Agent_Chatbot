import os
import json
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from pydantic import BaseModel
from agent_runner import CriminalLawGraph
from langchain_openai import ChatOpenAI
from vectorstore import make_retriever_tool
from ingest import load_faiss, build_faiss_from_chunks, make_chunk

load_dotenv()

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
MODEL_NAME = os.environ.get("MODEL_NAME")
INDEX_PATH = "faiss_index"
folder_path="ประมวลกฎหมายอาญา/"

faiss_db = None
retriever_tool = None
graph = None

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

# โหลด FAISS และสร้าง Graph ตอน startup
@app.on_event("startup")
def startup_event():
    global faiss_db, retriever_tool, graph

    # 1 โหลด FAISS DB ถ้ามี ถ้าไม่มี สร้างใหม่
    try:
        faiss_db = load_faiss(INDEX_PATH)
        print("FAISS DB loaded from disk")
    except Exception:
        print("FAISS DB not found, building new one...")
        chunks = make_chunk(folder_path)
        faiss_db = build_faiss_from_chunks(chunks, persist_path=INDEX_PATH)

    if faiss_db is None:
        raise RuntimeError("No documents loaded for vectorstore")

    # 2 สร้าง retriever
    retriever_tool = make_retriever_tool(faiss_db, k=10)

    # 3 สร้าง LLM และ Graph
    llm = ChatOpenAI(
        api_key=OPENAI_API_KEY,
        model=MODEL_NAME,
        temperature=0
    )
    graph = CriminalLawGraph(llm, retriever_tool, memory_store=[])

# WebSocket endpoint
@app.websocket("/ws/chat")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    try:
        while True:
            # รับข้อความจาก client
            data = await ws.receive_text()
            payload = json.loads(data)
            query = payload.get("query", "")

            # เรียก Graph
            state = graph.graph.invoke({"query": query})

            # เอาคำตอบ
            answer = state.get("answer")

            await ws.send_text(answer)

    except WebSocketDisconnect:
        print("Client disconnected")

class ChatRequest(BaseModel):
    query: str

#เอาไว้ทดสอบ Backend only
@app.post("/chat")
def chat(request: ChatRequest):
    # เรียก Graph
    state = graph.graph.invoke({"query": request.query})
    answer = state.get("answer")
    return {"answer": answer}