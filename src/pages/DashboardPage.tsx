import { ArrowLeft, FlaskConical, RefreshCw } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { TitrationChart } from "../components/charts/TitrationChart";
import { MainMenu3D } from "../components/three/MainMenu3D";
import { Badge, Button, EmptyState, Spinner } from "../components/ui";
import { engineCall, enginePing } from "../services/engine";
import { useApp } from "../store/app-store";
import type { DashboardData } from "../types";
import { formatDateTime, formatNumber } from "../utils/format";
import { phZoneColor } from "../utils/color";

export function DashboardPage() {
  const { t, setPage, labRefreshKey } = useApp();
  const [data, setData] = useState<DashboardData | null>(null);
  const [engineInfo, setEngineInfo] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [activeMol] = useState<{ cid?: number | null; formula?: string | null; title?: string } | null>(() => {
    try {
      const raw = window.localStorage.getItem("scl-active-molecule");
      return raw ? (JSON.parse(raw) as { cid?: number | null; formula?: string | null; title?: string }) : null;
    } catch {
      return null;
    }
  });

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [dashboard, ping] = await Promise.all([
        engineCall<DashboardData>("dashboard"),
        enginePing(),
      ]);
      setData(dashboard);
      setEngineInfo(`${ping.engine ?? "python"} · v${ping.version ?? "—"}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load, labRefreshKey]);

  if (loading && !data) return <Spinner />;
  if (error) {
    return (
      <div className="page-stack">
        <div className="card card-pad">
          <p style={{ color: "var(--danger)", fontWeight: 700 }}>{t("خطا در بارگذاری داشبورد", "Dashboard load error")}</p>
          <p className="muted mono">{error}</p>
          <Button onClick={() => void load()}>{t("تلاش دوباره", "Retry")}</Button>
        </div>
      </div>
    );
  }
  if (!data) return <EmptyState title={t("داده‌ای وجود ندارد", "No data")} />;

  const context = data.context;

  return (
    <div className="page-stack">
      <div className="page-heading">
        <div>
          <h1>{t("نمای کلی آزمایشگاه", "Laboratory overview")}</h1>
          <p>{t("وضعیت فعلی شبیه‌سازی، داده‌های ذخیره‌شده و آخرین آزمایش‌ها.", "Current simulation state, stored data and recent experiments.")}</p>
        </div>
        <div className="row">
          <Badge tone="success">{engineInfo}</Badge>
          <Button variant="secondary" onClick={() => void load()}>
            <RefreshCw size={16} />
            {t("به‌روزرسانی", "Refresh")}
          </Button>
        </div>
      </div>

      <MainMenu3D
        overlay={
          <>
            <div className="dash-float dash-float-start">
              <div className="dash-float-label">{t("آزمایش در حال اجرا", "Running experiment")}</div>
              <div className="dash-float-title">
                {data.state.acid_name} → {data.state.base_name}
              </div>
              <div className="dash-float-row">
                <span>{t("pH فعلی", "Current pH")}</span>
                <b className="mono" style={{ color: phZoneColor(data.state.ph) }}>{formatNumber(data.state.ph, 3)}</b>
              </div>
              <div className="dash-float-row">
                <span>{t("باز افزوده‌شده", "Base added")}</span>
                <span className="mono">{formatNumber(data.state.added_ml, 2)} mL</span>
              </div>
              <div className="dash-float-row">
                <span>{t("نقطه هم‌ارزی", "Equivalence point")}</span>
                <span className="mono">{formatNumber(data.state.equivalence_ml, 2)} mL</span>
              </div>
              <Button variant="primary" size="sm" style={{ marginTop: 8 }} onClick={() => setPage("lab")}>
                {t("باز کردن آزمایشگاه", "Open lab")}
                <ArrowLeft size={14} />
              </Button>
            </div>
            <div className="dash-float dash-float-end">
              <div className="dash-float-label">{t("نمای تحلیلی", "Analytics")}</div>
              <div className="dash-float-row">
                <span>{t("مواد ذخیره‌شده", "Saved materials")}</span>
                <b className="mono">{data.materials_count}</b>
              </div>
              <div className="dash-float-row">
                <span>{t("آزمایش‌های ذخیره‌شده", "Saved experiments")}</span>
                <b className="mono">{data.experiments_count}</b>
              </div>
              <div className="dash-float-row">
                <span>{t("کش مواد PubChem", "PubChem cache")}</span>
                <b className="mono">{data.chemicals_count}</b>
              </div>
              {activeMol?.formula ? (
                <div className="dash-float-row">
                  <span>{t("مولکول فعال نمایشگر", "Viewer molecule")}</span>
                  <b className="mono" dir="ltr">{activeMol.formula}</b>
                </div>
              ) : null}
            </div>
          </>
        }
      />

      <div className="grid grid-4">
        <div className="card stat-card">
          <span className="stat-label">{t("pH فعلی", "Current pH")}</span>
          <span className="stat-value" style={{ color: phZoneColor(data.state.ph) }}>
            {formatNumber(data.state.ph, 3)}
          </span>
          <span className="stat-hint">
            {data.state.acid_name} → {data.state.base_name}
          </span>
        </div>
        <div className="card stat-card">
          <span className="stat-label">{t("مواد ذخیره‌شده", "Saved materials")}</span>
          <span className="stat-value">{data.materials_count}</span>
          <span className="stat-hint">{t("در پایگاه داده محلی", "In local database")}</span>
        </div>
        <div className="card stat-card">
          <span className="stat-label">{t("آزمایش‌های ذخیره‌شده", "Saved experiments")}</span>
          <span className="stat-value">{data.experiments_count}</span>
          <span className="stat-hint">{t("قابل بازیابی از تاریخچه", "Restorable from history")}</span>
        </div>
        <div className="card stat-card">
          <span className="stat-label">{t("کش مواد PubChem", "PubChem cache")}</span>
          <span className="stat-value">{data.chemicals_count}</span>
          <span className="stat-hint">{t("داده‌های دریافت‌شده قبلی", "Previously fetched records")}</span>
        </div>
      </div>

      <div className="grid grid-2">
        <div className="card card-pad">
          <div className="row-between">
            <h3 className="card-title" style={{ margin: 0 }}>
              <FlaskConical size={18} />
              {t("منحنی تیتراسیون فعلی", "Current titration curve")}
            </h3>
            <Button variant="ghost" size="sm" onClick={() => setPage("lab")}>
              {t("باز کردن آزمایشگاه", "Open lab")}
              <ArrowLeft size={15} />
            </Button>
          </div>
          <div className="mt-4">
            <TitrationChart curve={data.curve} currentVolume={data.state.added_ml} currentPh={data.state.ph} />
          </div>
        </div>

        <div className="card card-pad">
          <h3 className="card-title">{t("آزمایش در حال اجرا", "Running experiment")}</h3>
          <div className="kv-grid">
            <div className="kv-item">
              <div className="kv-key">{t("اسید", "Acid")}</div>
              <div className="kv-value">{String(context.acid_name ?? "—")}</div>
            </div>
            <div className="kv-item">
              <div className="kv-key">{t("باز", "Base")}</div>
              <div className="kv-value">{String(context.base_name ?? "—")}</div>
            </div>
            <div className="kv-item">
              <div className="kv-key">{t("غلظت اسید", "Acid concentration")}</div>
              <div className="kv-value mono">{formatNumber(Number(context.acid_concentration ?? 0), 4)} mol/L</div>
            </div>
            <div className="kv-item">
              <div className="kv-key">{t("حجم اسید", "Acid volume")}</div>
              <div className="kv-value mono">{formatNumber(Number(context.acid_volume_ml ?? 0), 2)} mL</div>
            </div>
            <div className="kv-item">
              <div className="kv-key">{t("باز افزوده‌شده", "Base added")}</div>
              <div className="kv-value mono">{formatNumber(data.state.added_ml, 3)} mL</div>
            </div>
            <div className="kv-item">
              <div className="kv-key">{t("نقطه هم‌ارزی", "Equivalence point")}</div>
              <div className="kv-value mono">
                {formatNumber(data.state.equivalence_ml, 3)} mL · pH {formatNumber(data.state.equivalence_ph, 3)}
              </div>
            </div>
            <div className="kv-item">
              <div className="kv-key">{t("دما", "Temperature")}</div>
              <div className="kv-value mono">{formatNumber(data.state.temperature_c, 1)} °C</div>
            </div>
            <div className="kv-item">
              <div className="kv-key">{t("شناساگر", "Indicator")}</div>
              <div className="kv-value">{data.state.indicator}</div>
            </div>
          </div>
          <div className="row mt-4">
            <Button variant="primary" onClick={() => setPage("lab")}>
              {t("ادامه آزمایش", "Continue experiment")}
            </Button>
            <Button variant="secondary" onClick={() => setPage("assistant")}>
              {t("تحلیل با دستیار", "Analyze with AI")}
            </Button>
            <Button variant="secondary" onClick={() => setPage("reports")}>
              {t("گزارش‌گیری", "Reports")}
            </Button>
          </div>
          <div className="mt-4 muted small">
            {t("وضعیت پایگاه داده: SQLite متصل و آماده", "Database status: SQLite connected and ready")}
          </div>
        </div>
      </div>

      <div className="card card-pad">
        <div className="row-between">
          <h3 className="card-title" style={{ margin: 0 }}>
            {t("آزمایش‌های اخیر", "Recent experiments")}
          </h3>
          <Button variant="ghost" size="sm" onClick={() => setPage("history")}>
            {t("همه تاریخچه", "Full history")}
          </Button>
        </div>
        {data.recent_experiments.length === 0 ? (
          <EmptyState title={t("هنوز آزمایشی ذخیره نشده است", "No experiments saved yet")} hint={t("از صفحه آزمایشگاه اولین آزمایش را ذخیره کنید.", "Save your first experiment from the lab page.")} />
        ) : (
          <div className="table-wrap mt-4">
            <table className="data-table">
              <thead>
                <tr>
                  <th>{t("نام", "Name")}</th>
                  <th>{t("اسید", "Acid")}</th>
                  <th>{t("باز", "Base")}</th>
                  <th>{t("تاریخ", "Date")}</th>
                </tr>
              </thead>
              <tbody>
                {data.recent_experiments.map((exp) => (
                  <tr key={exp.id}>
                    <td>{exp.name}</td>
                    <td>{exp.context?.acid_name ?? "—"}</td>
                    <td>{exp.context?.base_name ?? "—"}</td>
                    <td><span className="mono">{formatDateTime(exp.created_at)}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
