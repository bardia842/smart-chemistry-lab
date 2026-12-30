import { Canvas } from "@react-three/fiber";
import { Droplets, RotateCcw, Save, Target } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { LabScene } from "../components/three/LabScene";
import { TitrationChart } from "../components/charts/TitrationChart";
import { Dropdown } from "../components/ui/Dropdown";
import { Badge, Button, Field, Input, SliderRow, Spinner, SwitchRow } from "../components/ui";
import { engineCall } from "../services/engine";
import { useApp } from "../store/app-store";
import type { LabResult, MaterialRecord } from "../types";
import { phZoneColor } from "../utils/color";
import { formatNumber } from "../utils/format";

function protonsFor(material: MaterialRecord): number {
  const text = `${material.name} ${material.formula}`.toLowerCase();
  if (text.includes("h3po4") || text.includes("phosphoric")) return 3;
  if (text.includes("h2so4") || text.includes("sulfuric")) return 2;
  return 1;
}

function hydroxidesFor(material: MaterialRecord): number {
  const text = `${material.name} ${material.formula}`.toLowerCase();
  if (text.includes("ca(oh)2") || text.includes("ba(oh)2") || text.includes("calcium hydroxide") || text.includes("barium hydroxide")) return 2;
  return 1;
}

function acidSpec(material: MaterialRecord, concentration: number, volumeMl: number) {
  return {
    name: material.name,
    concentration,
    volume_ml: volumeMl,
    kind: material.ka ? "weak" : "strong",
    kas: material.ka ? [material.ka] : [],
    protons: protonsFor(material),
  };
}

function baseSpec(material: MaterialRecord, concentration: number) {
  return {
    name: material.name,
    concentration,
    kind: material.kb ? "weak" : "strong",
    kb: material.kb ?? null,
    hydroxides: hydroxidesFor(material),
  };
}

export function VirtualLabPage() {
  const { t, pushToast, bumpLabRefresh, page } = useApp();
  const [materials, setMaterials] = useState<MaterialRecord[]>([]);
  const [result, setResult] = useState<LabResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [dispensing, setDispensing] = useState(false);
  const timer = useRef<number | null>(null);
  const loadRef = useRef<(() => Promise<void>) | null>(null);

  const [acidId, setAcidId] = useState<number | null>(null);
  const [baseId, setBaseId] = useState<number | null>(null);
  const [acidConc, setAcidConc] = useState(0.1);
  const [acidVol, setAcidVol] = useState(25);
  const [baseConc, setBaseConc] = useState(0.1);
  const [indicator, setIndicator] = useState("universal");
  const [temperature, setTemperature] = useState(25);
  const [stirrerOn, setStirrerOn] = useState(false);
  const [hotplateOn, setHotplateOn] = useState(false);
  const [addVolume, setAddVolume] = useState(1);
  const [experimentName, setExperimentName] = useState("");

  const acidMaterial = materials.find((m) => m.id === acidId) ?? materials.find((m) => m.is_acid) ?? materials[0];
  const baseMaterial = materials.find((m) => m.id === baseId) ?? materials.find((m) => m.is_base);

  const flashDispensing = useCallback(() => {
    setDispensing(true);
    if (timer.current) window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => setDispensing(false), 1200);
  }, []);

  useEffect(() => {
    return () => {
      if (timer.current) window.clearTimeout(timer.current);
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    async function load(): Promise<void> {
      setLoading(true);
      try {
        const [materialsData, labData] = await Promise.all([
          engineCall<{ materials: MaterialRecord[] }>("materials.list"),
          engineCall<LabResult>("lab.state"),
        ]);
        if (cancelled) return;
        setMaterials(materialsData.materials);
        setResult(labData);
        const firstAcid = materialsData.materials.find((m) => m.is_acid) ?? materialsData.materials[0];
        const firstBase = materialsData.materials.find((m) => m.is_base);
        const matchedAcid = materialsData.materials.find((m) => m.name === labData.state.acid_name) ?? firstAcid;
        const matchedBase = materialsData.materials.find((m) => m.name === labData.state.base_name) ?? firstBase;
        if (matchedAcid) setAcidId(matchedAcid.id);
        if (matchedBase) setBaseId(matchedBase.id);
        setIndicator(labData.state.indicator);
        setTemperature(labData.state.temperature_c);
        setStirrerOn(labData.state.stirrer_on);
        setHotplateOn(labData.state.hotplate_on);
        try {
          const rawPreset = window.localStorage.getItem("scl-lab-preset");
          if (rawPreset) {
            window.localStorage.removeItem("scl-lab-preset");
            const preset = JSON.parse(rawPreset) as {
              acidId?: number | null;
              baseId?: number | null;
              acidConc?: number;
              acidVol?: number;
              baseConc?: number;
              indicator?: string;
              addBaseMl?: number;
            };
            const pAcid = materialsData.materials.find((m) => m.id === preset.acidId) ?? matchedAcid;
            const pBase = materialsData.materials.find((m) => m.id === preset.baseId) ?? matchedBase;
            if (pAcid && pBase) {
              const aConc = preset.acidConc ?? 0.1;
              const aVol = preset.acidVol ?? 25;
              const bConc = preset.baseConc ?? 0.1;
              const ind = preset.indicator ?? labData.state.indicator;
              setAcidId(pAcid.id);
              setBaseId(pBase.id);
              setAcidConc(aConc);
              setAcidVol(aVol);
              setBaseConc(bConc);
              setIndicator(ind);
              const resetData = await engineCall<LabResult>("lab.reset", {
                acid: acidSpec(pAcid, aConc, aVol),
                base: baseSpec(pBase, bConc),
                indicator: ind,
              });
              const addBaseMl = typeof preset.addBaseMl === "number" && preset.addBaseMl > 0 ? preset.addBaseMl : 0;
              const finalData = addBaseMl > 0
                ? await engineCall<LabResult>("lab.addBase", { volume_ml: addBaseMl })
                : resetData;
              if (!cancelled) {
                setResult(finalData);
                pushToast(
                  t("آزمایش از دستیار اعمال شد", "Experiment applied from assistant"),
                  addBaseMl > 0
                    ? `${pAcid.name} · ${pBase.name} · +${addBaseMl} mL · pH ${finalData.state.ph.toFixed(3)}`
                    : `${pAcid.name} · ${pBase.name}`,
                );
              }
            }
          }
        } catch {
          /* malformed preset ignored */
        }
      } catch (err) {
        pushToast(t("خطا در بارگذاری آزمایشگاه", "Lab load failed"), err instanceof Error ? err.message : String(err), "error");
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    loadRef.current = load;
    void load();
    return () => {
      cancelled = true;
    };
  }, [pushToast, t]);

  // Kept mounted while other pages are active: re-run the loader (state +
     // any assistant preset in localStorage) when the lab becomes active.
  const prevPageRef = useRef(page);
  useEffect(() => {
    const prev = prevPageRef.current;
    prevPageRef.current = page;
    if (page === "lab" && prev !== "lab") void loadRef.current?.();
  }, [page]);

  const run = useCallback(
    async (fn: () => Promise<LabResult>, animate = false) => {
      setBusy(true);
      try {
        const data = await fn();
        setResult(data);
        if (animate) flashDispensing();
        bumpLabRefresh();
        return data;
      } catch (err) {
        pushToast(t("عملیات ناموفق بود", "Operation failed"), err instanceof Error ? err.message : String(err), "error");
        return null;
      } finally {
        setBusy(false);
      }
    },
    [bumpLabRefresh, flashDispensing, pushToast, t],
  );

  const applyReset = async (): Promise<void> => {
    if (!acidMaterial || !baseMaterial) return;
    await run(() =>
      engineCall<LabResult>("lab.reset", {
        acid: acidSpec(acidMaterial, acidConc, acidVol),
        base: baseSpec(baseMaterial, baseConc),
        indicator,
      }),
    );
    pushToast(t("آزمایش جدید آماده شد", "New experiment ready"), `${acidMaterial.name} · ${baseMaterial.name}`);
  };

  const applyEquipment = async (patch: Record<string, unknown>): Promise<void> => {
    await run(() => engineCall<LabResult>("lab.equipment", patch));
  };

  const saveExperiment = async (): Promise<void> => {
    setBusy(true);
    try {
      await engineCall("history.saveCurrent", {
        name: experimentName.trim() || `${acidMaterial?.name ?? "Acid"} + ${baseMaterial?.name ?? "Base"}`,
      });
      pushToast(t("آزمایش ذخیره شد", "Experiment saved"));
      setExperimentName("");
      bumpLabRefresh();
    } catch (err) {
      pushToast(t("ذخیره ناموفق بود", "Save failed"), err instanceof Error ? err.message : String(err), "error");
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <Spinner />;
  if (!result) {
    return (
      <div className="card card-pad">
        <Button onClick={() => window.location.reload()}>{t("تلاش دوباره", "Retry")}</Button>
      </div>
    );
  }

  const state = result.state;
  const markerLeft = `${Math.max(0, Math.min(14, state.ph)) / 14 * 100}%`;

  return (
    <div className="page-stack">
      <div className="page-heading">
        <div>
          <h1>{t("آزمایشگاه مجازی سه‌بعدی", "3D Virtual Laboratory")}</h1>
          <p>{t("تیتراسیون اسید و باز با بورت، ارلن و همزن مغناطیسی؛ محاسبات توسط موتور علمی Python انجام می‌شود.", "Acid-base titration with burette, flask and magnetic stirrer; calculations run on the Python science engine.")}</p>
        </div>
        <Badge tone="info">
          {t("حجم باقی‌مانده بورت", "Burette remaining")}: <span className="mono">{formatNumber(state.burette_remaining_ml, 2)} mL</span>
        </Badge>
      </div>

      <div className="lab-layout">
        <div className="grid" style={{ minWidth: 0 }}>
          <div className="scene-box">
            <div className="scene-overlay">
              <Badge tone="success">pH {formatNumber(state.ph, 3)}</Badge>
              <Badge>
                {t("افزوده‌شده", "Added")} <span className="mono">{formatNumber(state.added_ml, 3)} mL</span>
              </Badge>
            </div>
            <Canvas frameloop={page === "lab" ? "always" : "never"} camera={{ position: [4.4, 3.1, 5.4], fov: 42 }} dpr={[1, 2]} gl={{ antialias: true, alpha: true }}>
              <LabScene
                liquidColor={state.liquid_color}
                fillFraction={state.beaker_fill_fraction}
                buretteFraction={state.burette_remaining_ml / 50}
                stirrerOn={state.stirrer_on}
                dispensing={dispensing}
              />
            </Canvas>
          </div>

          <div className="card card-pad">
            <div className="ph-readout">
              <div>
                <div className="muted small" style={{ fontWeight: 700 }}>
                  {t("pH محلول", "Solution pH")}
                </div>
                <div className="ph-value" style={{ color: phZoneColor(state.ph) }}>
                  {formatNumber(state.ph, 3)}
                </div>
              </div>
              <div style={{ flex: 1, minWidth: 180 }}>
                <div className="row-between small muted" dir="ltr">
                  <span>0</span>
                  <span>7</span>
                  <span>14</span>
                </div>
                <div className="ph-scale">
                  <div className="ph-marker" style={{ left: markerLeft }} />
                </div>
              </div>
              <div
                title={t("رنگ محلول با شناساگر", "Indicator solution color")}
                style={{
                  width: 44,
                  height: 44,
                  borderRadius: 12,
                  background: state.liquid_color,
                  border: "1px solid var(--border-strong)",
                  flex: "0 0 44px",
                }}
              />
            </div>

            <div className="grid grid-4 mt-4">
              <div className="stat-card card" style={{ boxShadow: "none" }}>
                <span className="stat-label">{t("هم‌ارزی", "Equivalence")}</span>
                <span className="stat-value" style={{ fontSize: 20 }}>
                  {formatNumber(state.equivalence_ml, 3)} <span className="small">mL</span>
                </span>
                <span className="stat-hint">pH {formatNumber(state.equivalence_ph, 3)}</span>
              </div>
              <div className="stat-card card" style={{ boxShadow: "none" }}>
                <span className="stat-label">{t("حجم در بشر", "Volume in flask")}</span>
                <span className="stat-value" style={{ fontSize: 20 }}>
                  {formatNumber(state.beaker_volume_ml, 2)} <span className="small">mL</span>
                </span>
              </div>
              <div className="stat-card card" style={{ boxShadow: "none" }}>
                <span className="stat-label">{t("دما", "Temperature")}</span>
                <span className="stat-value" style={{ fontSize: 20 }}>
                  {formatNumber(state.temperature_c, 1)} <span className="small">°C</span>
                </span>
              </div>
              <div className="stat-card card" style={{ boxShadow: "none" }}>
                <span className="stat-label">{t("اندازه‌گیری‌ها", "Measurements")}</span>
                <span className="stat-value" style={{ fontSize: 20 }}>
                  {Array.isArray(state.measurements) ? state.measurements.length : 0}
                </span>
              </div>
            </div>
          </div>

          <div className="card card-pad">
            <h3 className="card-title">{t("منحنی تیتراسیون", "Titration curve")}</h3>
            <TitrationChart
              curve={result.curve}
              currentVolume={state.added_ml}
              currentPh={state.ph}
              tall
              analytic
              measured={(state.measurements ?? []).map((item) =>
                Array.isArray(item) ? item : [item.volume_ml, item.ph],
              )}
            />
          </div>
        </div>

        <div className="grid">
          <div className="card card-pad">
            <h3 className="card-title">{t("تنظیم آزمایش", "Experiment setup")}</h3>
            <div className="form-grid">
              <Field label={t("اسید", "Acid")}>
                <Dropdown
                  value={String(acidMaterial?.id ?? "")}
                  ariaLabel={t("اسید", "Acid")}
                  options={materials.map((m) => ({ value: String(m.id), label: m.name }))}
                  onChange={(next) => {
                    const found = materials.find((m) => m.id === Number(next));
                    if (found) setAcidId(found.id);
                  }}
                />
              </Field>
              <Field label={t("باز تیترکننده", "Titrant base")}>
                <Dropdown
                  value={String(baseMaterial?.id ?? "")}
                  ariaLabel={t("باز تیترکننده", "Titrant base")}
                  options={materials.map((m) => ({ value: String(m.id), label: m.name }))}
                  onChange={(next) => {
                    const found = materials.find((m) => m.id === Number(next));
                    if (found) setBaseId(found.id);
                  }}
                />
              </Field>
            </div>
            <div className="grid mt-4">
              <SliderRow label={t("غلظت اسید (mol/L)", "Acid concentration (mol/L)")} value={acidConc} min={0.001} max={2} step={0.001} format={(v) => v.toFixed(3)} onChange={setAcidConc} />
              <SliderRow label={t("حجم اسید (mL)", "Acid volume (mL)")} value={acidVol} min={1} max={100} step={1} format={(v) => `${v.toFixed(0)} mL`} onChange={setAcidVol} />
              <SliderRow label={t("غلظت باز (mol/L)", "Base concentration (mol/L)")} value={baseConc} min={0.001} max={2} step={0.001} format={(v) => v.toFixed(3)} onChange={setBaseConc} />
            </div>
            <Button variant="primary" className="btn-block mt-4" disabled={busy || !acidMaterial || !baseMaterial} onClick={() => void applyReset()}>
              <RotateCcw size={16} />
              {t("شروع آزمایش جدید", "Start new experiment")}
            </Button>
          </div>

          <div className="card card-pad">
            <h3 className="card-title">{t("افزودن باز", "Add base")}</h3>
            <SliderRow label={t("حجم افزودنی (mL)", "Dispense volume (mL)")} value={addVolume} min={0.1} max={25} step={0.1} format={(v) => `${v.toFixed(1)} mL`} onChange={setAddVolume} />
            <div className="row mt-4">
              <Button variant="primary" disabled={busy} onClick={() => void run(() => engineCall<LabResult>("lab.addBase", { volume_ml: addVolume }), true)}>
                <Droplets size={16} />
                {t("افزودن", "Add")}
              </Button>
              <Button variant="secondary" disabled={busy} onClick={() => void run(() => engineCall<LabResult>("lab.drops", { drops: 1, drop_ml: 0.05 }), true)}>
                {t("۱ قطره", "1 drop")}
              </Button>
              <Button variant="secondary" disabled={busy} onClick={() => void run(() => engineCall<LabResult>("lab.drops", { drops: 10, drop_ml: 0.05 }), true)}>
                {t("۱۰ قطره", "10 drops")}
              </Button>
            </div>
            <div className="row mt-2">
              <Button variant="secondary" disabled={busy} onClick={() => void run(() => engineCall<LabResult>("lab.equivalence", {}), true)}>
                <Target size={16} />
                {t("تا نقطه هم‌ارزی", "To equivalence")}
              </Button>
              <Button variant="ghost" disabled={busy} onClick={() => void run(() => engineCall<LabResult>("lab.fillBurette", {}))}>
                {t("پرکردن بورت", "Refill burette")}
              </Button>
            </div>
          </div>

          <div className="card card-pad">
            <h3 className="card-title">{t("تجهیزات و شرایط", "Equipment & conditions")}</h3>
            <Field label={t("شناساگر", "Indicator")}>
              <Dropdown
                value={indicator}
                ariaLabel={t("شناساگر", "Indicator")}
                options={[
                  { value: "universal", label: t("جهانی", "Universal") },
                  { value: "phenolphthalein", label: t("فنل‌فتالئین", "Phenolphthalein") },
                  { value: "methyl_orange", label: t("متیل اورانژ", "Methyl orange") },
                  { value: "bromothymol_blue", label: t("برومو تیمول بلو", "Bromothymol blue") },
                  { value: "litmus", label: t("لیتموس", "Litmus") },
                  { value: "none", label: t("بدون شناساگر", "None") },
                ]}
                onChange={(next) => {
                  setIndicator(next);
                  void applyEquipment({ indicator: next });
                }}
              />
            </Field>
            <div className="mt-4">
              <SliderRow
                label={t("دما (°C)", "Temperature (°C)")}
                value={temperature}
                min={0}
                max={100}
                step={1}
                format={(v) => `${v.toFixed(0)} °C`}
                onChange={(value) => {
                  setTemperature(value);
                  if (hotplateOn) void applyEquipment({ temperature_c: value, hotplate_temperature_c: value });
                }}
              />
            </div>
            <SwitchRow
              label={t("همزن مغناطیسی", "Magnetic stirrer")}
              checked={stirrerOn}
              onChange={(value) => {
                setStirrerOn(value);
                void applyEquipment({ stirrer_on: value, stirrer_rpm: value ? 300 : 0 });
              }}
            />
            <SwitchRow
              label={t("هیت‌پلیت", "Hotplate")}
              hint={t("با دمای تنظیم‌شده", "At the set temperature")}
              checked={hotplateOn}
              onChange={(value) => {
                setHotplateOn(value);
                void applyEquipment({ hotplate_on: value, hotplate_temperature_c: temperature, temperature_c: value ? temperature : undefined });
              }}
            />
          </div>

          <div className="card card-pad">
            <h3 className="card-title">{t("ذخیره آزمایش", "Save experiment")}</h3>
            <Field label={t("نام آزمایش", "Experiment name")}>
              <Input value={experimentName} onChange={(event) => setExperimentName(event.target.value)} placeholder={t("مثلاً تیتراسیون HCl با NaOH", "e.g. HCl titration with NaOH")} />
            </Field>
            <Button variant="primary" className="btn-block mt-4" disabled={busy} onClick={() => void saveExperiment()}>
              <Save size={16} />
              {t("ذخیره در تاریخچه", "Save to history")}
            </Button>
            {Array.isArray(state.measurements) && state.measurements.length > 0 ? (
              <div className="mt-4 muted small">
                {t("آخرین اندازه‌گیری‌ها", "Latest measurements")}:{" "}
                <span className="mono">
                  {state.measurements
                    .slice(-5)
                    .map((m) => `${formatNumber("volume_ml" in m ? m.volume_ml : 0, 2)}mL@pH${formatNumber("ph" in m ? m.ph : 0, 2)}`)
                    .join(" · ")}
                </span>
              </div>
            ) : null}
          </div>
        </div>
      </div>
    </div>
  );
}
