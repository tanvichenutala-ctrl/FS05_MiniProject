import { useState, type FormEvent } from "react";
import { streamAssistantReply } from "../api/client";

interface Message { id: number; role: "user" | "assistant"; content: string; }

export function AIChatPanel({ token }: { token: string }) {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = question.trim();
    if (!text || sending) return;
    const userMessage: Message = { id: Date.now(), role: "user", content: text };
    const assistantMessage: Message = { id: Date.now() + 1, role: "assistant", content: "" };
    setMessages((current) => [...current, userMessage, assistantMessage]);
    setQuestion(""); setError(""); setSending(true);
    try {
      await streamAssistantReply(token, text, (delta) => {
        setMessages((current) => current.map((message) => message.id === assistantMessage.id
          ? { ...message, content: message.content + delta }
          : message));
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "The assistant could not respond. Please continue manually.");
    } finally { setSending(false); }
  }

  return (
    <section className="panel ai-chat-panel" aria-labelledby="ai-chat-title">
      <p className="eyebrow">FS06 · streaming</p>
      <h2 id="ai-chat-title">Service desk assistant</h2>
      <p className="muted">Demo mode works without a key. Do not enter real customer information.</p>
      <div className="ai-chat-messages" aria-live="polite" aria-relevant="additions text">
        {messages.map((message) => <p className={`ai-chat-message ai-chat-message--${message.role}`} key={message.id}>
          <strong>{message.role === "user" ? "You" : "Assistant"}:</strong> {message.content || (sending && message.role === "assistant" ? "Thinking…" : "")}
        </p>)}
      </div>
      <form onSubmit={submit}>
        <label htmlFor="ai-chat-question">Ask a question</label>
        <textarea id="ai-chat-question" rows={2} maxLength={4000} value={question} onChange={(event) => setQuestion(event.target.value)} placeholder="How should I triage a Wi-Fi issue?" required />
        {error && <p className="form-error" role="alert">{error}</p>}
        <button className="button button--secondary" type="submit" disabled={sending || !question.trim()}>{sending ? "Streaming…" : "Ask assistant"}</button>
      </form>
    </section>
  );
}
