import { AnimatePresence, motion } from "framer-motion";
import {
  Beaker,
  Bot,
  Database,
  FileText,
  FlaskConical,
  History,
  LayoutDashboard,
  Atom,
  Moon,
  PanelLeft,
  Search,
  Settings,
  Sun,
  TestTubes,
  type LucideIcon,
} from "lucide-react";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { useApp } from "../../store/app-store";
import type { PageKey } from "../../types";
import { IconButton } from "../ui";
import { engineCall } from "../../services/engine";

const NAV: Array<{ key: PageKey; fa: string; en: string; icon: LucideIcon }> = [
  { key: "dashboard", fa: "داشبورد", en: "Dashboard", icon: LayoutDashboard },
  { key: "lab", fa: "آزمایشگاه مجازی", en: "Virtual Lab", icon: FlaskConical },
  { key: "pubchem", fa: "بانک مواد PubChem", en: "Chemical Database", icon: Database },
  { key: "materials", fa: "مواد ذخیره‌شده", en: "Saved Chemicals", icon: TestTubes },
  { key: "molecule", fa: "نمایشگر مولکولی", en: "Molecular Viewer", icon: Atom },
  { key: "assistant", fa: "دستیار هوشمند", en: "AI Assistant", icon: Bot },
  { key: "history", fa: "تاریخچه آزمایش‌ها", en: "Experiment History", icon: History },
  { key: "reports", fa: "گزارش و خروجی", en: "Reports & Exports", icon: FileText },
  { key: "settings", fa: "تنظیمات", en: "Settings", icon: Settings },
];

type WindowAction = "close" | "minimize" | "toggleMaximize";

async function runWindowAction(action: WindowAction): Promise<void> {
  try {
    if (!("__TAURI_INTERNALS__" in window)) return;
    const { getCurrentWindow } = await import("@tauri-apps/api/window");
    const current = getCurrentWindow();
    if (action === "close") await current.close();
    if (action === "minimize") await current.minimize();
    if (action === "toggleMaximize") await current.toggleMaximize();
  } catch {
    return;
  }
}

interface MenuItem {
  label: string;
  icon?: LucideIcon;
  shortcut?: string;
  danger?: boolean;
  separator?: boolean;
  onSelect: () => void;
}

function MacMenu({ label, items, openKey, setOpenKey, menuId }: { label: string; items: MenuItem[]; openKey: string | null; setOpenKey: (key: string | null) => void; menuId: string }) {
  const open = openKey === menuId;
  const rootRef = useRef<HTMLDivElement | null>(null);
  useEffect(() => {
    if (!open) return;
    const onPointer = (event: MouseEvent): void => {
      if (rootRef.current && !rootRef.current.contains(event.target as Node)) setOpenKey(null);
    };
    const onKey = (event: KeyboardEvent): void => {
      if (event.key === "Escape") setOpenKey(null);
    };
    document.addEventListener("mousedown", onPointer);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onPointer);
      document.removeEventListener("keydown", onKey);
    };
  }, [open, setOpenKey]);
  return (
    <div className="mac-menu-wrap" ref={rootRef}>
      <button
        type="button"
        className={`mac-menu-trigger ${open ? "open" : ""}`}
        aria-haspopup="menu"
        aria-expanded={open}
        onClick={() => setOpenKey(open ? null : menuId)}
        onMouseEnter={() => {
          if (openKey && openKey !== menuId) setOpenKey(menuId);
        }}
      >
        {label}
      </button>
      <AnimatePresence>
        {open ? (
          <motion.div
            className="mac-menu"
            role="menu"
            initial={{ opacity: 0, y: -6, scale: 0.97 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -4, scale: 0.97 }}
            transition={{ duration: 0.15, ease: [0.22, 1, 0.36, 1] }}
          >
            {items.map((item, index) =>
              item.separator ? (
                <div key={`sep-${index}`} className="mac-menu-sep" />
              ) : (
                <button
                  key={`${item.label}-${index}`}
                  type="button"
                  role="menuitem"
                  className={`mac-menu-item ${item.danger ? "danger" : ""}`}
                  onClick={() => {
                    setOpenKey(null);
                    item.onSelect();
                  }}
                >
                  {item.icon ? <item.icon size={16} /> : <span className="mac-menu-icon-gap" />}
                  <span className="mac-menu-label">{item.label}</span>
                  {item.shortcut ? <span className="mac-menu-shortcut">{item.shortcut}</span> : null}
                </button>
              ),
            )}
          </motion.div>
        ) : null}
      </AnimatePresence>
    </div>
  );
}

function CommandPalette({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { lang, setPage, updateSettings, resolvedTheme, t } = useApp();
  const [query, setQuery] = useState("");
  const [sel, setSel] = useState(0);
  const inputRef = useRef<HTMLInputElement | null>(null);
  useEffect(() => {
    if (open) {
      setQuery("");
      setSel(0);
      window.setTimeout(() => inputRef.current?.focus(), 60);
    }
  }, [open]);
  useEffect(() => {
    setSel(0);
  }, [query]);
  useEffect(() => {
    if (!open) return;
    const onKey = (event: KeyboardEvent): void => {
      if (event.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open, onClose]);
  if (!open) return null;
  const needle = query.trim().toLowerCase();
  const pages = NAV.filter((item) => !needle || item.fa.includes(query) || item.en.toLowerCase().includes(needle));
  const go = (key: PageKey): void => {
    setPage(key);
    onClose();
  };
  const isDarkPalette = resolvedTheme === "dark";
  type PaletteItem = { key: string; label: string; icon: LucideIcon; run: () => void };
  const paletteItems: PaletteItem[] = [
    ...pages.map((item) => ({
      key: item.key,
      label: lang === "fa" ? item.fa : item.en,
      icon: item.icon,
      run: () => go(item.key),
    })),
    {
      key: "theme",
      label: isDarkPalette ? t("حالت روشن", "Light mode") : t("حالت تیره", "Dark mode"),
      icon: isDarkPalette ? Sun : Moon,
      run: () => {
        updateSettings({ theme: isDarkPalette ? "light" : "dark" });
        onClose();
      },
    },
    {
      key: "lang",
      label: lang === "fa" ? t("تغییر زبان به English", "Switch language to فارسی") : t("Switch language to فارسی", "تغییر زبان به English"),
      icon: Settings,
      run: () => {
        updateSettings({ lang: lang === "fa" ? "en" : "fa" });
        onClose();
      },
    },
  ];
  return (
    <motion.div className="palette-backdrop" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onMouseDown={onClose}>
      <motion.div
        className="palette-card"
        initial={{ opacity: 0, y: -14, scale: 0.97 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        exit={{ opacity: 0, y: -10, scale: 0.97 }}
        transition={{ duration: 0.2, ease: [0.22, 1, 0.36, 1] }}
        onMouseDown={(event) => event.stopPropagation()}
        role="dialog"
        aria-modal="true"
        aria-label={t("جست‌وجوی سریع", "Quick search")}
      >
        <div className="palette-input-row">
          <Search size={18} />
          <input
            ref={inputRef}
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "ArrowDown") {
                event.preventDefault();
                setSel((prev) => (paletteItems.length ? (prev + 1) % paletteItems.length : 0));
              } else if (event.key === "ArrowUp") {
                event.preventDefault();
                setSel((prev) => (paletteItems.length ? (prev - 1 + paletteItems.length) % paletteItems.length : 0));
              } else if (event.key === "Enter") {
                const item = paletteItems[sel] ?? paletteItems[0];
                item?.run();
              }
            }}
            placeholder={t("جست‌وجوی بخش‌ها و عملکردها…", "Search sections and actions…")}
            aria-label={t("جست‌وجو", "Search")}
          />
          <kbd>Esc</kbd>
        </div>
        <div className="palette-list">
          {paletteItems.map((item, index) => (
            <div key={item.key}>
              {index === 0 ? <div className="palette-group">{t("بخش‌های برنامه", "Sections")}</div> : null}
              {index === pages.length && pages.length > 0 ? <div className="palette-group">{t("عملکردها", "Actions")}</div> : null}
              <button
                type="button"
                className={`palette-item ${index === sel ? "active" : ""}`}
                onMouseEnter={() => setSel(index)}
                onClick={() => item.run()}
              >
                <item.icon size={17} />
                <span>{item.label}</span>
              </button>
            </div>
          ))}
          {paletteItems.length === 0 ? <div className="palette-group">{t("نتیجه‌ای نیست", "No results")}</div> : null}
        </div>
      </motion.div>
    </motion.div>
  );
}

export function Shell({ children }: { children: ReactNode }) {
  const { page, setPage, lang, updateSettings, resolvedTheme, t, labRefreshKey } = useApp();
  const [openMenu, setOpenMenu] = useState<string | null>(null);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [collapsed, setCollapsed] = useState<boolean>(() => {
    try {
      return window.localStorage.getItem("scl-sidebar-collapsed") === "1";
    } catch {
      return false;
    }
  });
  const [engineInfo, setEngineInfo] = useState<{ version?: string; engine?: string } | null>(null);
  const [labStatus, setLabStatus] = useState<{ ph: number; added_ml: number } | null>(null);
  const activeItem = NAV.find((item) => item.key === page);
  const isDark = resolvedTheme === "dark";

  const toggleSidebar = (): void => {
    setCollapsed((prev) => {
      const next = !prev;
      try {
        window.localStorage.setItem("scl-sidebar-collapsed", next ? "1" : "0");
      } catch {
        /* storage unavailable */
      }
      return next;
    });
  };

  useEffect(() => {
    const onKey = (event: KeyboardEvent): void => {
      if (!(event.metaKey || event.ctrlKey)) return;
      const key = event.key.toLowerCase();
      if (key === "k") {
        event.preventDefault();
        setPaletteOpen((prev) => !prev);
      } else if (key === "b") {
        event.preventDefault();
        toggleSidebar();
      } else if (key === ",") {
        event.preventDefault();
        setPaletteOpen(false);
        setPage("settings");
      } else if (/^[1-9]$/.test(key)) {
        const target = NAV[Number(key) - 1];
        if (target) {
          event.preventDefault();
          setPaletteOpen(false);
          setPage(target.key);
        }
      }
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    let cancelled = false;
    engineCall<{ version?: string; engine?: string }>("ping", {})
      .then((data) => {
        if (!cancelled) setEngineInfo(data);
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    engineCall<{ state: { ph: number; added_ml: number } }>("lab.state", {})
      .then((data) => {
        if (!cancelled) setLabStatus(data.state);
      })
      .catch(() => {
        if (!cancelled) setLabStatus(null);
      });
    return () => {
      cancelled = true;
    };
  }, [labRefreshKey, page]);

  const goto = (key: PageKey) => (): void => setPage(key);
  const fileMenu: MenuItem[] = [
    { label: t("آزمایشگاه مجازی", "Virtual Lab"), icon: FlaskConical, onSelect: goto("lab") },
    { label: t("ذخیره آزمایش جدید", "Save new experiment"), icon: Beaker, onSelect: goto("lab") },
    { label: t("گزارش و خروجی", "Reports & Exports"), icon: FileText, onSelect: goto("reports") },
    { separator: true, label: "", onSelect: () => undefined },
    { label: t("بستن پنجره", "Close window"), icon: Beaker, danger: true, onSelect: () => void runWindowAction("close") },
  ];
  const viewMenu: MenuItem[] = [
    { label: isDark ? t("حالت روشن", "Light mode") : t("حالت تیره", "Dark mode"), icon: isDark ? Sun : Moon, onSelect: () => updateSettings({ theme: isDark ? "light" : "dark" }) },
    { label: t("زبان: فارسی", "Language: English"), icon: Settings, onSelect: () => updateSettings({ lang: "fa" }) },
    { label: t("زبان: English", "Language: فارسی"), icon: Settings, onSelect: () => updateSettings({ lang: "en" }) },
    { label: collapsed ? t("باز کردن نوار کناری", "Expand sidebar") : t("جمع‌کردن نوار کناری", "Collapse sidebar"), icon: PanelLeft, shortcut: "Ctrl+B", onSelect: toggleSidebar },
    { separator: true, label: "", onSelect: () => undefined },
    { label: t("جست‌وجوی سریع", "Quick search"), icon: Search, shortcut: "Ctrl+K", onSelect: () => setPaletteOpen(true) },
  ];
  const goMenu: MenuItem[] = NAV.map((item) => ({
    label: lang === "fa" ? item.fa : item.en,
    icon: item.icon,
    onSelect: goto(item.key),
  }));

  return (
    <div className={`app-frame${collapsed ? " sidebar-collapsed" : ""}`}>
      <header className="titlebar" data-tauri-drag-region>
        <div className="traffic" dir="ltr">
          <button type="button" className="traffic-close" title={t("بستن", "Close")} aria-label={t("بستن پنجره", "Close window")} onClick={() => void runWindowAction("close")} />
          <button type="button" className="traffic-min" title={t("کوچک‌کردن", "Minimize")} aria-label={t("کوچک‌کردن پنجره", "Minimize window")} onClick={() => void runWindowAction("minimize")} />
          <button type="button" className="traffic-max" title={t("بیشینه‌کردن", "Maximize")} aria-label={t("بیشینه‌کردن پنجره", "Maximize window")} onClick={() => void runWindowAction("toggleMaximize")} />
        </div>
        <div className="titlebar-menus">
          <MacMenu label={t("برنامه", "App")} menuId="app" openKey={openMenu} setOpenKey={setOpenMenu} items={fileMenu} />
          <MacMenu label={t("نمایش", "View")} menuId="view" openKey={openMenu} setOpenKey={setOpenMenu} items={viewMenu} />
          <MacMenu label={t("بخش‌ها", "Go")} menuId="go" openKey={openMenu} setOpenKey={setOpenMenu} items={goMenu} />
        </div>
        <div className="titlebar-title" data-tauri-drag-region>
          <span className="titlebar-app">Smart Chemistry Lab</span>
          <span className="titlebar-sep">·</span>
          <span className="titlebar-page">{activeItem ? (lang === "fa" ? activeItem.fa : activeItem.en) : ""}</span>
        </div>
        <div className="titlebar-spacer" data-tauri-drag-region />
        <div className="titlebar-actions">
          <IconButton title={t("جست‌وجوی سریع (Ctrl+K)", "Quick search (Ctrl+K)")} onClick={() => setPaletteOpen(true)}>
            <Search size={17} />
          </IconButton>
          <IconButton title={t("تغییر زبان", "Toggle language")} onClick={() => updateSettings({ lang: lang === "fa" ? "en" : "fa" })}>
            <span style={{ fontWeight: 700, fontSize: 12 }}>{lang === "fa" ? "EN" : "فا"}</span>
          </IconButton>
          <IconButton title={isDark ? t("حالت روشن", "Light mode") : t("حالت تیره", "Dark mode")} onClick={() => updateSettings({ theme: isDark ? "light" : "dark" })}>
            {isDark ? <Sun size={17} /> : <Moon size={17} />}
          </IconButton>
        </div>
      </header>

      <div className="app-shell">
        <aside className="sidebar">
          <div className="brand">
            <div className="brand-mark">
              <FlaskConical size={20} />
            </div>
            <div className="brand-text">
              <div className="brand-title">Smart Chemistry Lab</div>
              <div className="brand-subtitle">{t("آزمایشگاه شیمی هوشمند", "Intelligent Chemistry Lab")}</div>
            </div>
          </div>
          <nav className="nav-list" aria-label="primary">
            {NAV.map((item) => {
              const Icon = item.icon;
              const active = page === item.key;
              return (
                <button
                  key={item.key}
                  type="button"
                  className={`nav-item ${active ? "active" : ""}`}
                  onClick={() => setPage(item.key)}
                  aria-current={active ? "page" : undefined}
                  title={lang === "fa" ? item.fa : item.en}
                >
                  <Icon size={18} />
                  <span>{lang === "fa" ? item.fa : item.en}</span>
                </button>
              );
            })}
          </nav>
          <div className="sidebar-foot">
            <div className="row" style={{ gap: 8 }}>
              <Beaker size={15} />
              <span>{t("موتور علمی Python + SQLite", "Python science engine + SQLite")}</span>
            </div>
            <div className="mt-2">v2.5.2 · Tauri 2</div>
            <button
              type="button"
              className="sidebar-toggle"
              onClick={toggleSidebar}
              title={collapsed ? t("باز کردن نوار کناری (Ctrl+B)", "Expand sidebar (Ctrl+B)") : t("جمع‌کردن نوار کناری (Ctrl+B)", "Collapse sidebar (Ctrl+B)")}
              aria-label={collapsed ? t("باز کردن نوار کناری", "Expand sidebar") : t("جمع‌کردن نوار کناری", "Collapse sidebar")}
              aria-expanded={!collapsed}
            >
              <PanelLeft size={16} />
            </button>
          </div>
        </aside>

        <div className="main-column">
          <main className={page === "assistant" ? "page-scroll page-chat" : "page-scroll"}>
            {children}
          </main>
        </div>
      </div>
      <footer className="statusbar" aria-label="status">
        <span className="status-item">
          <span className={`status-dot${engineInfo ? " ok" : ""}`} aria-hidden="true" />
          {engineInfo
            ? `${t("موتور", "Engine")} ${engineInfo.engine ?? "—"} · v${engineInfo.version ?? "—"}`
            : t("موتور: در حال اتصال…", "Engine: connecting…")}
        </span>
        <span className="status-item mono">
          pH {labStatus ? labStatus.ph.toFixed(3) : "—"} · +{labStatus ? labStatus.added_ml.toFixed(2) : "—"} mL
        </span>
        <span className="status-spacer" />
        <span className="status-item">{activeItem ? (lang === "fa" ? activeItem.fa : activeItem.en) : ""}</span>
        <span className="status-item mono">Ctrl+K</span>
      </footer>
      <AnimatePresence>{paletteOpen ? <CommandPalette open={paletteOpen} onClose={() => setPaletteOpen(false)} /> : null}</AnimatePresence>
    </div>
  );
}

export function Toasts() {
  const { toasts, dismissToast } = useApp();
  return (
    <div className="toast-stack" aria-live="polite">
      {toasts.map((toast) => (
        <div key={toast.id} className={`toast toast-${toast.kind}`}>
          <div className="toast-body">
            <div className="toast-title">{toast.title}</div>
            {toast.message ? <div className="toast-message">{toast.message}</div> : null}
          </div>
          <IconButton onClick={() => dismissToast(toast.id)} title="×">
            <span style={{ fontSize: 18, lineHeight: 1 }}>×</span>
          </IconButton>
        </div>
      ))}
    </div>
  );
}
