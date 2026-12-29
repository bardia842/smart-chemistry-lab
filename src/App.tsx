import { AnimatePresence, motion } from "framer-motion";
import { Suspense, lazy, useEffect } from "react";
import { Shell, Toasts } from "./components/layout/Shell";
import { Spinner } from "./components/ui";
import { AppProvider, useApp } from "./store/app-store";

const DashboardPage = lazy(() => import("./pages/DashboardPage").then((m) => ({ default: m.DashboardPage })));
const VirtualLabPage = lazy(() => import("./pages/VirtualLabPage").then((m) => ({ default: m.VirtualLabPage })));
const PubChemPage = lazy(() => import("./pages/PubChemPage").then((m) => ({ default: m.PubChemPage })));
const SavedMaterialsPage = lazy(() => import("./pages/SavedMaterialsPage").then((m) => ({ default: m.SavedMaterialsPage })));
const MoleculePage = lazy(() => import("./pages/MoleculePage").then((m) => ({ default: m.MoleculePage })));
const AssistantPage = lazy(() => import("./pages/AssistantPage").then((m) => ({ default: m.AssistantPage })));
const HistoryPage = lazy(() => import("./pages/HistoryPage").then((m) => ({ default: m.HistoryPage })));
const ReportsPage = lazy(() => import("./pages/ReportsPage").then((m) => ({ default: m.ReportsPage })));
const SettingsPage = lazy(() => import("./pages/SettingsPage").then((m) => ({ default: m.SettingsPage })));

function CurrentPage() {
  const { page } = useApp();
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

  useEffect(() => {
    const scroller = document.querySelector(".page-scroll");
    if (scroller) scroller.scrollTop = 0;
  }, [page]);
  return (
    <Shell>
      <AnimatePresence mode="wait">
        <motion.div
          key={page}
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -6 }}
          transition={{ duration: 0.18, ease: "easeOut" }}
        >
          <Suspense fallback={<Spinner />}><CurrentPage /></Suspense>
        </motion.div>
      </AnimatePresence>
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
