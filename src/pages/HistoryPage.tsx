import { Eye, RotateCcw, Trash2 } from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";
import { TitrationChart } from "../components/charts/TitrationChart";
import { Button, Dialog, EmptyState, Field, Input, Spinner } from "../components/ui";
import { engineCall } from "../services/engine";
import { useApp } from "../store/app-store";
import type { ExperimentContext, ExperimentDetail, ExperimentSummary } from "../types";
import { formatDateTime, formatNumber } from "../utils/format";

function normalizePoints(detail: ExperimentDetail): Array<[number, number]> {
  if (!Array.isArray(detail.points)) return [];
  return detail.points
    .map((point) => {
      if (Array.isArray(point)) return [Number(point[0]), Number(point[1])] as [number, number];
      return [Number(point.volume_ml), Number(point.ph)] as [number, number];
    })
    .filter((point) => Number.isFinite(point[0]) && Number.isFinite(point[1]));
}

export function HistoryPage() {
  const { t, pushToast, setPage, bumpLabRefresh } = useApp();
  const [experiments, setExperiments] = useState<ExperimentSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [query, setQuery] = useState("");
  const [detail, setDetail] = useState<ExperimentDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [deleting, setDeleting] = useState<ExperimentSummary | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const data = await engineCall<{ experiments: ExperimentSummary[] }>("history.list");
      setExperiments(data.experiments);
    } catch (err) {
      pushToast(t("بارگذاری تاریخچه ناموفق بود", "History load failed"), err instanceof Error ? err.message : String(err), "error");
    } finally {
      setLoading(false);
    }
  }, [pushToast, t]);

  useEffect(() => {
    void load();
  }, [load]);

  const filtered = useMemo(
    () =>
      experiments.filter((exp) => {
        const q = query.trim().toLowerCase();
        if (!q) return true;
        return (
          exp.name.toLowerCase().includes(q) ||
          String(exp.context?.acid_name ?? "").toLowerCase().includes(q) ||
          String(exp.context?.base_name ?? "").toLowerCase().includes(q)
        );
      }),
    [experiments, query],
  );

  const openDetail = async (exp: ExperimentSummary): Promise<void> => {
    setDetailLoading(true);
    try {
      const data = await engineCall<ExperimentDetail>("history.get", { id: exp.id });
      setDetail(data);
    } catch (err) {
      pushToast(t("باز کردن آزمایش ناموفق بود", "Could not open experiment"), err instanceof Error ? err.message : String(err), "error");
    } finally {
      setDetailLoading(false);
    }
  };

  const restore = async (context: ExperimentContext): Promise<void> => {
    try {
      await engineCall("lab.reset", {
        acid: {
          name: String(context.acid_name ?? "Acid"),
          concentration: Number(context.acid_concentration ?? 0.1),
          volume_ml: Number(context.acid_volume_ml ?? 25),
          kind: String(context.acid_kind ?? "strong"),
          kas: Array.isArray(context.acid_kas) ? context.acid_kas : [],
          protons: Number(context.acid_protons ?? 1),
        },
        base: {
          name: String(context.base_name ?? "Base"),
          concentration: Number(context.base_concentration ?? 0.1),
          kind: String(context.base_kind ?? "strong"),
          kb: context.base_kb ?? null,
          hydroxides: Number(context.base_hydroxides ?? 1),
        },
        indicator: String(context.indicator ?? "universal"),
      });
      bumpLabRefresh();
      pushToast(t("آزمایش بازیابی شد", "Experiment restored"));
      setDetail(null);
      setPage("lab");
    } catch (err) {
      pushToast(t("بازیابی ناموفق بود", "Restore failed"), err instanceof Error ? err.message : String(err), "error");
    }
  };

  const confirmDelete = async (): Promise<void> => {
    if (!deleting) return;
    try {
      await engineCall("history.delete", { id: deleting.id });
      pushToast(t("آزمایش حذف شد", "Experiment deleted"), deleting.name);
      setDeleting(null);
      await load();
    } catch (err) {
      pushToast(t("حذف ناموفق بود", "Delete failed"), err instanceof Error ? err.message : String(err), "error");
    }
  };

  if (loading) return <Spinner />;

  const points = detail ? normalizePoints(detail) : [];
  const curve = detail
    ? {
        volumes: points.map((p) => p[0]),
        ph: points.map((p) => p[1]),
        equivalence_ml: Number(detail.context.equivalence_volume_ml ?? 0),
        equivalence_ph: points.length > 0 ? points[points.length - 1][1] : 7,
      }
    : null;
  const lastPoint = points[points.length - 1];

  return (
    <div className="page-stack">
      <div className="page-heading">
        <div>
          <h1>{t("تاریخچه آزمایش‌ها", "Experiment History")}</h1>
          <p>{t("همه آزمایش‌های ذخیره‌شده در SQLite؛ مشاهده جزئیات، نمودار و بازیابی در آزمایشگاه.", "All SQLite experiments; inspect details and charts, then restore into the lab.")}</p>
        </div>
        <Button variant="secondary" onClick={() => void load()}>
          {t("به‌روزرسانی", "Refresh")}
        </Button>
      </div>

      <div className="card card-pad">
        <Field label={t("جست‌وجو در تاریخچه", "Search history")}>
          <Input value={query} onChange={(event) => setQuery(event.target.value)} placeholder={t("نام آزمایش، اسید یا باز", "Experiment, acid or base")} />
        </Field>
      </div>

      <div className="card card-pad">
        {filtered.length === 0 ? (
          <EmptyState title={t("آزمایشی پیدا نشد", "No experiments found")} hint={t("آزمایش‌ها از صفحه آزمایشگاه ذخیره می‌شوند.", "Experiments are saved from the virtual lab page.")} />
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>{t("نام آزمایش", "Experiment")}</th>
                  <th>{t("اسید → باز", "Acid → base")}</th>
                  <th>{t("pH نهایی", "Final pH")}</th>
                  <th>{t("نقاط", "Points")}</th>
                  <th>{t("تاریخ", "Date")}</th>
                  <th>{t("عملیات", "Actions")}</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((exp) => (
                  <tr key={exp.id}>
                    <td style={{ fontWeight: 600 }}>{exp.name}</td>
                    <td>
                      {String(exp.context?.acid_name ?? "—")} → {String(exp.context?.base_name ?? "—")}
                    </td>
                    <td className="mono">{exp.last_ph !== null && exp.last_ph !== undefined ? formatNumber(exp.last_ph, 3) : "—"}</td>
                    <td className="mono">{exp.points_count ?? "—"}</td>
                    <td><span className="mono">{formatDateTime(exp.created_at)}</span></td>
                    <td>
                      <div className="row">
                        <Button variant="ghost" size="sm" disabled={detailLoading} onClick={() => void openDetail(exp)}>
                          <Eye size={15} />
                          {t("مشاهده", "View")}
                        </Button>
                        <Button variant="ghost" size="sm" onClick={() => void restore(exp.context ?? {})}>
                          <RotateCcw size={15} />
                          {t("بازیابی", "Restore")}
                        </Button>
                        <Button variant="ghost" size="sm" style={{ color: "var(--danger)" }} onClick={() => setDeleting(exp)}>
                          <Trash2 size={15} />
                          {t("حذف", "Delete")}
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <Dialog open={detail !== null} title={detail?.project?.name ?? t("جزئیات آزمایش", "Experiment details")} onClose={() => setDetail(null)}>
        {detail ? (
          <div className="grid">
            <div className="kv-grid">
              <div className="kv-item">
                <div className="kv-key">{t("اسید", "Acid")}</div>
                <div className="kv-value">
                  {String(detail.context.acid_name ?? "—")} · <span className="mono">{formatNumber(Number(detail.context.acid_concentration ?? 0), 4)} mol/L</span>
                </div>
              </div>
              <div className="kv-item">
                <div className="kv-key">{t("باز", "Base")}</div>
                <div className="kv-value">
                  {String(detail.context.base_name ?? "—")} · <span className="mono">{formatNumber(Number(detail.context.base_concentration ?? 0), 4)} mol/L</span>
                </div>
              </div>
              <div className="kv-item">
                <div className="kv-key">{t("حجم اسید", "Acid volume")}</div>
                <div className="kv-value mono">{formatNumber(Number(detail.context.acid_volume_ml ?? 0), 2)} mL</div>
              </div>
              <div className="kv-item">
                <div className="kv-key">{t("آخرین pH", "Last pH")}</div>
                <div className="kv-value mono">{lastPoint ? formatNumber(lastPoint[1], 3) : formatNumber(Number(detail.context.measured_ph ?? 0), 3)}</div>
              </div>
              <div className="kv-item">
                <div className="kv-key">{t("نقطه هم‌ارزی", "Equivalence")}</div>
                <div className="kv-value mono">{formatNumber(Number(detail.context.equivalence_volume_ml ?? 0), 3)} mL</div>
              </div>
              <div className="kv-item">
                <div className="kv-key">{t("شناساگر / دما", "Indicator / temperature")}</div>
                <div className="kv-value">
                  {String(detail.context.indicator ?? "—")} · <span className="mono">{formatNumber(Number(detail.context.temperature_c ?? 25), 1)} °C</span>
                </div>
              </div>
            </div>
            {curve && points.length > 1 ? <TitrationChart curve={curve} currentVolume={lastPoint?.[0]} currentPh={lastPoint?.[1]} /> : null}
            <div className="table-wrap" style={{ maxHeight: 260, overflowY: "auto" }}>
              <table className="data-table" style={{ minWidth: 0 }}>
                <thead>
                  <tr>
                    <th>{t("حجم افزوده (mL)", "Added volume (mL)")}</th>
                    <th>pH</th>
                  </tr>
                </thead>
                <tbody>
                  {points.map((point, index) => (
                    <tr key={index}>
                      <td className="mono">{formatNumber(point[0], 4)}</td>
                      <td className="mono">{formatNumber(point[1], 4)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="row">
              <Button variant="primary" onClick={() => void restore(detail.context)}>
                <RotateCcw size={16} />
                {t("بازیابی در آزمایشگاه", "Restore in lab")}
              </Button>
              <Button variant="secondary" onClick={() => setDetail(null)}>
                {t("بستن", "Close")}
              </Button>
            </div>
          </div>
        ) : null}
      </Dialog>

      <Dialog open={deleting !== null} title={t("حذف آزمایش", "Delete experiment")} onClose={() => setDeleting(null)}>
        <p>
          {t("آیا از حذف", "Delete")} <strong>{deleting?.name}</strong> {t("مطمئن هستید؟", "permanently?")}
        </p>
        <div className="row">
          <Button variant="danger" onClick={() => void confirmDelete()}>
            {t("حذف", "Delete")}
          </Button>
          <Button variant="secondary" onClick={() => setDeleting(null)}>
            {t("انصراف", "Cancel")}
          </Button>
        </div>
      </Dialog>
    </div>
  );
}
