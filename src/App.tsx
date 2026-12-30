import { Suspense, lazy, useEffect, useState, type ReactElement } from "react";
import { Shell, Toasts } from "./components/layout/Shell";
import { Spinner } from "./components/ui";
import { AppProvider, useApp } from "./store/app-store";
import type { PageKey } from "./types";

const DashboardPage = lazy(() => import("./pages/DashboardPage").then((m) => ({ default: m.DashboardPage })));
const VirtualLabPage = lazy(() => import("./pages/VirtualLabPage").then((m) => ({ default: m.VirtualLabPage })));
const PubChemPage = lazy(() => import("./pages/PubChemPage").then((m) => ({ default: m.PubChemPage })));
const SavedMaterialsPage = lazy(() => import("./pages/SavedMaterialsPage").then((m) => ({ default: m.SavedMaterialsPage })));
const MoleculePage = lazy(() => import("./pages/MoleculePage").then((m) => ({ default: m.MoleculePage })));
const AssistantPage = lazy(() => import("./pages/AssistantPage").then((m) => ({ default: m.AssistantPage })));
const HistoryPage = lazy(() => import("./pages/HistoryPage").then((m) => ({ default: m.HistoryPage })));
const ReportsPage = lazy(() => import("./pages/ReportsPage").then((m) => ({ default: m.ReportsPage })));
const SettingsPage = lazy(() => import("./pages/SettingsPage").then((m) => ({ default: m.SettingsPage })));

/** Heavy pages stay mounted once visited (WebGL contexts, chat scroll and
 *  form state survive navigation — no rebuild of the 3D scenes on return).
 *  Their activation effects re-read presets/state when they become active. */
const KEPT_PAGES: PageKey[] = ["lab", "molecule", "assistant"];

function pageElement(page: PageKey): ReactElement {
  switch (page) {
    case "dashboard":
      return <DashboardPage />;
    case "lab":
      return <VirtualLabPage />;
    case "pubchem":
      return <PubChemPage />;
    case "materials":
      return <SavedMaterialsPage />;
    case "molecule":
      return <MoleculePage />;
    case "assistant":
      return <AssistantPage />;
    case "history":
      return <HistoryPage />;
    case "reports":
      return <ReportsPage />;
    case "settings":
      return <SettingsPage />;
    default:
      return <DashboardPage />;
  }
}

function RoutedApp() {
  const { page } = useApp();
  const [visitedKept, setVisitedKept] = useState<PageKey[]>([]);

  useEffect(() => {
    if (KEPT_PAGES.includes(page)) {
      setVisitedKept((prev) => (prev.includes(page) ? prev : [...prev, page]));
    } else {
      // Light pages behave like fresh opens; heavy pages keep their scroll.
      const scroller = document.querySelector(".page-scroll");
      if (scroller) scroller.scrollTop = 0;
    }
  }, [page]);

  // Warm the heavy chunks during idle time after first paint so the first
  // visit to Lab/Molecule/Assistant never blocks on downloads or parsing.
  useEffect(() => {
    const warm = (): void => {
      void import("./pages/VirtualLabPage");
      void import("./pages/MoleculePage");
      void import("./pages/AssistantPage");
      void import("./pages/DashboardPage");
    };
    const ric = (window as unknown as { requestIdleCallback?: (cb: () => void, opts?: { timeout: number }) => number }).requestIdleCallback;
    if (typeof ric === "function") {
      ric(warm, { timeout: 4000 });
    } else {
      const timer = window.setTimeout(warm, 1500);
      return () => window.clearTimeout(timer);
    }
    return undefined;
  }, []);

  return (
    <Shell>
      {KEPT_PAGES.filter((p) => visitedKept.includes(p)).map((p) => (
        <div
          key={p}
          className={
            page === p ? (p === "assistant" ? "chat-host" : undefined) : "kept-hidden"
          }
        >
          <Suspense fallback={<Spinner />}>{pageElement(p)}</Suspense>
        </div>
      ))}
      {!KEPT_PAGES.includes(page) ? <Suspense fallback={<Spinner />}>{pageElement(page)}</Suspense> : null}
      <Toasts />
    </Shell>
  );
}

export default function App() {
  return (
    <AppProvider>
      <RoutedApp />
    </AppProvider>
  );
}
