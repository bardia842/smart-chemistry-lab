import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import type { AppSettings, Lang, PageKey, ResolvedTheme, ToastItem } from "../types";

const SETTINGS_KEY = "scl-settings-v2";

const defaultSettings: AppSettings = {
  lang: "fa",
  theme: "dark",
  aiMode: "engine",
  aiUrl: "https://api.openai.com/v1/chat/completions",
  aiModel: "gpt-4o-mini",
  aiKey: "",
  pubchemBase: "https://pubchem.ncbi.nlm.nih.gov/rest/pug",
};

function loadSettings(): AppSettings {
  try {
    const raw = window.localStorage.getItem(SETTINGS_KEY);
    if (raw) return { ...defaultSettings, ...(JSON.parse(raw) as Partial<AppSettings>) };
  } catch {
    return defaultSettings;
  }
  return defaultSettings;
}

interface AppStoreValue {
  page: PageKey;
  setPage: (page: PageKey) => void;
  settings: AppSettings;
  updateSettings: (patch: Partial<AppSettings>) => void;
  lang: Lang;
  resolvedTheme: ResolvedTheme;
  t: (fa: string, en: string) => string;
  toasts: ToastItem[];
  pushToast: (title: string, message?: string, kind?: ToastItem["kind"]) => void;
  dismissToast: (id: number) => void;
  labRefreshKey: number;
  bumpLabRefresh: () => void;
  moleculeCid: string | null;
  setMoleculeCid: (cid: string | null) => void;
}

const AppStoreContext = createContext<AppStoreValue | null>(null);

export function AppProvider({ children }: { children: ReactNode }) {
  const [page, setPage] = useState<PageKey>("dashboard");
  const [settings, setSettings] = useState<AppSettings>(loadSettings);
  const [toasts, setToasts] = useState<ToastItem[]>([]);
  const [labRefreshKey, setLabRefreshKey] = useState(0);
  const [moleculeCid, setMoleculeCid] = useState<string | null>(null);
  const toastId = useRef(1);

  const resolvedTheme: ResolvedTheme = useMemo(() => {
    if (settings.theme === "system") {
      return window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
    }
    return settings.theme;
  }, [settings.theme]);

  useEffect(() => {
    try {
      window.localStorage.setItem(SETTINGS_KEY, JSON.stringify(settings));
    } catch {
      return;
    }
  }, [settings]);

  useEffect(() => {
    document.documentElement.lang = settings.lang;
    document.documentElement.dir = settings.lang === "fa" ? "rtl" : "ltr";
    document.documentElement.dataset.theme = resolvedTheme;
    document.documentElement.dataset.lang = settings.lang;
  }, [settings.lang, resolvedTheme]);

  useEffect(() => {
    if (settings.theme !== "system") return;
    const media = window.matchMedia("(prefers-color-scheme: light)");
    const handler = (): void => {
      document.documentElement.dataset.theme = media.matches ? "light" : "dark";
    };
    media.addEventListener("change", handler);
    return () => media.removeEventListener("change", handler);
  }, [settings.theme]);

  const updateSettings = useCallback((patch: Partial<AppSettings>) => {
    setSettings((prev) => ({ ...prev, ...patch }));
  }, []);

  const dismissToast = useCallback((id: number) => {
    setToasts((prev) => prev.filter((item) => item.id !== id));
  }, []);

  const pushToast = useCallback(
    (title: string, message?: string, kind: ToastItem["kind"] = "success") => {
      const id = toastId.current;
      toastId.current += 1;
      setToasts((prev) => [...prev.slice(-3), { id, title, message, kind }]);
      window.setTimeout(() => dismissToast(id), 4500);
    },
    [dismissToast],
  );

  const t = useCallback(
    (fa: string, en: string): string => (settings.lang === "fa" ? fa : en),
    [settings.lang],
  );

  const bumpLabRefresh = useCallback(() => setLabRefreshKey((v) => v + 1), []);

  const value = useMemo<AppStoreValue>(
    () => ({
      page,
      setPage,
      settings,
      updateSettings,
      lang: settings.lang,
      resolvedTheme,
      t,
      toasts,
      pushToast,
      dismissToast,
      labRefreshKey,
      bumpLabRefresh,
      moleculeCid,
      setMoleculeCid,
    }),
    [page, settings, resolvedTheme, t, toasts, pushToast, dismissToast, labRefreshKey, bumpLabRefresh, moleculeCid],
  );

  return <AppStoreContext.Provider value={value}>{children}</AppStoreContext.Provider>;
}

export function useApp(): AppStoreValue {
  const ctx = useContext(AppStoreContext);
  if (!ctx) throw new Error("useApp must be used inside AppProvider");
  return ctx;
}
