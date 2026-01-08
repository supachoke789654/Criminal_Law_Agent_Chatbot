import os
import re
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from dotenv import load_dotenv

load_dotenv()
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")

def make_chunk(folder_path):
    law = []

    # อ่านไฟล์ txt
    for root, dirs, files in os.walk(folder_path):
        for filename in files:
            if filename.lower().endswith(".txt"):
                file_path = os.path.join(root, filename)
                with open(file_path, "r", encoding="utf-8") as f:
                    law += f.read().split("\n")

    # รวมข้อความตาม "มาตรา"
    law_to_doc = []
    current_doc = ""

    for line in law:
        line = line.strip()
        if not line:
            continue

        if line.startswith("มาตรา"):
            if current_doc:
                law_to_doc.append(current_doc)
            current_doc = line
        else:
            current_doc += " " + line

    # เพิ่มมาตราสุดท้าย
    if current_doc:
        law_to_doc.append(current_doc)

    # (ตัดอันแรกที่เป็นคําอธิบายทิ้ง)
    law_to_doc = law_to_doc[1:]

    # สร้าง chunks
    chunks = []
    for idx, doc in enumerate(law_to_doc):
        match = re.match(r"(มาตรา\s+\d+)", doc)
        section = match.group(1) if match else "unknown"

        chunks.append({
            "chunk_id": idx,
            "section": section,
            "text": doc
        })

    return chunks

def build_faiss_from_chunks(
    chunks,
    persist_path="faiss_index"):
    
    documents = [
        Document(
            page_content=c["text"],
            metadata={
                "chunk_id": c["chunk_id"],
                "section": c["section"]
            }
        )
        for c in chunks
    ]

    if not documents:
        return None

    embeddings = OpenAIEmbeddings(
        openai_api_key=OPENAI_API_KEY
    )

    db = FAISS.from_documents(documents, embeddings)

    os.makedirs(persist_path, exist_ok=True)
    db.save_local(persist_path)

    return db


def load_faiss(persist_path="faiss_index"):
    embeddings = OpenAIEmbeddings(
        openai_api_key=OPENAI_API_KEY
    )
    return FAISS.load_local(persist_path, embeddings)