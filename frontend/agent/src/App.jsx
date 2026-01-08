import { useState, useRef, useEffect } from "react";
import "./App.css";
import { GoLaw } from "react-icons/go";

export default function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [hintHidden, setHintHidden] = useState(false);
  const chatEndRef = useRef(null);
  const wsRef = useRef(null);
  const typingIntervalRef = useRef(null);

  // เปิด WebSocket
  useEffect(() => {
    wsRef.current = new WebSocket("ws://localhost:5173/ws/chat");

    wsRef.current.onopen = () => {
      console.log("WebSocket connected");
    };

    wsRef.current.onmessage = (event) => {
      const data = event.data;

      //หยุดการเเสดง . .. ...
      if (typingIntervalRef.current) {
        clearInterval(typingIntervalRef.current);
        typingIntervalRef.current = null;
      }

      setMessages((prev) => {
        const newMessages = [...prev];
        const lastIndex = newMessages.length - 1;

        //ถ้าเป็นข้อความ AI ให้ stream
        if (newMessages[lastIndex]?.role === "assistant") {
          let i = 0;

          const interval = setInterval(() => {
            i++;
            setMessages((prevInner) => {
              const innerCopy = [...prevInner];
              innerCopy[lastIndex] = {
                ...innerCopy[lastIndex],
                content: data.slice(0, i),
              };
              return innerCopy;
            });

            if (i >= data.length) clearInterval(interval);
          }, 20); //20 ms ต่อ 1 char
        }

        return newMessages;
      });
    };

    wsRef.current.onclose = () => {
      console.log("WebSocket disconnected");
    };

    return () => {
      wsRef.current.close();
    };
  }, []);

  const sendMessage = () => {
    if (!input.trim() || !wsRef.current) return;

    // แสดง user message + เตรียม Ai chat
    setMessages((prev) => [
      ...prev,
      { role: "user", content: input },
      { role: "assistant", content: "" , typing: true },
    ]);

    // เริ่มพิมพ์ ... ระหว่างรอ
    let dots = 1;
    typingIntervalRef.current = setInterval(() => {
      dots = (dots % 3) + 1;
      setMessages((prev) => {
        const copy = [...prev];
        const lastIndex = copy.length - 1;

        if (copy[lastIndex]?.typing) {
          copy[lastIndex] = {
            ...copy[lastIndex],
            content: ".".repeat(dots),
          };
        }
        return copy;
      });
    }, 500); // 500 ms ต่อ 1 dot

    // ส่ง query ไป backend
    wsRef.current.send(
      JSON.stringify({
        query: input,
      })
    );

    setInput("");
    setHintHidden(true);
  };

  // scroll chat ลงอัตโนมัติ
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  return (
    <div className="app-wrapper">
      <header className="app-header">
        <GoLaw size={40} color="#0a07c9ff" style={{ marginRight: "8px" }} />
        แชทบอทกฎหมายทางอาญา
      </header>

      <div
        className={`chat-wrapper ${
          messages.length === 0 ? "center-input" : "has-msg"
        }`}
      >
        {messages.length > 0 && (
          <div className="chat-container">
            {messages.map((m, i) => (
              <div key={i} className={`message ${m.role}`}>
                {m.content}
              </div>
            ))}
            <div ref={chatEndRef} />
          </div>
        )}

        <div className="input-bar">
          <div className="input-bar-inner">
            {!hintHidden && (
              <div className="input-hint">สวัสดี มีอะไรให้เราช่วยไหมครับ</div>
            )}

            <input
              value={input}
              placeholder="พิมพ์ข้อความ..."
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && sendMessage()}
            />

            <button onClick={sendMessage}>ส่ง</button>
          </div>
        </div>
      </div>
    </div>
  );
}
