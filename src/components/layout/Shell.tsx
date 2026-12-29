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
  Settings,
  Sun,
  TestTubes,
} from "lucide-react";
import type { ReactNode } from "react";
import { useApp } from "../../store/app-store";
import type { PageKey } from "../../types";
import { IconButton } from "../ui";

const NAV: Array<{ key: PageKey; fa: string; en: string; icon: typeof LayoutDashboard }> = [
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

export function Shell({ children }: { children: ReactNode }) {
  const { page, setPage, lang, updateSettings, resolvedTheme, t } = useApp();
  const activeItem = NAV.find((item) => item.key === page);
  const isDark = resolvedTheme === "dark";

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">
            <FlaskConical size={22} />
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
                <Icon size={20} />
                <span>{lang === "fa" ? item.fa : item.en}</span>
              </button>
            );
          })}
        </nav>
        <div className="sidebar-foot">
          <div className="row" style={{ gap: 8 }}>
            <Beaker size={16} />
            <span>{t("موتور علمی Python + SQLite", "Python science engine + SQLite")}</span>
          </div>
          <div className="mt-2">v2.0.0 · Tauri 2</div>
        </div>
      </aside>

      <div className="main-column">
        <header className="topbar">
          <div className="topbar-title">{activeItem ? (lang === "fa" ? activeItem.fa : activeItem.en) : ""}</div>
          <div className="topbar-spacer" />
          <IconButton
            title={t("تغییر زبان", "Toggle language")}
            onClick={() => updateSettings({ lang: lang === "fa" ? "en" : "fa" })}
          >
            <span style={{ fontWeight: 700, fontSize: 13 }}>{lang === "fa" ? "EN" : "فا"}</span>
          </IconButton>
          <IconButton
            title={isDark ? t("حالت روشن", "Light mode") : t("حالت تیره", "Dark mode")}
            onClick={() => updateSettings({ theme: isDark ? "light" : "dark" })}
          >
            {isDark ? <Sun size={18} /> : <Moon size={18} />}
          </IconButton>
        </header>
        <main className="page-scroll">{children}</main>
      </div>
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
