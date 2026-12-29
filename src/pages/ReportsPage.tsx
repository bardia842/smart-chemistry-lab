import { FileText, FileSpreadsheet, Image as ImageIcon, Printer } from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { TitrationChart } from "../components/charts/TitrationChart";
import { Button, Field, Select, Spinner } from "../components/ui";
import { engineCall, engineCallToPath, isTauriRuntime } from "../services/engine";
import { useApp } from "../store/app-store";
import type { ExperimentContext, ExperimentDetail, ExperimentSummary, LabResult, TitrationCurve } from "../types";
import { downloadBlob, downloadText, formatNumber } from "../utils/format";

type ReportKind = "json" | "csv" | "excel" | "pdf" | "chartpng" | "markdown";

function normalizePoints(detail: ExperimentDetail): Array<[number, number]> {
  if (!Array.isArray(detail.points)) return [];
  return detail.points
    .map((point) => {
      if (Array.isArray(point)) return [Number(point[0]), Number(point[1])] as [number, number];
      return [Number(point.volume_ml), Number(point.ph)] as [number, number];
    })
    .filter((point) => Number.isFinite(point[0]) && Number.isFinite(point[1]));
}

function buildMarkdown(context: ExperimentContext, points: Array<[number, number]>, title: string): string {
  const lines = [
    `# ${title}`,
    "",
    "## مشخصات آزمایش",
    "",
    `- اسید: **${context.acid_name ?? "—"}** (${formatNumber(Number(context.acid_concentration ?? 0), 4)} mol/L, ${formatNumber(Number(context.acid_volume_ml ?? 0), 2)} mL)`,
    `- باز: **${context.base_name ?? "—"}** (${formatNumber(Number(context.base_concentration ?? 0), 4)} mol/L)`,
    `- شناساگر: ${context.indicator ?? "—"}`,
    `- دما: ${formatNumber(Number(context.temperature_c ?? 25), 1)} °C`,
    "",
    "## نتایج موتور شیمی",
    "",
    `- pH فعلی: **${formatNumber(Number(context.measured_ph ?? (points.length ? points[points.length - 1][1] : 0)), 3)}**`,
    `- حجم هم‌ارزی: **${formatNumber(Number(context.equivalence_volume_ml ?? 0), 3)} mL**`,
    `- حجم باز افزوده‌شده: **${formatNumber(Number(context.base_volume_ml ?? 0), 3)} mL**`,
   "",
    "## نقاط اندازه‌گیری",
    "",
    "| حجم (mL) | pH |",
    "| --- | --- |",
    ...points.map((point) => `| ${formatNumber(point[0], 4)} | ${formatNumber(point[1], 4)} |`),
    "",
    "تهیه‌شده توسط Smart Chemistry Lab — محاسبات pH از موتور علمی Python انجام شده است.",
  ];
  return lines.join("\n");
}

function chartPngBlob(curve: TitrationCurve): Promise<Blob | null> {
  return new Promise((resolve) => {
    const canvas = document.createElement("canvas");
    canvas.width = 1400;
    canvas.height = 820;
    const ctx = canvas.getContext("2d");
    if (!ctx) {
      resolve(null);
      return;
    }
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.strokeStyle = "#cbd5e1";
    ctx.lineWidth = 1;
    const left = 110;
    const right = 60;
    const top = 70;
    const bottom = 90;
    const plotW = canvas.width - left - right;
    const plotH = canvas.height - top - bottom;
    const maxV = Math.max(...curve.volumes, curve.equivalence_ml * 1.2, 1);
    for (let i = 0; i <= 14; i += 1) {
      const y = top + plotH - (i / 14) * plotH;
      ctx.beginPath();
      ctx.moveTo(left, y);
      ctx.lineTo(left + plotW, y);
      ctx.stroke();
      ctx.fillStyle = "#475569";
      ctx.font = "22px Arial";
      ctx.textAlign = "right";
      ctx.fillText(String(i), left - 14, y + 7);
    }
    for (let i = 0; i <= 5; i += 1) {
      const x = left + (i / 5) * plotW;
      ctx.beginPath();
      ctx.moveTo(x, top);
      ctx.lineTo(x, top + plotH);
      ctx.stroke();
      ctx.fillStyle = "#475569";
      ctx.textAlign = "center";
      ctx.fillText(((maxV * i) / 5).toFixed(1), x, top + plotH + 34);
    }
    ctx.strokeStyle = "#0d9488";
    ctx.lineWidth = 4;
    ctx.beginPath();
    curve.volumes.forEach((volume, index) => {
      const x = left + (volume / maxV) * plotW;
      const y = top + plotH - (curve.ph[index] / 14) * plotH;
      if (index === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.stroke();
    const eqX = left + (curve.equivalence_ml / maxV) * plotW;
    ctx.strokeStyle = "#dc2626";
    ctx.setLineDash([10, 8]);
    ctx.beginPath();
    ctx.moveTo(eqX, top);
    ctx.lineTo(eqX, top + plotH);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = "#0f172a";
    ctx.font = "bold 30px Arial";
    ctx.textAlign = "center";
    ctx.fillText("Titration Curve — Smart Chemistry Lab", canvas.width / 2, 42);
    ctx.font = "22px Arial";
    ctx.fillText("Base added (mL)", canvas.width / 2, canvas.height - 24);
    canvas.toBlob((blob) => resolve(blob), "image/png");
  });
}

export function ReportsPage() {
  const { t, pushToast, labRefreshKey } = useApp();
  const [context, setContext] = useState<ExperimentContext>({});
  const [curve, setCurve] = useState<TitrationCurve | null>(null);
  const [points, setPoints] = useState<Array<[number, number]>>([]);
  const [experiments, setExperiments] = useState<ExperimentSummary[]>([]);
  const [sourceId, setSourceId] = useState<string>("current");
  const [loading, setLoading] = useState(true);

  const loadCurrent = useCallback(async () => {
    setLoading(true);
    try {
      const [labData, historyData] = await Promise.all([
        engineCall<LabResult>("lab.state"),
        engineCall<{ experiments: ExperimentSummary[] }>("history.list"),
      ]);
      setCurve(labData.curve);
      setExperiments(historyData.experiments);
      const measurements = Array.isArray(labData.state.measurements)
        ? labData.state.measurements.map((m) => {
            if (Array.isArray(m)) return [Number(m[0]), Number(m[1])] as [number, number];
            return [Number(m.volume_ml), Number(m.ph)] as [number, number];
          })
        : [];
      setPoints(measurements);
      setContext({
        acid_name: labData.state.acid_name,
        acid_concentration: Number(context.acid_concentration ?? 0) || undefined,
        measured_ph: labData.state.ph,
        equivalence_volume_ml: labData.state.equivalence_ml,
        base_volume_ml: labData.state.added_ml,
        indicator: labData.state.indicator,
        temperature_c: labData.state.temperature_c,
      });
      const dashboard = await engineCall<{ context: ExperimentContext }>("dashboard");
      setContext(dashboard.context);
    } catch (err) {
      pushToast(t("بارگذاری گزارش ناموفق بود", "Report load failed"), err instanceof Error ? err.message : String(err), "error");
    } finally {
      setLoading(false);
    }
  }, [pushToast, t]);

  useEffect(() => {
    void loadCurrent();
  }, [loadCurrent, labRefreshKey]);

  useEffect(() => {
    if (sourceId === "current") {
      void loadCurrent();
      return;
    }
    let cancelled = false;
    async function loadHistory(): Promise<void> {
      setLoading(true);
      try {
        const detail = await engineCall<ExperimentDetail>("history.get", { id: Number(sourceId) });
        if (cancelled) return;
        const normalized = normalizePoints(detail);
        setContext(detail.context);
        setPoints(normalized);
        setCurve({
          volumes: normalized.map((p) => p[0]),
          ph: normalized.map((p) => p[1]),
          equivalence_ml: Number(detail.context.equivalence_volume_ml ?? 0),
          equivalence_ph: normalized.length ? normalized[normalized.length - 1][1] : 7,
        });
      } catch (err) {
        if (!cancelled) pushToast(t("بارگذاری آزمایش ناموفق بود", "Experiment load failed"), err instanceof Error ? err.message : String(err), "error");
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    void loadHistory();
    return () => {
      cancelled = true;
    };
  }, [sourceId, loadCurrent, pushToast, t]);

  const markdown = useMemo(
    () => buildMarkdown(context, points, sourceId === "current" ? t("گزارش آزمایش تیتراسیون", "Titration experiment report") : t("گزارش آزمایش ذخیره‌شده", "Saved experiment report")),
    [context, points, sourceId, t],
  );

  const csvText = useMemo(
    () => ["volume_ml,ph", ...points.map((point) => `${point[0].toFixed(4)},${point[1].toFixed(4)}`)].join("\n"),
    [points],
  );

  const exportKind = async (kind: ReportKind): Promise<void> => {
    const stamp = new Date().toISOString().slice(0, 10);
    const baseName = `smart-chemistry-report-${stamp}`;
    if (kind === "pdf" && !isTauriRuntime()) {
      window.print();
      return;
    }
    if (kind === "chartpng") {
      if (!curve) return;
      const blob = await chartPngBlob(curve);
      if (blob) downloadBlob(blob, `${baseName}.png`);
      pushToast(t("نمودار PNG دانلود شد", "Chart PNG downloaded"));
      return;
    }
    if (!isTauriRuntime()) {
      if (kind === "markdown") downloadText(markdown, `${baseName}.md`, "text/markdown;charset=utf-8");
      else if (kind === "csv") downloadText(csvText, `${baseName}.csv`, "text/csv;charset=utf-8");
      else if (kind === "json")
        downloadText(JSON.stringify({ context, points, exported_at: new Date().toISOString() }, null, 2), `${baseName}.json`, "application/json;charset=utf-8");
      else if (kind === "excel")
        downloadText(csvText, `${baseName}.csv`, "text/csv;charset=utf-8");
      pushToast(t("خروجی دانلود شد", "Export downloaded"), kind === "excel" ? t("در مرورگر، Excel به‌صورت CSV دانلود شد؛ نسخه دسکتاپ XLSX واقعی می‌سازد.", "In browser Excel downloads as CSV; desktop builds real XLSX.") : undefined);
      return;
    }
    try {
      const extension = kind === "excel" ? "xlsx" : kind === "markdown" ? "md" : kind;
      if (sourceId === "current") {
        const result = await engineCallToPath<{ path?: string }>("reports.export", { kind, ai_summary: "" }, `${baseName}.${extension}`);
        pushToast(t("خروجی ساخته شد", "Export created"), result.path ?? `${baseName}.${extension}`);
      } else {
        const result = await engineCallToPath<{ path?: string }>("reports.exportHistory", { kind, id: Number(sourceId) }, `${baseName}.${extension}`);
        pushToast(t("خروجی ساخته شد", "Export created"), result.path ?? `${baseName}.${extension}`);
      }
    } catch (err) {
      pushToast(t("خروجی ناموفق بود", "Export failed"), err instanceof Error ? err.message : String(err), "error");
    }
  };

  if (loading) return <Spinner />;

  return (
    <div className="page-stack">
      <div className="page-heading">
        <div>
          <h1>{t("گزارش و خروجی", "Reports & Exports")}</h1>
          <p>{t("پیش‌نمایش گزارش آزمایش و خروجی واقعی JSON، CSV، Excel، PDF، Markdown و تصویر نمودار.", "Experiment report preview with real JSON, CSV, Excel, PDF, Markdown and chart image exports.")}</p>
        </div>
        <div style={{ minWidth: 260 }}>
          <Field label={t("منبع گزارش", "Report source")}>
            <Select value={sourceId} onChange={(event) => setSourceId(event.target.value)}>
              <option value="current">{t("آزمایش فعلی", "Current experiment")}</option>
              {experiments.map((exp) => (
                <option key={exp.id} value={exp.id}>
                  {exp.name}
                </option>
              ))}
            </Select>
          </Field>
        </div>
      </div>

      <div className="card card-pad no-print">
        <h3 className="card-title">
          <FileText size={18} />
          {t("خروجی‌ها", "Exports")}
        </h3>
        <div className="row">
          <Button variant="primary" onClick={() => void exportKind("markdown")}>
            Markdown
          </Button>
          <Button variant="secondary" onClick={() => void exportKind("json")}>
            JSON
          </Button>
          <Button variant="secondary" onClick={() => void exportKind("csv")}>
            CSV
          </Button>
          <Button variant="secondary" onClick={() => void exportKind("excel")}>
            <FileSpreadsheet size={16} />
            Excel (XLSX)
          </Button>
          <Button variant="secondary" onClick={() => void exportKind("pdf")}>
            <Printer size={16} />
            PDF
          </Button>
          <Button variant="secondary" onClick={() => void exportKind("chartpng")}>
            <ImageIcon size={16} />
            PNG {t("نمودار", "chart")}
          </Button>
        </div>
        <div className="muted small mt-4">
          {t("در نسخه دسکتاپ، فایل‌ها با موتور Python در پوشه exports داده برنامه ساخته می‌شوند. در مرورگر PDF از چاپ گزارش و PNG از نمودار تولید می‌شود.", "On desktop, files are created by the Python engine in the app exports folder. In browser, PDF uses report printing and PNG is generated from the chart.")}
        </div>
      </div>

      {curve ? (
        <div className="card card-pad">
          <h3 className="card-title">{t("نمودار گزارش", "Report chart")}</h3>
          <TitrationChart curve={curve} tall />
        </div>
      ) : null}

      <div className="report-preview">
        <ReactMarkdown remarkPlugins={[remarkGfm]}>{markdown}</ReactMarkdown>
      </div>
    </div>
  );
}
