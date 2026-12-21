"use client";

import { useEffect, useRef, useState } from "react";
import { api, errorMessages } from "@/lib/api";
import type { AskAnswer } from "@/lib/types";
import { Icon } from "./Icons";
import { Badge, Button, Card, EmptyState, Spinner } from "./ui";

interface Message {
  role: "user" | "assistant";
  text: string;
  status?: string;
}

const SUGGESTIONS = [
  "Why is the load high?",
  "How do windows affect heat gain?",
  "Why was this capacity suggested?",
];

export function AssistantChat({ assessmentId }: { assessmentId: string }) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const transcriptRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const node = transcriptRef.current;
    if (node) node.scrollTop = node.scrollHeight;
  }, [messages, busy]);

  const send = async (text: string) => {
    const clean = text.trim();
    if (!clean || busy) return;
    setBusy(true);
    setError("");
    setMessages((current) => [...current, { role: "user", text: clean }]);
    setQuestion("");
    try {
      const answer: AskAnswer = await api.ask(assessmentId, clean);
      setMessages((current) => [
        ...current,
        { role: "assistant", text: answer.text, status: answer.status },
      ]);
    } catch (reason) {
      setError(errorMessages(reason)[0]);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card>
      <div className="mb-6 flex items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-ink text-white">
            <Icon name="spark" size={19} />
          </span>
          <div>
            <h2 className="text-lg font-extrabold tracking-[-0.02em] text-ink">Ask this assessment</h2>
            <p className="mt-0.5 text-xs text-muted">Answers are grounded in this saved result only.</p>
          </div>
        </div>
        <Badge tone="brand" icon="shield">Grounded</Badge>
      </div>

      <div className="mb-4 flex flex-wrap gap-2">
        {SUGGESTIONS.map((suggestion) => (
          <button
            key={suggestion}
            type="button"
            disabled={busy}
            onClick={() => send(suggestion)}
            className="rounded-full bg-canvas px-3 py-1.5 text-[11px] font-semibold text-ink-soft ring-1 ring-inset ring-ink/[0.06] transition-all duration-300 hover:-translate-y-0.5 hover:bg-brand-50 hover:text-brand-700 disabled:opacity-50"
          >
            {suggestion}
          </button>
        ))}
      </div>

      <div
        ref={transcriptRef}
        role="log"
        aria-live="polite"
        aria-label="Assistant conversation"
        className="scroll-slim max-h-[320px] min-h-[180px] space-y-3 overflow-y-auto rounded-3xl bg-canvas/70 p-4 ring-1 ring-inset ring-ink/[0.045]"
      >
        {messages.length === 0 ? (
          <EmptyState
            icon="question"
            title="No questions yet"
            description="Ask why the load is high, how a contributor was calculated, or why a capacity was suggested."
          />
        ) : (
          messages.map((message, index) => (
            <div
              key={index}
              className={message.role === "user" ? "flex justify-end" : "flex justify-start"}
            >
              <div
                className={`max-w-[88%] rounded-2xl px-4 py-3 text-xs leading-relaxed ${
                  message.role === "user"
                    ? "bg-ink text-[#F6F5F1]"
                    : "bg-white text-ink-soft shadow-soft ring-1 ring-inset ring-ink/[0.05]"
                }`}
              >
                <div className="mb-1 flex items-center justify-between gap-3">
                  <span className={`text-[10px] font-bold uppercase tracking-[0.14em] ${message.role === "user" ? "text-white/70" : "text-brand-700"}`}>
                    {message.role === "user" ? "You" : "HVACision assistant"}
                  </span>
                  {message.status && message.status !== "ai-grounded" && (
                    <span className="text-[10px] font-semibold opacity-70">{message.status.replaceAll("-", " ")}</span>
                  )}
                </div>
                {message.text}
              </div>
            </div>
          ))
        )}
        {busy && (
          <div className="flex items-center gap-2 text-xs font-semibold text-muted">
            <Spinner className="text-brand-600" />
            Checking the saved numbers…
          </div>
        )}
      </div>

      {error && (
        <p role="alert" className="mt-3 rounded-2xl bg-danger-50 p-3 text-xs font-medium text-danger-700">
          {error}
        </p>
      )}

      <form
        className="mt-4 flex flex-col gap-2 sm:flex-row"
        onSubmit={(event) => {
          event.preventDefault();
          void send(question);
        }}
      >
        <label htmlFor="assistant-question" className="sr-only">Ask a question about this assessment</label>
        <input
          id="assistant-question"
          className="input flex-1"
          placeholder="Ask about this result…"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          disabled={busy}
        />
        <Button type="submit" icon={busy ? undefined : "arrowRight"} disabled={busy || !question.trim()}>
          {busy ? <Spinner className="text-white" /> : null}
          {busy ? "Thinking" : "Ask"}
        </Button>
      </form>
    </Card>
  );
}
