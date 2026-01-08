import os
from typing import TypedDict, List, Optional
from langgraph.graph import StateGraph, END
from langchain_core.messages import AIMessage
from langchain_openai import ChatOpenAI
import json
from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
MODEL_NAME = os.environ.get("MODEL_NAME") 

llm = ChatOpenAI(
    api_key=OPENAI_API_KEY,
    model=MODEL_NAME,
    temperature=0,
)


class LawState(TypedDict):
    query: str

    # planner outputs
    use_rag: bool
    use_memory: bool
    not_criminal: bool

    # RAG
    retrieved_docs: Optional[List[dict]]
    selected_docs: Optional[List[dict]]

    # memory
    memory: Optional[List[dict]]

    # final
    answer: Optional[str]

class CriminalLawGraph:
    def __init__(
        self,
        llm,
        retriever_tool,
        memory_store: list
    ):
        self.llm = llm
        self.retriever_tool = retriever_tool
        self.memory_store = memory_store
        self.graph = self._build_graph()

    def planner_node(self, state: LawState) -> LawState:
        
        memory_text = ""
        if state.get("memory"):
            memory_text = "\n".join(
                f"Q: {item['query']}\nA: {item['answer']}"
                for item in state["memory"]
            )
        else:
            memory_text = "ไม่มี memory เก่า"

        
        prompt = f"""
        วิเคราะห์ query ต่อไปนี้:
        "{state['query']}"
        
        เเละวิเคราะห์ว่า query นั้นเป็น query ต้องอ้างอิงจาก memory หรือเป็นการถามต่อจากคําตอบใน memory ไหม
        {memory_text}
        
        เงื่อนไข:
        - ถ้าไม่เกี่ยวกับกฎหมายอาญา → "not_criminal": true
        - ถ้า query ต้องอ้างอิงจาก memory หรือเป็นการถามต่อจากคําตอบใน memory → "use_memory": true
        - ถ้า query เกี่ยวข้องกับกฎหมายอาญา → "use_rag": true
        - คำตอบต้องเป็น JSON เท่านั้น ห้ามมีข้อความอื่น

        รูปแบบ JSON ที่ต้องตอบ:

        {{
          "use_rag": true,
          "use_memory": true,
          "not_criminal": true
        }}

        หมายเหตุ:
        - ค่า true/false ใน JSON ต้องเป็น lowercase ตามมาตรฐาน JSON
        - อย่าพิมพ์คำอธิบายหรือข้อความอื่น ๆ นอกจาก JSON
        """

        resp = self.llm.invoke(prompt)
        # ดึง string จาก AIMessage
        if isinstance(resp, AIMessage):
            content = resp.content
        else:
            content = str(resp)  # fallback เป็น string

        # แปลง JSON ด้วย try-except
        try:
            result = json.loads(content)
        except json.JSONDecodeError:
            print("JSON decode error:", content)
            # fallback ถ้า decode ไม่ได้
            result = {
                "use_rag": False,
                "use_memory": False,
                "not_criminal": True
            }

        return {
            **state,
            **result
        }

    def rag_node(self, state: LawState) -> LawState:
        if not state["use_rag"]:
            return state

        # retrieve 10 docs
        retrieval = self.retriever_tool(state["query"])
        docs = retrieval["results"][:10]

        # let LLM select max 3
        context = "\n\n".join(
            f"[{i}] {d['content']}"
            for i, d in enumerate(docs)
        )

        prompt = f"""
        คำถาม:
        {state['query']}

        เอกสาร:
        {context}

        เลือกเอกสารที่เกี่ยวข้องไม่เกิน 3 รายการ
        ตอบเป็น list ของ index เช่น [0,2,5]
        """

        resp = self.llm.invoke(prompt)
        
        if isinstance(resp, AIMessage):
            content = resp.content
        else:
            content = str(resp)

        # แปลงเป็น list ของ int
        try:
            selected_idx = json.loads(content)  # "[0,2,5]" -> [0,2,5]
        except json.JSONDecodeError:
            print("Cannot parse JSON from LLM:", content)
            selected_idx = []

        # safety check: convert items to int
        selected_docs = [docs[i] for i in selected_idx if i < len(docs)]

        return {
            **state,
            "retrieved_docs": docs,
            "selected_docs": selected_docs
        }

    def memory_node(self, state: LawState) -> LawState:
        if not state["use_memory"]:
            return state

        if not self.memory_store:
            return state

        return {
            **state,
            "memory": self.memory_store
        }

    def answer_node(self, state: LawState) -> LawState:
        docs_text = ""
        if state.get("selected_docs"):
            docs_text = "\n\n".join(
                d["content"] for d in state["selected_docs"]
            )

        memory_text = ""
        if state.get("memory"):
            memory_text = "\n".join(
            f"Q: {item['query']}\nA: {item['answer']}"
            for item in state["memory"]
)


        prompt = f"""
        ใช้ข้อมูลต่อไปนี้ในการตอบคำถามกฎหมายอาญา ช่วยตอบให้อ่านเข้าใจง่าย อย่าใช้เครื่องหมายเยอะ

        Memory:
        {memory_text}

        เอกสาร:
        {docs_text}

        คำถาม:
        {state['query']}
        """
        
        answer = self.llm.invoke(prompt)

        return {
            **state,
            "answer": answer.content
        }

    def not_criminal_node(self, state: LawState) -> LawState:
        return {
            **state,
            "answer": "ขออภัย ไม่สามารถตอบคําถามนี้ได้"
        }
    
    def add_memory_node(self, state: LawState) -> LawState:

        if not state.get("answer"):
            return state

        self.memory_store.append({
            "query": state["query"],
            "answer": state["answer"]
        })

        # เก็บแค่ 3 ตัวล่าสุดใน memory
        self.memory_store = self.memory_store[-3:]

        return {
            **state,
            "memory": self.memory_store
        }


    def _build_graph(self):
        g = StateGraph(LawState)

        g.add_node("planner", self.planner_node)
        g.add_node("rag", self.rag_node)
        g.add_node("memory", self.memory_node)
        g.add_node("answer", self.answer_node)
        g.add_node("not_criminal", self.not_criminal_node)
        g.add_node("add_memory", self.add_memory_node)

        g.set_entry_point("planner")

        g.add_conditional_edges(
            "planner",
            lambda s: "not_criminal"
            if s.get("not_criminal", False) and not s.get("use_memory", False)
            else "rag"
        )



        g.add_edge("rag", "memory")
        g.add_edge("memory", "answer")
        g.add_edge("answer", "add_memory")
        g.add_edge("add_memory", END)

        g.add_edge("not_criminal", END)

        return g.compile()

