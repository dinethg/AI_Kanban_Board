"use client";

import { useEffect, useMemo, useRef, useState, type KeyboardEvent } from "react";
import { ApiBoard, BoardData, mapBoardDataToApiBoard } from "@/lib/kanban";

const STORAGE_KEY = "pm-ai-chat-history";

type ChatMessage = {
  role: "user" | "assistant";
  text: string;
  timestamp: string;
};

type AIChatSidebarProps = {
  board: BoardData;
  boardId: string | null;
  onBoardRefresh: (apiBoard: ApiBoard) => void;
  onError?: (message: string | null) => void;
};

export const AIChatSidebar = ({
  board,
  boardId,
  onBoardRefresh,
  onError,
}: AIChatSidebarProps) => {
  const [messages, setMessages] = useState<ChatMessage[]>(() => {
    if (typeof window === "undefined") {
      return [];
    }
    const cached = sessionStorage.getItem(STORAGE_KEY);
    if (!cached) {
      return [];
    }
    try {
      return JSON.parse(cached) as ChatMessage[];
    } catch {
      return [];
    }
  });
  const [draft, setDraft] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [chatError, setChatError] = useState<string | null>(null);
  const historyEndRef = useRef<HTMLDivElement | null>(null);

  const boardSnapshot = useMemo(
    () => mapBoardDataToApiBoard(boardId, board),
    [board, boardId]
  );

  useEffect(() => {
    if (typeof window === "undefined") {
      return;
    }
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(messages));
  }, [messages]);

  useEffect(() => {
    const element = historyEndRef.current;
    if (element && typeof element.scrollIntoView === "function") {
      element.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages]);

  const appendMessage = (message: ChatMessage) => {
    setMessages((previous) => [...previous, message]);
  };

  const handleSend = async () => {
    const trimmed = draft.trim();
    if (!trimmed || isSending) {
      return;
    }
    setDraft("");
    const userMessage: ChatMessage = {
      role: "user",
      text: trimmed,
      timestamp: new Date().toISOString(),
    };
    appendMessage(userMessage);
    setChatError(null);
    onError?.(null);
    setIsSending(true);

    try {
      const response = await fetch("/ai/structured", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt: trimmed, board_state: boardSnapshot }),
      });

      if (!response.ok) {
        const errorPayload = await response
          .json()
          .catch(() => ({ detail: "AI assistant request failed." }));
        throw new Error(errorPayload?.detail || "AI assistant request failed.");
      }

      const payload = (await response.json()) as {
        response_text?: string;
        answer?: string;
        board?: ApiBoard;
      };

      if (payload.board) {
        onBoardRefresh(payload.board);
      }

      const assistantText =
        payload.response_text || payload.answer || "AI assistant replied.";
      const assistantMessage: ChatMessage = {
        role: "assistant",
        text: assistantText,
        timestamp: new Date().toISOString(),
      };
      appendMessage(assistantMessage);
    } catch (error) {
      const message =
        error instanceof Error
          ? error.message
          : "AI assistant could not process your request.";
      setChatError(message);
      onError?.("AI assistant could not process your request.");
    } finally {
      setIsSending(false);
    }
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      handleSend();
    }
  };

  return (
    <section className="flex w-full flex-col gap-4 rounded-[30px] border border-[var(--stroke)] bg-white/90 p-6 shadow-[var(--shadow)] backdrop-blur lg:w-[300px] lg:self-stretch lg:max-h-full">
      <div className="flex items-center justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.3em] text-[var(--gray-text)]">
            AI Companion
          </p>
          <h2 className="text-xl font-semibold text-[var(--navy-dark)]">
            Strategy Sidekick
          </h2>
        </div>
        <span className="rounded-full bg-[var(--accent-yellow)] px-3 py-1 text-[10px] font-semibold uppercase tracking-[0.3em] text-[var(--navy-dark)]">
          beta
        </span>
      </div>

      <div className="flex flex-1 flex-col gap-3 overflow-y-auto pr-1">
        {messages.length === 0 ? (
          <p className="text-xs text-[var(--gray-text)]">
            Ask the assistant to suggest ordering tips or tidy the board.
          </p>
        ) : (
          messages.map((message, index) => (
            <div key={`${message.role}-${index}`} className="flex flex-col gap-1">
              <span className="text-[10px] uppercase tracking-[0.35em] text-[var(--gray-text)]">
                {message.role === "user" ? "You" : "AI"}
              </span>
              <div
                className={`rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                  message.role === "user"
                    ? "self-end bg-[var(--primary-blue)] text-white"
                    : "border border-[var(--stroke)] bg-white text-[var(--navy-dark)]"
                }`}
              >
                {message.text}
              </div>
            </div>
          ))
        )}
        <div ref={historyEndRef} />
      </div>

      {chatError && (
        <p className="text-xs uppercase tracking-[0.2em] text-red-600">
          {chatError}
        </p>
      )}

      <div className="flex flex-col gap-2">
        <label className="text-[10px] font-semibold uppercase tracking-[0.3em] text-[var(--gray-text)]">
          Ask the AI
        </label>
        <textarea
          rows={3}
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="e.g. “Move the risk-most card to Done and comment on progress.”"
          className="w-full resize-none rounded-[20px] border border-[var(--stroke)] bg-[var(--surface)] px-4 py-3 text-sm text-[var(--navy-dark)] outline-none transition focus:border-[var(--primary-blue)]"
        />
        <button
          type="button"
          onClick={handleSend}
          disabled={!draft.trim() || isSending}
          className="rounded-2xl bg-[var(--secondary-purple)] px-4 py-3 text-xs font-semibold uppercase tracking-[0.35em] text-white transition hover:bg-[#5a2b7a] disabled:cursor-not-allowed disabled:opacity-70"
        >
          {isSending ? "Thinking..." : "Send to AI"}
        </button>
      </div>
    </section>
  );
};
