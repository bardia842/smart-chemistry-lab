import { ArrowUp, Atom, Bot, Calculator, Check, Copy, Download, FlaskConical, MoreHorizontal, Pencil, Play, Plus, RefreshCw, RotateCcw, Square, TestTubes, Trash2, TrendingUp, User } from "lucide-react";
import { Children, useCallback, useEffect, useMemo, useRef, useState, type ComponentPropsWithoutRef, type ReactElement, type ReactNode } from "react";
import * as echarts from "echarts";
import { createPortal } from "react-dom";
import ReactMarkdown from "react-markdown";
import rehypeKatex from "rehype-katex";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import { Badge, Button, Textarea } from "../components/ui";
import { engineCall, engineCallStream } from "../services/engine";
import { cleanAssistantMarkdown } from "../utils/markdown-cleanup";
import { useApp } from "../store/app-store";
import type { ChatMessage, LabState, MaterialRecord } from "../types";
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
  const onlyChild = Children.toArray(children)[0] as ReactElement<{ className?: string }> | undefined;
  if (onlyChild && typeof onlyChild === "object" && String(onlyChild.props?.className ?? "").includes("language-scl-actions")) {
    return <>{children}</>;
  }
  const lang = /language-([A-Za-z0-9_-]+)/.exec(String(onlyChild?.props?.className ?? ""))?.[1] ?? "";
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
      {lang ? <span className="md-lang-chip">{lang}</span> : null}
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

interface SclAction {
  type: string;
  [key: string]: unknown;
}

async function findOrCreateMaterial(spec: { name?: unknown; formula?: unknown }, isAcid: boolean): Promise<number | null> {
  const name = typeof spec.name === "string" ? spec.name.trim() : "";
  const formula = typeof spec.formula === "string" ? spec.formula.trim() : "";
  const list = (await engineCall<{ materials: MaterialRecord[] }>("materials.list")).materials;
  const found =
    list.find((m) => name && m.name.trim().toLowerCase() === name.toLowerCase()) ??
    list.find((m) => formula && (m.formula || "").trim().toLowerCase() === formula.toLowerCase());
  if (found) return found.id;
  await engineCall("materials.importRows", {
    rows: [{ name: name || (isAcid ? "Acid" : "Base"), formula, category: "other", source: "ai-assistant", is_acid: isAcid, is_base: !isAcid }],
  });
  const relist = (await engineCall<{ materials: MaterialRecord[] }>("materials.list")).materials;
  return relist.find((m) => name && m.name.trim().toLowerCase() === name.toLowerCase())?.id ?? null;
}

function ActionChart({ action }: { action: SclAction }) {
  const ref = useRef<HTMLDivElement | null>(null);
  const { resolvedTheme } = useApp();
  useEffect(() => {
    if (!ref.current) return;
    const chart = echarts.init(ref.current, resolvedTheme === "dark" ? "dark" : undefined);
    const points = (Array.isArray(action.points) ? action.points : []) as [number, number][];
    const eq = typeof action.equivalence_ml === "number" ? action.equivalence_ml : null;
    chart.setOption({
      tooltip: { trigger: "axis" },
      grid: { left: 46, right: 16, top: 22, bottom: 30 },
      xAxis: { type: "value", name: String(action.x_label || ""), nameLocation: "middle", nameGap: 24 },
      yAxis: { type: "value", name: String(action.y_label || "pH") },
      series: [
        {
          type: "line",
          data: points,
          showSymbol: false,
          smooth: 0.15,
          lineStyle: { width: 2.5, color: "#2dd4bf" },
          itemStyle: { color: "#2dd4bf" },
          ...(eq !== null
            ? { markLine: { silent: true, data: [{ xAxis: eq }], lineStyle: { color: "#f59e0b", type: "dashed" as const }, label: { formatter: "هم‌ارزی" } } }
            : {}),
        },
      ],
    });
    const onResize = () => chart.resize();
    window.addEventListener("resize", onResize);
    return () => {
      window.removeEventListener("resize", onResize);
      chart.dispose();
    };
  }, [action, resolvedTheme]);
  return <div className="scl-action-chart" ref={ref} />;
}

function PredictPhCard({ action }: { action: SclAction }) {
  const { t } = useApp();
  const [ph, setPh] = useState<number | null>(typeof action.ph_after === "number" ? action.ph_after : null);
  const [busy, setBusy] = useState(false);
  const compute = async (): Promise<void> => {
    setBusy(true);
    try {
      let vol = typeof action.volume_after_ml === "number" ? action.volume_after_ml : null;
      if (vol === null) {
        const st = await engineCall<{ state: LabState }>("lab.state");
        vol = Number(st.state.added_ml ?? 0) + Number(action.extra_ml ?? 0);
      }
      const r = await engineCall<{ ph: number }>("lab.phAt", { volume_ml: vol });
      setPh(r.ph);
    } catch {
      setPh(null);
    } finally {
      setBusy(false);
    }
  };
  const extra = typeof action.extra_ml === "number" ? action.extra_ml : null;
  const after = typeof action.volume_after_ml === "number" ? action.volume_after_ml : null;
  return (
    <div className="scl-action-card">
      <div className="scl-action-icon">
        <Calculator size={18} />
      </div>
      <div className="scl-action-body">
        <div className="scl-action-title">{t("پیش‌بینی دقیق pH با موتور شیمی", "Exact pH prediction by chemistry engine")}</div>
        <div className="scl-action-desc">
          {[extra !== null ? `+${extra} mL` : "", after !== null ? `→ ${after} mL` : ""].filter(Boolean).join(" ")}
        </div>
        {ph !== null ? (
          <div style={{ fontSize: 20, fontWeight: 800, color: "var(--accent-strong)" }}>pH = {ph.toFixed(3)}</div>
        ) : null}
      </div>
      {ph === null ? (
        <Button variant="primary" size="sm" disabled={busy} onClick={() => void compute()}>
          {busy ? t("در حال محاسبه…", "Computing…") : t("محاسبه با موتور", "Compute with engine")}
        </Button>
      ) : (
        <Badge>{t("عدد دقیق موتور", "Exact engine value")}</Badge>
      )}
    </div>
  );
}

function SclActionCard({ action, onAction }: { action: SclAction; onAction: (a: SclAction) => Promise<boolean> }) {
  const { t } = useApp();
  const [state, setState] = useState<"idle" | "busy" | "done" | "error">("idle");
  if (action.type === "chart") {
    return (
      <div className="scl-action-chart-card">
        <div className="scl-action-title row" style={{ gap: 8 }}>
          <TrendingUp size={16} /> {String(action.title || t("نمودار", "Chart"))}
        </div>
        <ActionChart action={action} />
      </div>
    );
  }
  if (action.type === "predict_ph") {
    return <PredictPhCard action={action} />;
  }
  const acidName = String(((action.acid ?? {}) as { name?: unknown }).name ?? "");
  const baseName = String(((action.base ?? {}) as { name?: unknown }).name ?? "");
  const meta: Record<string, { icon: ReactNode; title: string; desc: string; button: string }> = {
    add_material: {
      icon: <TestTubes size={18} />,
      title: String(action.name || t("ماده جدید", "New material")),
      desc: [typeof action.formula === "string" ? action.formula : "", typeof action.cid === "number" ? `PubChem CID ${action.cid}` : ""].filter(Boolean).join(" · "),
      button: t("افزودن به مواد ذخیره‌شده", "Add to saved chemicals"),
    },
    setup_experiment: {
      icon: <FlaskConical size={18} />,
      title: t("آزمایش آماده اعمال", "Experiment ready to apply"),
      desc: [acidName, baseName].filter(Boolean).join(" + "),
      button: t("اعمال در آزمایشگاه مجازی", "Apply in virtual lab"),
    },
    open_molecule: {
      icon: <Atom size={18} />,
      title: String(action.name || action.formula || t("مولکول", "Molecule")),
      desc: typeof action.cid === "number" ? `PubChem CID ${action.cid}` : "",
      button: t("نمایش در نمایشگر مولکولی", "Show in molecule viewer"),
    },
    add_titrant: {
      icon: <Play size={18} />,
      title: t("افزودن واقعی باز به آزمایش", "Add titrant to the experiment for real"),
      desc: [
        typeof action.volume_ml === "number" ? `+${action.volume_ml} mL` : "",
        typeof action.ph_after === "number"
          ? t(`pH پس از افزودن: ${Number(action.ph_after).toFixed(3)}`, `pH after adding: ${Number(action.ph_after).toFixed(3)}`)
          : "",
      ].filter(Boolean).join(" · "),
      button: t("اجرا در آزمایشگاه مجازی", "Run in virtual lab"),
    },
    export_report: {
      icon: <Download size={18} />,
      title: t("گزارش گفتگو و آزمایش", "Conversation & experiment report"),
      desc: t("فایل Markdown قابل دانلود", "Downloadable Markdown file"),
      button: t("دانلود گزارش", "Download report"),
    },
    open_page: {
      icon: <Play size={18} />,
      title: t("باز کردن صفحه", "Open page"),
      desc: String(action.page || ""),
      button: t("باز کردن", "Open"),
    },
  };
  const item = meta[action.type];
  if (!item) return null;
  const run = async (): Promise<void> => {
    setState("busy");
    const ok = await onAction(action);
    setState(ok ? "done" : "error");
  };
  return (
    <div className="scl-action-card">
      <div className="scl-action-icon">{item.icon}</div>
      <div className="scl-action-body">
        <div className="scl-action-title">{item.title}</div>
        {item.desc ? <div className="scl-action-desc">{item.desc}</div> : null}
      </div>
      <Button variant={state === "done" ? "secondary" : "primary"} size="sm" disabled={state === "busy" || state === "done"} onClick={() => void run()}>
        {state === "done" ? (
          <>
            <Check size={14} /> {t("انجام شد", "Done")}
          </>
        ) : (
          item.button
        )}
      </Button>
    </div>
  );
}

function SclActions({ raw, onAction }: { raw: string; onAction: (a: SclAction) => Promise<boolean> }) {
  let parsed: unknown = null;
  try {
    parsed = JSON.parse(raw);
  } catch {
    return null;
  }
  const list = (Array.isArray(parsed) ? parsed : [parsed]).filter(
    (a): a is SclAction => Boolean(a) && typeof a === "object" && typeof (a as SclAction).type === "string",
  );
  if (!list.length) return null;
  return (
    <div className="scl-actions">
      {list.map((action, index) => (
        <SclActionCard key={`${action.type}-${index}`} action={action} onAction={onAction} />
      ))}
    </div>
  );
}

function RateLimitNotice({ onRetryNow }: { onRetryNow: () => void }) {
  const { t, lang } = useApp();
  const [seconds, setSeconds] = useState(30);
  const firedRef = useRef(false);
  useEffect(() => {
    if (seconds <= 0) {
      if (!firedRef.current) {
        firedRef.current = true;
        onRetryNow();
      }
      return;
    }
    const id = window.setTimeout(() => setSeconds((s) => s - 1), 1000);
    return () => window.clearTimeout(id);
  }, [seconds, onRetryNow]);
  return (
    <div className="rate-limit-note">
      <RefreshCw size={14} />
      <span>
        {lang === "fa"
          ? `تلاش مجدد خودکار تا ${seconds} ثانیه دیگر (حافظه گفتگو حفظ شده است)`
          : `Auto-retry in ${seconds}s (conversation memory is preserved)`}
      </span>
      <Button variant="secondary" size="sm" onClick={() => { firedRef.current = true; onRetryNow(); }}>
        {t("همین حالا تلاش کن", "Retry now")}
      </Button>
    </div>
  );
}

function MarkdownContent({ content, onAction }: { content: string; onAction?: (action: SclAction) => Promise<boolean> }) {
  const handleAction = onAction ?? (async () => false);
  return (
    <ReactMarkdown
      remarkPlugins={[remarkGfm, remarkMath]}
      rehypePlugins={[rehypeKatex]}
      components={{
        pre: MarkdownPre,
        code({ className, children, ...props }: ComponentPropsWithoutRef<"code"> & { children?: ReactNode }) {
          if (className?.includes("language-scl-actions")) {
            return <SclActions raw={String(children ?? "")} onAction={handleAction} />;
          }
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
      {cleanAssistantMarkdown(content)}
    </ReactMarkdown>
  );
}

export function AssistantPage() {
  const { t, pushToast, lang, setPage, page, setMoleculeCid } = useApp();
  const [sessions, setSessions] = useState<ChatSession[]>(() => readStorage<ChatSession[]>(SESSIONS_KEY, []));
  const [activeSessionId, setActiveSessionId] = useState<string>("");
  const [messagesBySession, setMessagesBySession] = useState<Record<string, ChatMessage[]>>(() =>
    readStorage<Record<string, ChatMessage[]>>(MESSAGES_KEY, {}),
  );
  const [input, setInput] = useState("");
  const [sessionQuery, setSessionQuery] = useState("");
  const [plusOpen, setPlusOpen] = useState(false);
  const [menuSessionId, setMenuSessionId] = useState("");
  const [menuPos, setMenuPos] = useState<{ top: number; left: number } | null>(null);
  const [renamingId, setRenamingId] = useState("");
  const [renameText, setRenameText] = useState("");
  const [ctxMenu, setCtxMenu] = useState<{ x: number; y: number; text: string } | null>(null);
  const [thinking, setThinking] = useState(false);
  const [liveActive, setLiveActive] = useState(false);
  const [liveText, setLiveText] = useState("");
  const targetRef = useRef("");
  const shownRef = useRef(0);
  const runRef = useRef(0);
  const stickRef = useRef(true);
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
    if (el && stickRef.current) el.scrollTop = el.scrollHeight;
  }, [messages, thinking, activeSessionId]);

  useEffect(() => {
    if (!liveActive) return;
    let raf = 0;
    const tick = () => {
      const target = targetRef.current;
      if (shownRef.current < target.length) {
        const step = Math.max(2, Math.ceil((target.length - shownRef.current) * 0.2));
        shownRef.current = Math.min(target.length, shownRef.current + step);
        setLiveText(target.slice(0, shownRef.current));
        const el = scrollRef.current;
        if (el && stickRef.current) el.scrollTop = el.scrollHeight;
      }
      raf = window.requestAnimationFrame(tick);
    };
    raf = window.requestAnimationFrame(tick);
    return () => window.cancelAnimationFrame(raf);
  }, [liveActive]);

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

  // Kept mounted: refresh the experiment context chip when returning here.
  useEffect(() => {
    if (page === "assistant") void loadContext();
  }, [page, loadContext]);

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
      if (!question || !activeSession || thinking || liveActive) return;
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
      const runId = (runRef.current += 1);
      targetRef.current = "";
      shownRef.current = 0;
      setLiveText("");
      setThinking(true);
      setLiveActive(true);
      stickRef.current = true;
      let accumulated = "";
      try {
        const data = await engineCallStream<{
          markdown?: string;
          raw_text?: string;
          ok?: boolean;
          error?: string | null;
          error_code?: string | null;
          guest_reset?: boolean;
        }>("ai.ask", { question }, (delta) => {
          if (runRef.current !== runId) return;
          accumulated += delta;
          targetRef.current = accumulated;
          setThinking(false);
        });
        if (runRef.current !== runId) return;
        if (data.guest_reset) {
          pushToast(t("سشن دستیار مهمان ریست شد؛ حافظه گفتگو حفظ شده است", "Guest assistant session was reset; conversation memory is preserved"));
        }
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
          errorCode: data.error_code || (typeof data.error === "string" && data.error.startsWith("RATE_LIMITED") ? "RATE_LIMITED" : undefined),
        });
      } catch (err) {
        if (runRef.current !== runId) return;
        appendMessage(sessionId, {
          id: `m-${Date.now()}-e`,
          role: "assistant",
          content: `${t("پاسخ دستیار دریافت نشد", "Assistant response failed")}: ${err instanceof Error ? err.message : String(err)}`,
          time: nowTime(),
          error: true,
        });
      } finally {
        if (runRef.current === runId) {
          setThinking(false);
          setLiveActive(false);
          targetRef.current = "";
          shownRef.current = 0;
          setLiveText("");
          void loadContext();
        }
      }
    },
    [activeSession, appendMessage, liveActive, loadContext, pushToast, thinking, t],
  );

  const stopStream = useCallback(() => {
    runRef.current += 1;
    const partial = targetRef.current.trim();
    if (partial && activeSession) {
      appendMessage(activeSession.id, {
        id: `m-${Date.now()}-s`,
        role: "assistant",
        content: `${partial}\n\n_${t("تولید پاسخ توسط کاربر متوقف شد.", "Response stopped by user.")}_`,
        time: nowTime(),
      });
    }
    setThinking(false);
    setLiveActive(false);
    targetRef.current = "";
    shownRef.current = 0;
    setLiveText("");
  }, [activeSession, appendMessage, t]);

  const handleAction = useCallback(
    async (action: SclAction): Promise<boolean> => {
      try {
        if (action.type === "add_material") {
          const row: Record<string, unknown> = {
            name: String(action.name || "ماده"),
            formula: String(action.formula || ""),
            category: String(action.category || "other"),
            source: String(action.source || "ai-assistant"),
            is_acid: Boolean(action.is_acid),
            is_base: Boolean(action.is_base),
          };
          if (typeof action.smiles === "string" && action.smiles) row.smiles = action.smiles;
          if (typeof action.molar_mass === "number") row.molar_mass = action.molar_mass;
          await engineCall("materials.importRows", { rows: [row] });
          pushToast(t("به مواد ذخیره‌شده اضافه شد", "Added to saved chemicals"));
          return true;
        }
        if (action.type === "open_molecule") {
          const cid = Number(action.cid);
          if (!cid) return false;
          window.localStorage.setItem(
            "scl-active-molecule",
            JSON.stringify({
              cid,
              title: typeof action.name === "string" ? action.name : "",
              formula: typeof action.formula === "string" ? action.formula : "",
              molar_mass: typeof action.molar_mass === "number" ? action.molar_mass : null,
            }),
          );
          setMoleculeCid(String(cid));
          setPage("molecule");
          return true;
        }
        if (action.type === "setup_experiment") {
          const acid = (action.acid ?? {}) as { name?: unknown; formula?: unknown; concentration?: unknown; volume_ml?: unknown };
          const base = (action.base ?? {}) as { name?: unknown; formula?: unknown; concentration?: unknown };
          const acidId = await findOrCreateMaterial(acid, true);
          const baseId = await findOrCreateMaterial(base, false);
          if (acidId === null || baseId === null) {
            pushToast(t("یافتن مواد آزمایش ناموفق بود", "Could not resolve experiment materials"), undefined, "error");
            return false;
          }
          window.localStorage.setItem(
            "scl-lab-preset",
            JSON.stringify({
              acidId,
              baseId,
              acidConc: typeof acid.concentration === "number" ? acid.concentration : 0.1,
              acidVol: typeof acid.volume_ml === "number" ? acid.volume_ml : 25,
              baseConc: typeof base.concentration === "number" ? base.concentration : 0.1,
              indicator: typeof action.indicator === "string" ? action.indicator : "universal",
            }),
          );
          setPage("lab");
          return true;
        }
        if (action.type === "add_titrant") {
          const acid = (action.acid ?? {}) as { name?: unknown; formula?: unknown; concentration?: unknown; volume_ml?: unknown };
          const base = (action.base ?? {}) as { name?: unknown; formula?: unknown; concentration?: unknown };
          const target = typeof action.target_volume_ml === "number" ? action.target_volume_ml : null;
          if (target !== null && typeof acid.name === "string" && acid.name && typeof base.name === "string" && base.name) {
            const acidId = await findOrCreateMaterial(acid, true);
            const baseId = await findOrCreateMaterial(base, false);
            if (acidId === null || baseId === null) {
              pushToast(t("یافتن مواد آزمایش ناموفق بود", "Could not resolve experiment materials"), undefined, "error");
              return false;
            }
            window.localStorage.setItem(
              "scl-lab-preset",
              JSON.stringify({
                acidId,
                baseId,
                acidConc: typeof acid.concentration === "number" ? acid.concentration : 0.1,
                acidVol: typeof acid.volume_ml === "number" ? acid.volume_ml : 25,
                baseConc: typeof base.concentration === "number" ? base.concentration : 0.1,
                indicator: typeof action.indicator === "string" ? action.indicator : "universal",
                addBaseMl: target,
              }),
            );
            setPage("lab");
            return true;
          }
          const vol = Number(action.volume_ml ?? 0);
          if (!vol) return false;
          await engineCall("lab.addBase", { volume_ml: vol });
          pushToast(t("باز به آزمایش افزوده شد", "Titrant added to experiment"));
          setPage("lab");
          return true;
        }
        if (action.type === "open_page") {
          const allowed = ["lab", "materials", "molecule", "pubchem", "history", "reports", "settings", "dashboard"] as const;
          const page = String(action.page || "");
          if ((allowed as readonly string[]).includes(page)) {
            setPage(page as (typeof allowed)[number]);
            return true;
          }
          return false;
        }
        if (action.type === "export_report") {
          const lines: string[] = [
            "# Smart Chemistry Lab — گزارش دستیار و آزمایش",
            "",
            `تاریخ: ${new Date().toISOString()}`,
            "",
          ];
          try {
            const data = await engineCall<{ state: LabState }>("lab.state");
            const s = data.state;
            lines.push(
              "## آزمایش فعلی",
              "",
              `- اسید: ${s.acid_name} | باز: ${s.base_name}`,
              `- حجم باز افزوده‌شده: ${s.added_ml} mL`,
              `- pH فعلی موتور: ${s.ph.toFixed(3)}`,
              `- حجم هم‌ارزی: ${s.equivalence_ml.toFixed(3)} mL`,
              "",
            );
          } catch {
            /* lab state is optional in the report */
          }
          const msgs = activeSession ? (messagesBySession[activeSession.id] ?? []) : [];
          lines.push("## گفتگو", "");
          for (const m of msgs) {
            const clean = m.content.replace(/```scl-actions[\s\S]*?```/g, "").trim();
            lines.push(`### ${m.role === "user" ? "کاربر" : "دستیار"} · ${m.time}`, "", clean, "");
          }
          const blob = new Blob([lines.join("\n")], { type: "text/markdown;charset=utf-8" });
          const url = URL.createObjectURL(blob);
          const a = document.createElement("a");
          a.href = url;
          a.download = `chemistry-report-${new Date().toISOString().slice(0, 10)}.md`;
          document.body.appendChild(a);
          a.click();
          a.remove();
          URL.revokeObjectURL(url);
          pushToast(t("گزارش دانلود شد", "Report downloaded"));
          return true;
        }
        if (action.type === "predict_ph") return true;
        if (action.type === "chart") return true;
        return false;
      } catch (err) {
        pushToast(t("انجام اکشن ناموفق بود", "Action failed"), err instanceof Error ? err.message : String(err), "error");
        return false;
      }
    },
    [activeSession, messagesBySession, pushToast, setPage, t],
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

  const saveSessionTitle = (sessionId: string): void => {
    const title = renameText.trim();
    if (title) {
      setSessions((prev) => prev.map((s) => (s.id === sessionId ? { ...s, title } : s)));
    }
    setRenamingId("");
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

  const visibleSessions = sessions.filter(
    (session) => !sessionQuery.trim() || session.title.toLowerCase().includes(sessionQuery.trim().toLowerCase()),
  );
  const sessionGroup = (session: ChatSession): "today" | "prev" => {
    try {
      return new Date(session.createdAt).toDateString() === new Date().toDateString() ? "today" : "prev";
    } catch {
      return "prev";
    }
  };

  const menuSession = sessions.find((s) => s.id === menuSessionId);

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

      <div className="chat-layout chat-claude">
        <div className="card card-pad chat-claude-sidebar" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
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
            {visibleSessions.map((session, sessionIndex) => {
              const group = sessionGroup(session);
              const showGroup = sessionIndex === 0 || sessionGroup(visibleSessions[sessionIndex - 1]) !== group;
              return (
              <div key={session.id}>
                {showGroup ? (
                  <div className="chat-group-label">{group === "today" ? t("امروز", "Today") : t("قبلی‌ها", "Earlier")}</div>
                ) : null}
              <div className="chat-session-row">
                {renamingId === session.id ? (
                  <form
                    className="chat-rename-form"
                    onSubmit={(event) => {
                      event.preventDefault();
                      saveSessionTitle(session.id);
                    }}
                  >
                    <input
                      className="chat-rename-input"
                      autoFocus
                      value={renameText}
                      onChange={(event) => setRenameText(event.target.value)}
                      onKeyDown={(event) => {
                        if (event.key === "Escape") setRenamingId("");
                      }}
                      aria-label={t("نام جدید گفت‌وگو", "New conversation title")}
                    />
                  </form>
                ) : (
                  <button
                    type="button"
                    className={`session-item ${activeSession?.id === session.id ? "active" : ""}`}
                    onClick={() => {
                      setActiveSessionId(session.id);
                      setMenuSessionId("");
                      setMenuPos(null);
                    }}
                  >
                    <div className="chat-session-title" title={session.title}>{session.title}</div>
                    <div className="muted small">{(messagesBySession[session.id] ?? []).length} {t("پیام", "messages")}</div>
                  </button>
                )}
                <div className="chat-session-menu-wrap">
                  <button
                    type="button"
                    className="chat-session-menu-btn"
                    aria-label={t("گزینه‌های گفت‌وگو", "Conversation options")}
                    aria-haspopup="menu"
                    aria-expanded={menuSessionId === session.id}
                    onClick={(event) => {
                      if (menuSessionId === session.id) {
                        setMenuSessionId("");
                        setMenuPos(null);
                        return;
                      }
                      const rect = event.currentTarget.getBoundingClientRect();
                      setMenuPos({
                        top: rect.bottom + 6,
                        left: Math.max(8, Math.min(rect.right - 178, window.innerWidth - 190)),
                      });
                      setMenuSessionId(session.id);
                    }}
                  >
                    <MoreHorizontal size={17} />
                  </button>
                </div>
              </div>
              </div>
              );
            })}
          </div>
          <div className="muted small" style={{ marginTop: "auto" }}>
            {t("کانتکست آزمایش فعلی به‌صورت خودکار برای دستیار ارسال می‌شود.", "The current experiment context is sent to the assistant automatically.")}
          </div>
        </div>

        {menuSession && menuPos
          ? createPortal(
              <>
                <button
                  type="button"
                  className="chat-session-menu-backdrop"
                  aria-hidden="true"
                  tabIndex={-1}
                  onClick={() => {
                    setMenuSessionId("");
                    setMenuPos(null);
                  }}
                />
                <div className="chat-session-menu" role="menu" style={{ top: menuPos.top, left: menuPos.left }}>
                  <button
                    type="button"
                    onClick={() => {
                      setRenamingId(menuSession.id);
                      setRenameText(menuSession.title);
                      setMenuSessionId("");
                      setMenuPos(null);
                    }}
                  >
                    <Pencil size={14} />
                    {t("تغییر نام", "Rename")}
                  </button>
                  <button
                    type="button"
                    className="danger"
                    onClick={() => {
                      setMenuSessionId("");
                      setMenuPos(null);
                      void deleteSession(menuSession);
                    }}
                  >
                    <Trash2 size={14} />
                    {t("حذف گفت‌وگو", "Delete conversation")}
                  </button>
                </div>
              </>,
              document.body,
            )
          : null}

        <div className="card chat-panel chat-claude-panel">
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

          <div
            className="chat-messages"
            ref={scrollRef}
            onScroll={(event) => {
              const el = event.currentTarget;
              stickRef.current = el.scrollHeight - el.scrollTop - el.clientHeight < 140;
            }}
          >
            {messages.length === 0 ? (
              <div className="chat-empty">
                <div className="chat-greeting">{t("امروز چه آزمایشی انجام می‌دهیم؟", "What experiment are we running today?")}</div>
                <p className="chat-empty-hint">
                  {t("دستیار با توجه به اسید، باز، حجم و pH فعلی آزمایش پاسخ می‌دهد؛ اعداد دقیق همیشه از موتور شیمی داخلی می‌آیند.", "The assistant answers using the current acid, base, volume and pH; exact numbers always come from the internal chemistry engine.")}
                </p>
                <div className="chat-suggestions">
                  {suggestions.map((text) => (
                    <button key={text} type="button" className="chat-suggestion-row" onClick={() => void sendQuestion(text)}>
                      <FlaskConical size={15} />
                      <span>{text}</span>
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((message) => (
                <div
                  key={message.id}
                  className={`chat-row ${message.role}`}
                  onContextMenu={(event) => {
                    event.preventDefault();
                    setCtxMenu({ x: event.clientX, y: event.clientY, text: message.content });
                  }}
                >
                  <div className="chat-bubble" style={message.error ? { borderColor: "var(--danger)" } : undefined}>
                    {message.role === "assistant" ? (
                      <MarkdownContent content={message.content} onAction={handleAction} />
                    ) : (
                      <div style={{ whiteSpace: "pre-wrap" }}>{message.content}</div>
                    )}
                    {message.errorCode === "RATE_LIMITED" ? (
                      <RateLimitNotice onRetryNow={() => retry(message.id)} />
                    ) : null}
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
            {liveActive ? (
              <div className="chat-row assistant">
                <div className="chat-bubble streaming">
                  {liveText.trim() ? (
                    <>
                      <MarkdownContent content={liveText.replace(/```scl-actions[\s\S]*$/, "")} onAction={handleAction} />
                      <span className="stream-caret" aria-hidden="true" />
                    </>
                  ) : (
                    <span className="row" style={{ gap: 5 }}>
                      <span className="typing-dot" />
                      <span className="typing-dot" />
                      <span className="typing-dot" />
                      <span className="muted small" style={{ marginInlineStart: 8 }}>
                        {t("در حال تهیه پاسخ...", "Preparing response...")}
                      </span>
                    </span>
                  )}
                </div>
              </div>
            ) : null}
          </div>

          {ctxMenu ? (
            <>
              <div
                className="ctx-backdrop"
                onClick={() => setCtxMenu(null)}
                onContextMenu={(event) => {
                  event.preventDefault();
                  setCtxMenu(null);
                }}
              />
              <div
                className="ctx-menu"
                role="menu"
                style={{
                  left: Math.min(ctxMenu.x, window.innerWidth - 210),
                  top: Math.min(ctxMenu.y, window.innerHeight - 130),
                }}
              >
                <button
                  type="button"
                  role="menuitem"
                  onClick={async () => {
                    try {
                      await navigator.clipboard.writeText(ctxMenu.text);
                      pushToast(t("متن پیام کپی شد", "Message copied"));
                    } catch {
                      /* clipboard unavailable */
                    }
                    setCtxMenu(null);
                  }}
                >
                  {t("کپی متن پیام", "Copy message")}
                </button>
                <button
                  type="button"
                  role="menuitem"
                  onClick={async () => {
                    try {
                      await navigator.clipboard.writeText(
                        ctxMenu.text.replace(/```scl-actions[\s\S]*?```/g, "").trim(),
                      );
                      pushToast(t("کپی شد (بدون اکشن‌ها)", "Copied (without actions)"));
                    } catch {
                      /* clipboard unavailable */
                    }
                    setCtxMenu(null);
                  }}
                >
                  {t("کپی بدون اکشن‌ها", "Copy without actions")}
                </button>
              </div>
            </>
          ) : null}

          <form
            className="chat-input-bar chat-claude-composer"
            onSubmit={(event) => {
              event.preventDefault();
              void sendQuestion(input);
              setInput("");
            }}
          >
            <div className="chat-plus-wrap">
              <button
                type="button"
                className="chat-plus-btn"
                aria-label={t("پرسش‌های آماده", "Quick prompts")}
                aria-haspopup="menu"
                aria-expanded={plusOpen}
                onClick={() => setPlusOpen((open) => !open)}
              >
                <Plus size={17} />
              </button>
              {plusOpen ? (
                <div className="chat-plus-menu" role="menu">
                  <button type="button" onClick={() => { setPlusOpen(false); void sendQuestion(t("منحنی تیتراسیون فعلی، نقطه هم‌ارزی و pH تازه را توضیح بده", "Explain the current titration curve, the equivalence point and the latest pH")); }}>
                    <FlaskConical size={15} />
                    {t("تحلیل منحنی فعلی آزمایش", "Analyze current experiment curve")}
                  </button>
                  <button type="button" onClick={() => { setPlusOpen(false); void sendQuestion(t("چرا pH فعلی آزمایش این مقدار است؟", "Why is the current pH this value?")); }}>
                    <FlaskConical size={15} />
                    {t("چرا pH این مقدار است؟", "Why is the pH this value?")}
                  </button>
                  <button type="button" onClick={() => { setPlusOpen(false); void sendQuestion(t("اگر ۲ میلی‌لیتر باز بیشتر اضافه کنم pH چقدر می‌شود؟", "If I add 2 mL more base, what will the pH be?")); }}>
                    <FlaskConical size={15} />
                    {t("اگر ۲ میلی‌لیتر باز بیشتر اضافه کنم؟", "If I add 2 mL more base?")}
                  </button>
                </div>
              ) : null}
            </div>
            <Textarea
              value={input}
              onChange={(event) => setInput(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey) {
                  event.preventDefault();
                  if (!thinking && !liveActive && input.trim()) {
                    void sendQuestion(input);
                    setInput("");
                  }
                }
              }}
              placeholder={lang === "fa" ? "سؤال شیمی خود را بنویسید..." : "Ask a chemistry question..."}
              rows={2}
              aria-label={t("متن پیام", "Message text")}
            />
            {liveActive ? (
              <button
                type="button"
                className="chat-send-claude stop"
                onClick={stopStream}
                aria-label={t("توقف تولید", "Stop generating")}
                title={t("توقف", "Stop")}
              >
                <Square size={15} />
              </button>
            ) : (
              <button
                type="submit"
                className="chat-send-claude"
                disabled={thinking || !input.trim()}
                aria-label={t("ارسال پیام", "Send message")}
                title={t("ارسال", "Send")}
              >
                <ArrowUp size={17} />
              </button>
            )}
          </form>
        </div>
      </div>
    </div>
  );
}
