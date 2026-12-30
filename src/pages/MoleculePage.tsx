import { Canvas } from "@react-three/fiber";
import * as echarts from "echarts";
import { Download, ExternalLink, Minus, Plus } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ChemicalFormula, SkeletalFormula } from "../components/chemistry/SkeletalFormula";
import { MoleculeScene, elementLegend, type MoleculeRepresentation } from "../components/three/MoleculeScene";
import { Badge, Button, Field, Input, SwitchRow } from "../components/ui";
import {
  MOLECULE_PRESETS,
  formulaFromAtoms,
  graphMetrics,
  massFromAtoms,
  massFromFormula,
  type MoleculePreset,
} from "../features/molecules";
import { engineCall } from "../services/engine";
import { fetchPubChemProperties, pubchemBase, type PubChemProperties } from "../services/pubchem";
import { useApp } from "../store/app-store";
import type { MoleculeData } from "../types";
import { downloadText, formatNumber } from "../utils/format";

interface RadarAxis {
  name: string;
  max: number;
  value: number;
  raw: number;
}

function ceilTo(value: number, step: number, min: number): number {
  return Math.max(min, Math.ceil(Math.max(0, value) / step) * step);
}

/** Structural-property radar (QGen-style physicochemical panel) driven by real graph/PubChem data. */
function StructureRadar({ axes }: { axes: RadarAxis[] }) {
  const { resolvedTheme, t } = useApp();
  const ref = useRef<HTMLDivElement | null>(null);
  const chartRef = useRef<echarts.ECharts | null>(null);
  const themeRef = useRef<string>("");

  useEffect(() => {
    if (!ref.current) return;
    if (!chartRef.current || themeRef.current !== resolvedTheme) {
      chartRef.current?.dispose();
      chartRef.current = echarts.init(ref.current, resolvedTheme === "dark" ? "dark" : undefined);
      themeRef.current = resolvedTheme;
    }
    const chart = chartRef.current;
    const nameColor = resolvedTheme === "dark" ? "#c7d2e0" : "#43566b";
    chart.setOption(
      {
        animation: false,
        tooltip: {
          trigger: "item",
          formatter: (params: unknown) => {
            const p = params as { name?: string };
            const rows = axes.map((axis) => `${axis.name}: <b>${axis.raw}</b>`).join("<br/>");
            return `<b>${p.name ?? ""}</b><br/>${rows}`;
          },
        },
        radar: {
          indicator: axes.map((axis) => ({ name: axis.name, max: axis.max })),
          center: ["50%", "52%"],
          radius: "66%",
          axisName: { color: nameColor, fontSize: 11 },
          splitLine: { lineStyle: { color: "rgba(52,211,153,0.28)" } },
          splitArea: {
            areaStyle: { color: ["rgba(52,211,153,0.05)", "rgba(52,211,153,0.0)"] },
          },
          axisLine: { lineStyle: { color: "rgba(52,211,153,0.22)" } },
        },
        series: [
          {
            name: t("نمای ساختاری", "Structure profile"),
            type: "radar",
            symbolSize: 4,
            lineStyle: { width: 2, color: "#34d399" },
            itemStyle: { color: "#34d399", borderColor: "#052e22", borderWidth: 1 },
            areaStyle: { color: "rgba(52,211,153,0.22)" },
            data: [{ name: t("مولکول فعلی", "Current molecule"), value: axes.map((axis) => axis.value) }],
          },
        ],
      },
      true,
    );
    const resize = (): void => chart.resize();
    const observer = new ResizeObserver(resize);
    observer.observe(ref.current);
    chart.resize();
    return () => observer.disconnect();
  }, [axes, resolvedTheme, t]);

  useEffect(() => {
    return () => {
      chartRef.current?.dispose();
      chartRef.current = null;
    };
  }, []);

  return <div ref={ref} style={{ width: "100%", height: 236 }} role="img" aria-label={t("نمودار راداری خواص ساختاری", "Structural radar chart")} />;
}

export function MoleculePage() {
  const { t, pushToast, moleculeCid, page } = useApp();
  const [molecule, setMolecule] = useState<MoleculeData>(MOLECULE_PRESETS[0].molecule);
  const [presetId, setPresetId] = useState(MOLECULE_PRESETS[0].id);
  const [cidInput, setCidInput] = useState("");
  const [representation, setRepresentation] = useState<MoleculeRepresentation>("ball-stick");
  const [autoRotate, setAutoRotate] = useState(true);
  const [loading, setLoading] = useState(false);
  const [viewMode, setViewMode] = useState<"3d" | "2d">("3d");
  const [skeletal, setSkeletal] = useState<MoleculeData>(MOLECULE_PRESETS[0].molecule);
  const [skeletalLoading, setSkeletalLoading] = useState(false);
  const [selectedCid, setSelectedCid] = useState<number | null>(MOLECULE_PRESETS[0].cid);

  const selectedCidRef = useRef<number | null>(MOLECULE_PRESETS[0].cid);
  selectedCidRef.current = selectedCid;

  useEffect(() => {
    try {
      const raw = window.localStorage.getItem("scl-active-molecule");
      if (raw) {
        const parsed = JSON.parse(raw) as { cid?: number };
        if (parsed.cid) setSelectedCid(parsed.cid);
      }
    } catch {
      /* localStorage unavailable */
    }
  }, []);
  const [formulaText, setFormulaText] = useState(MOLECULE_PRESETS[0].formula);
  const [pubchemProps, setPubchemProps] = useState<PubChemProperties | null>(null);
  const [zoom2d, setZoom2d] = useState(1);
  const stageRef = useRef<HTMLDivElement | null>(null);

  const loadExtras = useCallback(async (cid: number | null): Promise<void> => {
    if (!cid) {
      setPubchemProps(null);
      return;
    }
    setSkeletalLoading(true);
    try {
      const [propsResult, molecule2d] = await Promise.all([
        fetchPubChemProperties(cid).catch(() => null),
        engineCall<{ molecule: MoleculeData | null }>("pubchem.molecule", {
          identifier: String(cid),
          input_type: "cid",
          record_type: "2d",
        })
          .then((data) => data.molecule)
          .catch(() => null),
      ]);
      setPubchemProps(propsResult);
      if (molecule2d && molecule2d.atoms.length > 0) {
        setSkeletal(molecule2d);
        if (propsResult?.formula) setFormulaText(propsResult.formula);
      }
      if (propsResult?.iupac) {
        const iupac = propsResult.iupac;
        setMolecule((prev) => (prev.cid === cid ? { ...prev, title: iupac } : prev));
      }
    } finally {
      setSkeletalLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadExtras(MOLECULE_PRESETS[0].cid);
  }, [loadExtras]);

  const fetchByCid = async (cid: string): Promise<void> => {
    if (!cid.trim()) return;
    setLoading(true);
    try {
      const data = await engineCall<{ molecule: MoleculeData | null }>("pubchem.molecule", {
        identifier: cid.trim(),
        input_type: "cid",
      });
      if (!data.molecule || data.molecule.atoms.length === 0) throw new Error(t("ساختار سه‌بعدی برای این CID پیدا نشد", "No 3D structure found for this CID"));
      setMolecule({
        ...data.molecule,
        cid: /^\d+$/.test(cid.trim()) ? Number(cid.trim()) : (data.molecule.cid ?? null),
        formula: data.molecule.formula ?? formulaFromAtoms(data.molecule.atoms),
      });
      setSkeletal(data.molecule);
      setPresetId("");
      setViewMode("3d");
      setZoom2d(1);
      const numericCid = /^\d+$/.test(cid.trim()) ? Number(cid.trim()) : (data.molecule.cid ?? null);
      setSelectedCid(numericCid);
      setFormulaText(data.molecule.formula ?? formulaFromAtoms(data.molecule.atoms));
      void loadExtras(numericCid);
      pushToast(t("ساختار مولکول دریافت شد", "Molecule structure loaded"), data.molecule.title || `CID ${cid}`);
    } catch (err) {
      pushToast(t("دریافت مولکول ناموفق بود", "Molecule fetch failed"), err instanceof Error ? err.message : String(err), "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (moleculeCid) {
      setCidInput(moleculeCid);
      void fetchByCid(moleculeCid);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [moleculeCid]);

  // Kept mounted: when returning to this page, pick up a molecule staged in
  // localStorage by the assistant/PubChem page since the last visit.
  useEffect(() => {
    if (page !== "molecule") return;
    try {
      const raw = window.localStorage.getItem("scl-active-molecule");
      if (!raw) return;
      const parsed = JSON.parse(raw) as { cid?: number };
      const cid = Number(parsed?.cid);
      if (cid && cid !== selectedCidRef.current) void fetchByCid(String(cid));
    } catch {
      /* localStorage unavailable or malformed */
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page]);

  const selectPreset = (preset: MoleculePreset): void => {
    setPresetId(preset.id);
    setMolecule({ ...preset.molecule, cid: preset.cid, formula: preset.formula });
    setSkeletal(preset.molecule);
    setFormulaText(preset.formula);
    setSelectedCid(preset.cid);
    setZoom2d(1);
    setPubchemProps(null);
    void loadExtras(preset.cid);
  };

  const metrics = useMemo(() => graphMetrics(molecule), [molecule]);
  const selectedPreset = MOLECULE_PRESETS.find((preset) => preset.id === presetId);
  const shownFormula = formulaText || formulaFromAtoms(molecule.atoms);
  const molarMass =
    pubchemProps?.molarMass ?? selectedPreset?.molarMass ?? massFromFormula(shownFormula) ?? massFromAtoms(molecule.atoms);
  const hbd = pubchemProps?.hbd ?? metrics.hbd;
  const hba = pubchemProps?.hba ?? metrics.hba;
  const heavy = pubchemProps?.heavy ?? metrics.heavy;

  useEffect(() => {
    try {
      if (selectedCid) {
        window.localStorage.setItem(
          "scl-active-molecule",
          JSON.stringify({ cid: selectedCid, title: molecule.title, formula: shownFormula, molar_mass: molarMass }),
        );
      } else {
        window.localStorage.removeItem("scl-active-molecule");
      }
    } catch {
      return;
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedCid, molecule.title, shownFormula, molarMass]);

  const legend = useMemo(() => {
    const colors = new Map(elementLegend().map((item) => [item.element, item.color]));
    const used = Array.from(new Set(molecule.atoms.map((atom) => atom.element)));
    return used.map((element) => ({ element, color: colors.get(element) ?? "#94a3b8" }));
  }, [molecule.atoms]);

  const radarAxes: RadarAxis[] = [
    { name: t("اتم سنگین", "Heavy atoms"), max: ceilTo(heavy, 5, 5), value: heavy, raw: heavy },
    { name: t("پیوندها", "Bonds"), max: ceilTo(metrics.bonds, 5, 5), value: metrics.bonds, raw: metrics.bonds },
    { name: t("دهنده H", "H-bond donors"), max: ceilTo(hbd, 1, 2), value: hbd, raw: hbd },
    { name: t("گیرنده H", "H-bond acceptors"), max: ceilTo(hba, 2, 4), value: hba, raw: hba },
    { name: t("حلقه‌ها", "Rings"), max: ceilTo(metrics.rings, 1, 2), value: metrics.rings, raw: metrics.rings },
    { name: t("شاخه‌ها", "Branch points"), max: ceilTo(metrics.branches, 1, 2), value: metrics.branches, raw: metrics.branches },
  ];

  const reps: Array<{ key: MoleculeRepresentation; fa: string; en: string }> = [
    { key: "ball-stick", fa: "توپی و میله‌ای", en: "Ball & stick" },
    { key: "spacefill", fa: "پرکننده فضا", en: "Space-filling" },
    { key: "stick", fa: "میله‌ای", en: "Stick" },
  ];

  const paramRows: Array<{ label: string; value: string }> = pubchemProps
    ? [
        { label: t("جرم دقیق", "Exact mass"), value: pubchemProps.exactMass !== null ? `${formatNumber(pubchemProps.exactMass, 4)} Da` : "" },
        { label: t("جرم مونوایزوتوپیک", "Monoisotopic mass"), value: pubchemProps.monoisotopicMass !== null ? `${formatNumber(pubchemProps.monoisotopicMass, 4)} Da` : "" },
        { label: t("پیچیدگی ساختار", "Complexity"), value: pubchemProps.complexity !== null ? formatNumber(pubchemProps.complexity, 1) : "" },
        { label: t("بار کلی", "Charge"), value: pubchemProps.charge !== null ? String(pubchemProps.charge) : "" },
        { label: t("واحدهای کووالانسی", "Covalent units"), value: pubchemProps.covalentUnits !== null ? String(pubchemProps.covalentUnits) : "" },
        { label: t("اتم‌های ایزوتوپ", "Isotope atoms"), value: pubchemProps.isotopeAtoms !== null ? String(pubchemProps.isotopeAtoms) : "" },
        { label: t("مراکز استریو اتمی", "Atom stereo centers"), value: pubchemProps.atomStereoCount !== null ? String(pubchemProps.atomStereoCount) : "" },
        { label: t("استریو تعریف‌شده اتم", "Defined atom stereo"), value: pubchemProps.definedAtomStereoCount !== null ? String(pubchemProps.definedAtomStereoCount) : "" },
        { label: t("استریو تعریف‌نشده اتم", "Undefined atom stereo"), value: pubchemProps.undefinedAtomStereoCount !== null ? String(pubchemProps.undefinedAtomStereoCount) : "" },
        { label: t("استریو پیوند", "Bond stereo"), value: pubchemProps.bondStereoCount !== null ? String(pubchemProps.bondStereoCount) : "" },
        { label: t("استریو پیوند تعریف‌شده", "Defined bond stereo"), value: pubchemProps.definedBondStereoCount !== null ? String(pubchemProps.definedBondStereoCount) : "" },
        { label: t("استریو پیوند تعریف‌نشده", "Undefined bond stereo"), value: pubchemProps.undefinedBondStereoCount !== null ? String(pubchemProps.undefinedBondStereoCount) : "" },
        { label: "SMILES", value: pubchemProps.canonicalSmiles ?? "" },
        { label: t("ایزومر SMILES", "Isomeric SMILES"), value: pubchemProps.isomericSmiles ?? "" },
        { label: "InChIKey", value: pubchemProps.inchiKey ?? "" },
        { label: "InChI", value: pubchemProps.inchi ?? "" },
      ].filter((row) => row.value !== "")
    : [];

  const stripCells: Array<{ label: string; value: React.ReactNode }> = [
    { label: t("فرمول شیمیایی", "Formula"), value: <ChemicalFormula formula={shownFormula} /> },
    {
      label: t("جرم مولی", "Molar mass"),
      value: molarMass !== null ? <span className="mono">{formatNumber(molarMass, 2)} g/mol</span> : "—",
    },
    { label: "PubChem CID", value: selectedCid !== null ? <span className="mono">{selectedCid}</span> : "—" },
    {
      label: t("سطح قطبی TPSA", "TPSA"),
      value: pubchemProps?.tpsa !== null && pubchemProps?.tpsa !== undefined ? <span className="mono">{formatNumber(pubchemProps.tpsa, 1)} Å²</span> : "—",
    },
    {
      label: "XLogP",
      value: pubchemProps?.xlogp !== null && pubchemProps?.xlogp !== undefined ? <span className="mono">{formatNumber(pubchemProps.xlogp, 1)}</span> : "—",
    },
    { label: t("دهنده پیوند H", "H-bond donors"), value: <span className="mono">{hbd}</span> },
    { label: t("گیرنده پیوند H", "H-bond acceptors"), value: <span className="mono">{hba}</span> },
    {
      label: t("اتم / پیوند", "Atoms / bonds"),
      value: (
        <span className="mono">
          {molecule.atoms.length} / {molecule.bonds.length}
        </span>
      ),
    },
  ];

  const download2dSvg = (): void => {
    const svg = stageRef.current?.querySelector<SVGSVGElement>("svg.main-skeletal");
    if (!svg) return;
    const clone = svg.cloneNode(true) as SVGSVGElement;
    clone.setAttribute("xmlns", "http://www.w3.org/2000/svg");
    clone.setAttribute("width", "1200");
    clone.setAttribute("height", "900");
    clone.setAttribute("style", "background:#04120e");
    const blob = new Blob([new XMLSerializer().serializeToString(clone)], { type: "image/svg+xml;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `${molecule.title || "molecule"}-2D.svg`;
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="page-stack">
      <div className="page-heading">
        <div>
          <h1>{t("نمایشگر مولکول", "Molecular Viewer")}</h1>
          <p>{t("ساختار واقعی دوبعدی و سه‌بعدی مولکول‌ها با داده زنده PubChem؛ بین نما جابه‌جا شوید و خواص ساختاری را ببینید.", "Real 2D and 3D molecular structures with live PubChem data; switch views and inspect structural properties.")}</p>
        </div>
        <Badge tone="info">
          {molecule.atoms.length} {t("اتم", "atoms")} · {molecule.bonds.length} {t("پیوند", "bonds")}
        </Badge>
      </div>

      <div className="card card-pad">
        <form
          className="row mt-4"
          style={{ marginTop: 0 }}
          onSubmit={(event) => {
            event.preventDefault();
            void fetchByCid(cidInput);
          }}
        >
          <div style={{ flex: "1 1 220px", maxWidth: 340 }}>
            <Field label={t("شناسه PubChem (CID)", "PubChem CID")}>
              <Input value={cidInput} onChange={(event) => setCidInput(event.target.value)} placeholder="962 · 2519 · 2244" dir="ltr" />
            </Field>
          </div>
          <Button variant="primary" type="submit" disabled={loading}>
            {loading ? t("در حال دریافت...", "Loading...") : t("دریافت ساختار سه‌بعدی", "Fetch 3D structure")}
          </Button>
          <Button
            variant="secondary"
            onClick={() => downloadText(JSON.stringify(molecule, null, 2), `${molecule.title || "molecule"}.json`, "application/json;charset=utf-8")}
          >
            <Download size={16} />
            XYZ/JSON
          </Button>
        </form>
        <div className="muted small mt-2">
          {t("نمونه: ۹۶۲ آب، ۲۵۱۹ کافئین، ۲۲۴۴ آسپرین. ساختار دوبعدی و سه‌بعدی از JSON رسمی PubChem ‏(REST) خوانده می‌شود.", "Try 962 (water), 2519 (caffeine), 2244 (aspirin). 2D/3D structures are read live from official PubChem REST JSON.")}
        </div>
      </div>

      <div className="mol-strip" aria-label={t("خواص مولکول فعلی", "Current molecule properties")}>
        {stripCells.map((cell, index) => (
          <div key={cell.label} className={`mol-strip-cell cell-${index}`}>
            <span className="mol-strip-label">{cell.label}</span>
            <span className="mol-strip-value">{cell.value}</span>
          </div>
        ))}
      </div>

      <div className="grid" style={{ gridTemplateColumns: "minmax(0, 1.5fr) minmax(300px, 0.8fr)", alignItems: "start" }}>
        <div className="scene-box mol-stage" ref={stageRef} style={{ height: 560 }}>
          {viewMode === "3d" ? (
            <Canvas frameloop={page === "molecule" ? "always" : "never"} camera={{ position: [5.2, 3.4, 6.4], fov: 45 }} dpr={[1, 2]} gl={{ antialias: true, alpha: true }}>
              <MoleculeScene molecule={molecule} representation={representation} autoRotate={autoRotate} />
            </Canvas>
          ) : (
            <div className="mol-2d-wrap">
              <div className="mol-2d-zoom" style={{ width: `${Math.round(zoom2d * 100)}%` }}>
                <SkeletalFormula molecule={skeletal} className="main-skeletal" />
              </div>
            </div>
          )}

          <div className="mol-view-toggle" role="tablist" aria-label={t("نمای دوبعدی/سه‌بعدی", "2D/3D view")}>
            <button type="button" role="tab" aria-selected={viewMode === "3d"} className={viewMode === "3d" ? "active" : ""} onClick={() => setViewMode("3d")}>
              3D
            </button>
            <button type="button" role="tab" aria-selected={viewMode === "2d"} className={viewMode === "2d" ? "active" : ""} onClick={() => setViewMode("2d")}>
              2D
            </button>
          </div>

          <div className="mol-stage-caption">
            <Badge>{molecule.title || t("مولکول", "Molecule")}</Badge>
            <span className="mono">
              <ChemicalFormula formula={shownFormula} />
            </span>
            {skeletalLoading ? <Badge tone="info">{t("در حال دریافت ساختار دوبعدی از PubChem…", "Fetching 2D structure from PubChem…")}</Badge> : null}
          </div>

          {viewMode === "2d" ? (
            <div className="mol-2d-controls">
              <button type="button" aria-label={t("بزرگ‌نمایی", "Zoom in")} onClick={() => setZoom2d((z) => Math.min(2.2, +(z + 0.2).toFixed(2)))}>
                <Plus size={15} />
              </button>
              <button type="button" aria-label={t("کوچک‌نمایی", "Zoom out")} onClick={() => setZoom2d((z) => Math.max(0.6, +(z - 0.2).toFixed(2)))}>
                <Minus size={15} />
              </button>
              <button type="button" aria-label={t("دانلود فرمول دوبعدی SVG", "Download 2D SVG")} onClick={download2dSvg}>
                <Download size={15} />
              </button>
              {selectedCid ? (
                <a
                  href={`${pubchemBase()}/compound/cid/${selectedCid}/PNG?image_size=600x600`}
                  target="_blank"
                  rel="noreferrer"
                  aria-label={t("تصویر رسمی دوبعدی PubChem", "Official PubChem 2D image")}
                  title={t("تصویر رسمی PubChem (PNG)", "Official PubChem image (PNG)")}
                >
                  <ExternalLink size={15} />
                </a>
              ) : null}
            </div>
          ) : null}
        </div>

        <div className="grid">
          <div className="card card-pad">
            <h3 className="card-title">{t("خواص فیزیکوشیمیایی", "Physicochemical properties")}</h3>
            <p className="muted small" style={{ margin: "4px 0 0" }}>
              {t("شاخص‌های استخراج‌شده از گراف ساختار؛ TPSA و XLogP مستقیم از PubChem.", "Indices derived from the structure graph; TPSA and XLogP come straight from PubChem.")}
            </p>
            <StructureRadar axes={radarAxes} />
            <div className="kv-grid" style={{ marginTop: 4 }}>
              <div className="kv-item">
                <div className="kv-key">{t("اتم سنگین", "Heavy atoms")}</div>
                <div className="kv-value mono">{heavy}</div>
              </div>
              <div className="kv-item">
                <div className="kv-key">{t("اتم‌های ناهمگون", "Heteroatoms")}</div>
                <div className="kv-value mono">{metrics.hetero}</div>
              </div>
              <div className="kv-item">
                <div className="kv-key">TPSA</div>
                <div className="kv-value mono">{pubchemProps?.tpsa !== null && pubchemProps?.tpsa !== undefined ? `${formatNumber(pubchemProps.tpsa, 1)} Å²` : "—"}</div>
              </div>
              <div className="kv-item">
                <div className="kv-key">XLogP</div>
                <div className="kv-value mono">{pubchemProps?.xlogp !== null && pubchemProps?.xlogp !== undefined ? formatNumber(pubchemProps.xlogp, 1) : "—"}</div>
              </div>
              <div className="kv-item">
                <div className="kv-key">{t("حلقه‌ها", "Rings")}</div>
                <div className="kv-value mono">{metrics.rings}</div>
              </div>
              <div className="kv-item">
                <div className="kv-key">{t("پیوند چرخان", "Rotatable bonds")}</div>
                <div className="kv-value mono">{pubchemProps?.rotatable ?? "—"}</div>
              </div>
            </div>
            {paramRows.length > 0 ? (
              <div className="mol-params">
                <div className="mol-params-title">{t("همه پارامترهای PubChem (JSON)", "All PubChem parameters (JSON)")}</div>
                {paramRows.map((row) => (
                  <div key={row.label} className="mol-param-row">
                    <span className="k">{row.label}</span>
                    <span className="v mono" dir="ltr">{row.value}</span>
                  </div>
                ))}
              </div>
            ) : null}
          </div>

          <div className="card card-pad">
            <h3 className="card-title">{t("مدل نمایش سه‌بعدی", "3D representation")}</h3>
            <div className="row">
              {reps.map((rep) => (
                <Button key={rep.key} variant={representation === rep.key ? "primary" : "secondary"} size="sm" onClick={() => setRepresentation(rep.key)}>
                  {t(rep.fa, rep.en)}
                </Button>
              ))}
            </div>
            <SwitchRow label={t("چرخش خودکار", "Auto-rotate")} checked={autoRotate} onChange={setAutoRotate} />
            <div className="muted small mt-2">{t("برای چرخش بکشید، برای زوم اسکرول کنید.", "Drag to rotate, scroll to zoom.")}</div>
          </div>

          <div className="card card-pad">
            <h3 className="card-title">{t("راهنمای عناصر", "Element legend")}</h3>
            <div className="row">
              {legend.map((item) => (
                <span key={item.element} className="row" style={{ gap: 6 }}>
                  <span style={{ width: 14, height: 14, borderRadius: "50%", background: item.color, border: "1px solid var(--border-strong)", display: "inline-block" }} />
                  <span className="mono">{item.element}</span>
                </span>
              ))}
            </div>
          </div>
        </div>
      </div>

      <div className="card card-pad">
        <div className="row-between">
          <div className="row" style={{ gap: 14 }}>
            <span className="mol-count-big">{MOLECULE_PRESETS.length}</span>
            <div>
              <h3 className="card-title" style={{ margin: 0 }}>{t("مولکول‌های آماده", "Ready molecules")}</h3>
              <p className="muted small" style={{ margin: "3px 0 0" }}>
                {t("فرمول دوبعدی هر مولکول؛ برای مشاهده سه‌بعدی روی کارت کلیک کنید.", "Each card shows the 2D formula; click to view it in 3D.")}
              </p>
            </div>
          </div>
          <Button
            variant="primary"
            disabled={!selectedCid || loading}
            onClick={() => selectedCid !== null && void fetchByCid(String(selectedCid))}
          >
            {t("دریافت ساختار سه‌بعدی واقعی از PubChem", "Fetch real 3D structure from PubChem")}
          </Button>
        </div>
        <div className="mol-card-row mt-4">
          {MOLECULE_PRESETS.map((preset) => (
            <button
              key={preset.id}
              type="button"
              className={`mol-card ${presetId === preset.id ? "selected" : ""}`}
              onClick={() => selectPreset(preset)}
            >
              <span className="mol-card-thumb">
                <SkeletalFormula molecule={preset.molecule} />
              </span>
              <span className="mol-card-name">{t(preset.nameFa, preset.nameEn)}</span>
              <span className="mol-card-formula">
                <ChemicalFormula formula={preset.formula} />
              </span>
              <span className="mol-card-meta mono" dir="ltr">
                {formatNumber(preset.molarMass, 2)} g/mol · CID {preset.cid}
              </span>
            </button>
          ))}
        </div>
      </div>

      <div className="card card-pad">
        <h3 className="card-title">{t("مختصات اتم‌ها", "Atom coordinates")}</h3>
        <div className="table-wrap" style={{ maxHeight: 280, overflowY: "auto" }}>
          <table className="data-table" style={{ minWidth: 0 }}>
            <thead>
              <tr>
                <th>#</th>
                <th>{t("عنصر", "Element")}</th>
                <th>X</th>
                <th>Y</th>
                <th>Z</th>
              </tr>
            </thead>
            <tbody>
              {molecule.atoms.map((atom, index) => (
                <tr key={index}>
                  <td className="mono">{index + 1}</td>
                  <td className="mono">{atom.element}</td>
                  <td className="mono">{formatNumber(atom.x, 3)}</td>
                  <td className="mono">{formatNumber(atom.y, 3)}</td>
                  <td className="mono">{formatNumber(atom.z, 3)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
