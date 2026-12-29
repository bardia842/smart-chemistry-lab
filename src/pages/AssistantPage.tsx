import { Bot, Copy, Plus, RefreshCw, RotateCcw, Send, Trash2, User } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState, type ComponentPropsWithoutRef, type ReactNode } from "react";
import ReactMarkdown from "react-markdown";
import rehypeKatex from "rehype-katex";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import { Badge, Button, EmptyState, IconButton, Textarea } from "../components/ui";
import { engineCall } from "../services/engine";
import { useApp } from "../store/app-store";
import type { ChatMessage, LabState } from "../types";
import { formatNumber, nowTime } from "../utils/format";

interface ChatSession {
  id: string;
  title: string;
  createdAt: string;
}

const SESSIONS_KEY = "scl-chat-sessions-v2";
const MESSAGES_KEY = "scl-chat-messages-v2";

function readStorage<T>(key: string, fallback: T): T {
  try {
    const raw = window.localStorage.getItem(key);
    if (raw) return JSON.parse(raw) as T;
  } catch {
    return fallback;
  }
  return fallback;
}

function writeStorage(key: string, value: unknown): void {
  try {
    window.localStorage.setItem(key, JSON.stringify(value));
  } catch {
    return;
  }
}

function MarkdownPre({ children, ...props }: ComponentPropsWithoutRef<"pre">) {
  const ref = useRef<HTMLPreElement | null>(null);
  const { t } = useApp();
  const copy = async (): Promise<void> => {
    const text = ref.current?.innerText ?? "";
    try {
      await navigator.clipboard.writeText(text.replace(t("کپی کد", "Copy code"), "").trim());
    } catch {
      return;
    }
  };
  return (
    <div style={{ position: "relative" }}>
      <Button
        variant="secondary"
        size="sm"
        onClick={() => void copy()}
        style={{ position: "absolute", top: 8, insetInlineEnd: 8, zIndex: 2, minHeight: 28 }}
      >
        <Copy size={13} />
        {t("کپی", "Copy")}
      </Button>
      <pre ref={ref} {...props}>
        {children}
      </pre>
    </div>
  );
}

function MarkdownContent({ content }: { content: string }) {
  return (
    <ReactMarkdown
      remarkPlugins={[remarkGfm, remarkMath]}
      rehypePlugins={[rehypeKatex]}
      components={{
        pre: MarkdownPre,
        code({ className, children, ...props }: ComponentPropsWithoutRef<"code"> & { children?: ReactNode }) {
          const isBlock = Boolean(className) || String(children ?? "").includes("\n");
          if (isBlock) {
            return (
              <code className={className} {...props}>
                {children}
              </code>
            );
          }
          return (
            <code
              className={className}
              style={{ background: "var(--surface-3)", border: "1px solid var(--border)", borderRadius: 6, padding: "1px 6px", direction: "ltr", unicodeBidi: "isolate" }}
              {...props}
            >
              {children}
            </code>
          );
        },
        a({ children, href }: ComponentPropsWithoutRef<"a">) {
          return (
            <a href={href} target="_blank" rel="noreferrer" style={{ color: "var(--accent-strong)", textDecoration: "underline" }}>
              {children}
            </a>
          );
        },
      }}
    >
      {content}
    </ReactMarkdown>
  );
}

export function AssistantPage() {
  const { t, pushToast, lang } = useApp();
  const [sessions, setSessions] = useState<ChatSession[]>(() => readStorage<ChatSession[]>(SESSIONS_KEY, []));
  const [activeSessionId, setActiveSessionId] = useState<string>("");
  const [messagesBySession, setMessagesBySession] = useState<Record<string, ChatMessage[]>>(() =>
    readStorage<Record<string, ChatMessage[]>>(MESSAGES_KEY, {}),
  );
  const [input, setInput] = useState("");
  const [sessionQuery, setSessionQuery] = useState("");
  const [thinking, setThinking] = useState(false);
  const [labState, setLabState] = useState<LabState | null>(null);
  const scrollRef = useRef<HTMLDivElement | null>(null);

  const activeSession = sessions.find((s) => s.id === activeSessionId) ?? sessions[0];
  const messages = useMemo(
    () => (activeSession ? (messagesBySession[activeSession.id] ?? []) : []),
    [activeSession, messagesBySession],
  );

  useEffect(() => {
    if (sessions.length === 0) {
      const first: ChatSession = {
        id: `session-${Date.now()}`,
        title: t("گفت‌وگوی جدید", "New conversation"),
        createdAt: new Date().toISOString(),
      };
      setSessions([first]);
      setActiveSessionId(first.id);
      return;
    }
    if (!sessions.some((s) => s.id === activeSessionId)) setActiveSessionId(sessions[0].id);
  }, [sessions, activeSessionId, t]);

  useEffect(() => {
    writeStorage(SESSIONS_KEY, sessions);
  }, [sessions]);

  useEffect(() => {
    writeStorage(MESSAGES_KEY, messagesBySession);
  }, [messagesBySession]);

  useEffect(() => {
    const el = scrollRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [messages, thinking, activeSessionId]);

  const loadContext = useCallback(async () => {
    try {
      const data = await engineCall<{ state: LabState }>("lab.state");
      setLabState(data.state);
    } catch {
      setLabState(null);
    }
  }, []);

  useEffect(() => {
    void loadContext();
  }, [loadContext]);

  const appendMessage = useCallback(
    (sessionId: string, message: ChatMessage) => {
      setMessagesBySession((prev) => ({
        ...prev,
        [sessionId]: [...(prev[sessionId] ?? []), message],
      }));
    },
    [],
  );

  const sendQuestion = useCallback(
    async (questionRaw: string) => {
      const question = questionRaw.trim();
      if (!question || !activeSession || thinking) return;
      const sessionId = activeSession.id;
      const userMessage: ChatMessage = {
        id: `m-${Date.now()}-u`,
        role: "user",
        content: question,
        time: nowTime(),
      };
      appendMessage(sessionId, userMessage);
      setSessions((prev) =>
        prev.map((s) =>
          s.id === sessionId && s.title === t("گفت‌وگوی جدید", "New conversation")
            ? { ...s, title: question.slice(0, 42) }
            : s,
        ),
      );
      setThinking(true);
      try {
        const data = await engineCall<{ markdown?: string; raw_text?: string; ok?: boolean; error?: string | null }>("ai.ask", {
          question,
        });
        const content =
          data.markdown ||
          data.raw_text ||
          (data.error ? `${t("خطا در دریافت پاسخ", "Could not get a response")}: ${data.error}` : t("پاسخ خالی بود", "Empty response"));
        appendMessage(sessionId, {
          id: `m-${Date.now()}-a`,
          role: "assistant",
          content,
          time: nowTime(),
          error: data.ok === false,
        });
      } catch (err) {
        appendMessage(sessionId, {
          id: `m-${Date.now()}-e`,
          role: "assistant",
          content: `${t("پاسخ دستیار دریافت نشد", "Assistant response failed")}: ${err instanceof Error ? err.message : String(err)}`,
          time: nowTime(),
          error: true,
        });
      } finally {
        setThinking(false);
        void loadContext();
      }
    },
    [activeSession, appendMessage, loadContext, thinking, t],
  );

  const retry = useCallback(
    (assistantId: string) => {
      if (!activeSession) return;
      const list = messagesBySession[activeSession.id] ?? [];
      const index = list.findIndex((m) => m.id === assistantId);
      const previousUser = [...list.slice(0, index)].reverse().find((m) => m.role === "user");
      if (!previousUser) return;
      setMessagesBySession((prev) => ({
        ...prev,
        [activeSession.id]: (prev[activeSession.id] ?? []).filter((m) => m.id !== assistantId),
      }));
      window.setTimeout(() => void sendQuestion(previousUser.content), 30);
    },
    [activeSession, messagesBySession, sendQuestion],
  );

  const newSession = async (): Promise<void> => {
    const session: ChatSession = {
      id: `session-${Date.now()}`,
      title: t("گفت‌وگوی جدید", "New conversation"),
      createdAt: new Date().toISOString(),
    };
    setSessions((prev) => [session, ...prev]);
    setActiveSessionId(session.id);
    try {
      await engineCall("ai.newSession", {});
    } catch {
      return;
    }
  };

  const deleteSession = async (session: ChatSession): Promise<void> => {
    setMessagesBySession((prev) => {
      const next = { ...prev };
      delete next[session.id];
      return next;
    });
    setSessions((prev) => {
      const next = prev.filter((s) => s.id !== session.id);
      if (next.length === 0) {
        const fresh: ChatSession = {
          id: `session-${Date.now()}`,
          title: t("گفت‌وگوی جدید", "New conversation"),
          createdAt: new Date().toISOString(),
        };
        setActiveSessionId(fresh.id);
        return [fresh];
      }
      if (activeSessionId === session.id) setActiveSessionId(next[0].id);
      return next;
    });
    try {
      await engineCall("ai.deleteSession", { session_id: session.id });
    } catch {
      return;
    }
  };

  const copyMessage = async (content: string): Promise<void> => {
    try {
      await navigator.clipboard.writeText(content);
      pushToast(t("کپی شد", "Copied"));
    } catch {
      pushToast(t("کپی ناموفق بود", "Copy failed"), undefined, "error");
    }
  };

  const suggestions = [
    t("واکنش HCl و NaOH را با معادله موازنه‌شده توضیح بده", "Explain the HCl + NaOH reaction with a balanced equation"),
    t("نقطه هم‌ارزی در تیتراسیون یعنی چه و چطور از نمودار خوانده می‌شود؟", "What is the equivalence point and how do I read it from the curve?"),
    t("اگر غلظت اسید دو برابر شود، منحنی تیتراسیون چه تغییری می‌کند؟", "How does the curve change if acid concentration doubles?"),
    t("اگر ۲ میلی‌لیتر باز بیشتر اضافه کنم pH چقدر می‌شود؟", "If I add 2 mL more base, what will the pH be?"),
  ];

  return (
    <div className="page-stack">
      <div className="page-heading">
        <div>
          <h1>{t("دستیار هوشمند آزمایشگاه", "Laboratory AI Assistant")}</h1>
          <p>{t("پرسش علمی با Markdown، جدول و فرمول؛ اعداد دقیق pH همیشه از موتور شیمی داخلی می‌آیند.", "Scientific Q&A with Markdown, tables and formulas; exact pH values always come from the internal chemistry engine.")}</p>
        </div>
        {labState ? (
          <Badge tone="info">
            {labState.acid_name} · pH <span className="mono">{formatNumber(labState.ph, 3)}</span>
          </Badge>
        ) : null}
      </div>

      <div className="chat-layout">
        <div className="card card-pad" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          <div className="row-between">
            <h3 className="card-title" style={{ margin: 0 }}>
              {t("گفت‌وگوها", "Conversations")}
            </h3>
            <Button variant="primary" size="sm" onClick={() => void newSession()}>
              <Plus size={15} />
              {t("جدید", "New")}
            </Button>
          </div>
          <input
            className="chat-search"
            value={sessionQuery}
            onChange={(event) => setSessionQuery(event.target.value)}
            placeholder={t("جست‌وجوی گفت‌وگوها…", "Search conversations…")}
            aria-label={t("جست‌وجوی گفت‌وگوها", "Search conversations")}
          />
          <div className="chat-session-list">
            {sessions.filter((session) => !sessionQuery.trim() || session.title.toLowerCase().includes(sessionQuery.trim().toLowerCase())).map((session) => (
              <div key={session.id} className="row" style={{ gap: 8, flexWrap: "nowrap" }}>
                <button
                  type="button"
                  className={`session-item ${activeSession?.id === session.id ? "active" : ""}`}
                  onClick={() => setActiveSessionId(session.id)}
                  style={{ flex: 1, minWidth: 0 }}
                >
                  <div className="chat-session-title" title={session.title}>{session.title}</div>
                  <div className="muted small">{(messagesBySession[session.id] ?? []).length} {t("پیام", "messages")}</div>
                </button>
                <IconButton title={t("حذف گفت‌وگو", "Delete conversation")} onClick={() => void deleteSession(session)}>
                  <Trash2 size={16} />
                </IconButton>
              </div>
            ))}
          </div>
          <div className="muted small" style={{ marginTop: "auto" }}>
            {t("کانتکست آزمایش فعلی به‌صورت خودکار برای دستیار ارسال می‌شود.", "The current experiment context is sent to the assistant automatically.")}
          </div>
        </div>

        <div className="card chat-panel">
          <div className="row-between" style={{ padding: "12px 16px", borderBottom: "1px solid var(--border)" }}>
            <div className="row chat-head-text" style={{ gap: 10 }}>
              <Bot size={20} style={{ flex: "none" }} />
              <div className="chat-head-text">
                <div className="chat-active-title" title={activeSession?.title}>{activeSession?.title ?? t("گفت‌وگو", "Conversation")}</div>
                <div className="muted small">
                  {labState
                    ? `${labState.acid_name} ${formatNumber(labState.added_ml, 2)} mL · pH ${formatNumber(labState.ph, 3)}`
                    : t("کانتکست آزمایش در دسترس نیست", "Experiment context unavailable")}
                </div>
              </div>
            </div>
            <Button variant="ghost" size="sm" onClick={() => void loadContext()}>
              <RefreshCw size={15} />
              {t("به‌روزرسانی کانتکست", "Refresh context")}
            </Button>
          </div>

          <div className="chat-messages" ref={scrollRef}>
            {messages.length === 0 ? (
              <div className="grid" style={{ alignContent: "center", height: "100%" }}>
                <EmptyState
                  title={t("سؤال خود را بپرسید", "Ask your question")}
                  hint={t("دستیار با توجه به اسید، باز، حجم و pH فعلی آزمایش پاسخ می‌دهد.", "The assistant answers using the current acid, base, volume and pH.")}
                />
                <div className="row" style={{ justifyContent: "center" }}>
                  {suggestions.map((text) => (
                    <Button key={text} variant="secondary" size="sm" onClick={() => void sendQuestion(text)}>
                      {text}
                    </Button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((message) => (
                <div key={message.id} className={`chat-row ${message.role}`}>
                  <div className="chat-bubble" style={message.error ? { borderColor: "var(--danger)" } : undefined}>
                    {message.role === "assistant" ? (
                      <MarkdownContent content={message.content} />
                    ) : (
                      <div style={{ whiteSpace: "pre-wrap" }}>{message.content}</div>
                    )}
                    <div className="chat-time row" style={{ justifyContent: "space-between" }}>
                      <span className="row" style={{ gap: 6 }}>
                        {message.role === "user" ? <User size={13} /> : <Bot size={13} />}
                        {message.time}
                      </span>
                      {message.role === "assistant" ? (
                        <span className="row" style={{ gap: 6 }}>
                          <Button variant="ghost" size="sm" onClick={() => void copyMessage(message.content)}>
                            <Copy size={13} />
                            {t("کپی", "Copy")}
                          </Button>
                          {message.error ? (
                            <Button variant="ghost" size="sm" onClick={() => retry(message.id)}>
                              <RotateCcw size={13} />
                              {t("تلاش دوباره", "Retry")}
                            </Button>
                          ) : null}
                        </span>
                      ) : null}
                    </div>
                  </div>
                </div>
              ))
            )}
            {thinking ? (
              <div className="chat-row assistant">
                <div className="chat-bubble">
                  <span className="row" style={{ gap: 5 }}>
                    <span className="typing-dot" />
                    <span className="typing-dot" />
                    <span className="typing-dot" />
                    <span className="muted small" style={{ marginInlineStart: 8 }}>
                      {t("در حال تهیه پاسخ...", "Preparing response...")}
                    </span>
                  </span>
                </div>
              </div>
            ) : null}
          </div>

          <form
            className="chat-input-bar"
            onSubmit={(event) => {
              event.preventDefault();
              void sendQuestion(input);
              setInput("");
            }}
          >
            <Textarea
              value={input}
              onChange={(event) => setInput(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey) {
                  event.preventDefault();
                  if (!thinking && input.trim()) {
                    void sendQuestion(input);
                    setInput("");
                  }
                }
              }}
              placeholder={lang === "fa" ? "سؤال شیمی خود را بنویسید..." : "Ask a chemistry question..."}
              rows={2}
              aria-label={t("متن پیام", "Message text")}
            />
            <Button variant="primary" type="submit" disabled={thinking || !input.trim()}>
              <Send size={17} />
              {t("ارسال", "Send")}
            </Button>
          </form>
        </div>
      </div>
    </div>
  );
}
