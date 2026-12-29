import { Canvas } from "@react-three/fiber";
import { Bot, Database, FileText, FlaskConical, History, Orbit } from "lucide-react";
import { Suspense, useState, type ReactNode } from "react";
import { useApp } from "../../store/app-store";
import type { PageKey } from "../../types";
import { MENU_NODES, MenuScene } from "./MenuScene";

const LABELS: Record<PageKey, { fa: string; en: string }> = {
  dashboard: { fa: "داشبورد", en: "Dashboard" },
  lab: { fa: "آزمایشگاه مجازی", en: "Virtual Lab" },
  pubchem: { fa: "بانک مواد PubChem", en: "Chemical Database" },
  materials: { fa: "مواد ذخیره‌شده", en: "Saved Materials" },
  molecule: { fa: "نمایشگر مولکول سه‌بعدی", en: "Molecular 3D Viewer" },
  assistant: { fa: "دستیار هوشمند", en: "AI Assistant" },
  history: { fa: "تاریخچه آزمایش‌ها", en: "Experiment History" },
  reports: { fa: "گزارش و خروجی", en: "Reports & Exports" },
  settings: { fa: "تنظیمات", en: "Settings" },
};

const ICONS: Record<string, typeof FlaskConical> = {
  lab: FlaskConical,
  molecule: Orbit,
  pubchem: Database,
  assistant: Bot,
  history: History,
  reports: FileText,
};

export function MainMenu3D({ overlay }: { overlay?: ReactNode }) {
  const { t, setPage } = useApp();
  const [hovered, setHovered] = useState<PageKey | null>(null);
  const hoveredNode = MENU_NODES.find((node) => node.page === hovered);
  return (
    <section className="card menu3d-card" aria-label={t("منوی اصلی سه‌بعدی", "3D main menu")}>
      <div className="menu3d-head">
        <div>
          <h3 className="card-title" style={{ margin: 0 }}>
            {t("منوی اصلی سه‌بعدی", "3D main menu")}
          </h3>
          <p className="muted small" style={{ margin: "4px 0 0" }}>
            {t("روی هر کره کلیک کنید تا مستقیم وارد بخش موردنظر شوید. چرخش صحنه با کشیدن موس انجام می‌شود.", "Click any sphere to enter that section. Drag to orbit the scene.")}
          </p>
        </div>
        <span className="menu3d-chip" aria-live="polite">
          {hovered && hoveredNode ? (
            <>
              <span className="menu3d-dot" style={{ background: hoveredNode.color }} />
              {t(LABELS[hovered].fa, LABELS[hovered].en)}
            </>
          ) : (
            t("آزمایشگاه مجازی در مرکز", "Virtual Lab at the core")
          )}
        </span>
      </div>
      <div className="menu3d-canvas">
        <Canvas camera={{ position: [0, 0.6, 7.6], fov: 45 }} dpr={[1, 2]} gl={{ antialias: true, alpha: true }}>
          <Suspense fallback={null}>
            <ambientLight intensity={0.85} />
            <directionalLight position={[5, 6, 6]} intensity={1.4} />
            <pointLight position={[-6, -3, 4]} intensity={12} color="#38bdf8" />
            <MenuScene onNavigate={setPage} hovered={hovered} onHover={setHovered} />
          </Suspense>
        </Canvas>
        {overlay}
      </div>
      <div className="menu3d-actions" role="navigation" aria-label={t("میانبرهای منوی اصلی", "Main menu shortcuts")}>
        {MENU_NODES.map((node) => {
          const Icon = ICONS[node.page] ?? FlaskConical;
          const active = hovered === node.page;
          return (
            <button
              key={node.page}
              type="button"
              className={`menu3d-action ${active ? "active" : ""}`}
              onClick={() => setPage(node.page)}
              onMouseEnter={() => setHovered(node.page)}
              onMouseLeave={() => setHovered(null)}
            >
              <span className="menu3d-action-icon" style={{ background: node.color }}>
                <Icon size={16} />
              </span>
              {t(LABELS[node.page].fa, LABELS[node.page].en)}
            </button>
          );
        })}
      </div>
    </section>
  );
}
