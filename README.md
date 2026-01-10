# ระบบแชทบอทกฎหมายอาญา (Criminal Law Chatbot)

โปรเจกต์นี้เป็นระบบแชทบอทสำหรับให้คำปรึกษาด้านกฎหมายอาญา  
โดยแบ่งสถาปัตยกรรมออกเป็น Frontend และ Backend อย่างชัดเจน

Demo : https://www.youtube.com/watch?v=sXD9NtJlHSs

Frontend พัฒนาด้วย **React (Vite)**  
Backend พัฒนาด้วย **FastAPI** พร้อมรองรับ **WebSocket** และใช้ **LangGraph** ในการควบคุมลำดับการทำงานของ Agent

---

## LangGraph Architecture

ระบบประกอบด้วย LangGraph Nodes ดังนี้

1. **Planner Node**  
   ใช้ Large Language Model (LLM) ในการวิเคราะห์คำถามของผู้ใช้  
   และตัดสินใจว่าจะส่งคำถามไปยัง Node ใดเพื่อประมวลผลต่อไป

2. **RAG Node**  
   ใช้ LLM ร่วมกับระบบ Retrieval เพื่อค้นหาข้อมูลกฎหมายที่เกี่ยวข้องจากฐานความรู้

3. **Memory Node**  
   ทำหน้าที่จัดเก็บและนำข้อมูลบริบทจากการสนทนาก่อนหน้า  
   มาใส่ใน Prompt เพื่อให้การตอบคำถามมีความต่อเนื่อง

4. **Not Criminal Law Node**  
   จะทำงานเมื่อคำถามของผู้ใช้ไม่เกี่ยวข้องกับกฎหมายอาญา  
   เพื่อแยกกรณีและตอบกลับอย่างเหมาะสม

5. **Answer Node**  
   เป็น Node สุดท้ายที่ใช้ LLM ในการสรุปและสร้างคำตอบให้กับผู้ใช้

---

## Retrieval-Augmented Generation (RAG)

ระบบ RAG ในโปรเจกต์นี้ประกอบด้วยขั้นตอนดังนี้

1. **Vector Search**  
   - ค้นหาเอกสารที่เกี่ยวข้องจำนวน `k = 10` รายการ

2. **LLM Reranker**  
   - ใช้ LLM ในการคัดเลือกเอกสารที่มีความสำคัญที่สุด  
   - เลือกมาไม่เกิน 3 เอกสาร เพื่อนำไปใช้ในการตอบคำถาม

> **หมายเหตุ**  
> ในระบบนี้ 1 chunk ของข้อมูล เทียบเท่ากับกฎหมายอาญา 1 มาตรา

---

## Running with Docker

เมื่อรันระบบด้วย Docker Compose สามารถเข้าถึงบริการต่าง ๆ ได้ดังนี้

- **Frontend**  
  http://localhost:5173

- **Backend API**  
  http://localhost:8000

- **WebSocket Endpoint**  
  ws://localhost:8000/ws
