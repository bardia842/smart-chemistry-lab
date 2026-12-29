import { Canvas } from "@react-three/fiber";
import { Download } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { MoleculeScene, elementLegend, type MoleculeRepresentation } from "../components/three/MoleculeScene";
import { Badge, Button, Field, Input, SwitchRow } from "../components/ui";
import { MOLECULE_PRESETS } from "../features/molecules";
import { engineCall } from "../services/engine";
import { useApp } from "../store/app-store";
import type { MoleculeData } from "../types";
import { downloadText, formatNumber } from "../utils/format";

export function MoleculePage() {
  const { t, pushToast, moleculeCid } = useApp();
  const [molecule, setMolecule] = useState<MoleculeData>(MOLECULE_PRESETS[0].molecule);
  const [presetId, setPresetId] = useState(MOLECULE_PRESETS[0].id);
  const [cidInput, setCidInput] = useState("");
  const [representation, setRepresentation] = useState<MoleculeRepresentation>("ball-stick");
  const [autoRotate, setAutoRotate] = useState(true);
  const [loading, setLoading] = useState(false);

  const fetchByCid = async (cid: string): Promise<void> => {
    if (!cid.trim()) return;
    setLoading(true);
    try {
      const data = await engineCall<{ molecule: MoleculeData | null }>("pubchem.molecule", {
        identifier: cid.trim(),
        input_type: "cid",
      });
      if (!data.molecule || data.molecule.atoms.length === 0) throw new Error(t("ساختار سه‌بعدی برای این CID پیدا نشد", "No 3D structure found for this CID"));
      setMolecule(data.molecule);
      setPresetId("");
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
  }, [moleculeCid]);

  const legend = useMemo(() => {
    const colors = new Map(elementLegend().map((item) => [item.element, item.color]));
    const used = Array.from(new Set(molecule.atoms.map((atom) => atom.element)));
    return used.map((element) => ({ element, color: colors.get(element) ?? "#94a3b8" }));
  }, [molecule.atoms]);

  const reps: Array<{ key: MoleculeRepresentation; fa: string; en: string }> = [
    { key: "ball-stick", fa: "توپی و میله‌ای", en: "Ball & stick" },
    { key: "spacefill", fa: "پرکننده فضا", en: "Space-filling" },
    { key: "stick", fa: "میله‌ای", en: "Stick" },
  ];

  return (
    <div className="page-stack">
      <div className="page-heading">
        <div>
          <h1>{t("نمایشگر سه‌بعدی مولکول", "Molecular 3D Viewer")}</h1>
          <p>{t("چرخش، زوم و تغییر مدل نمایش برای ساختارهای واقعی PubChem و نمونه‌های آماده.", "Rotate, zoom and switch representations for real PubChem structures and built-in samples.")}</p>
        </div>
        <Badge tone="info">
          {molecule.atoms.length} {t("اتم", "atoms")} · {molecule.bonds.length} {t("پیوند", "bonds")}
        </Badge>
      </div>

      <div className="card card-pad">
        <div className="row">
          {MOLECULE_PRESETS.map((preset) => (
            <Button
              key={preset.id}
              variant={presetId === preset.id ? "primary" : "secondary"}
              size="sm"
              onClick={() => {
                setPresetId(preset.id);
                setMolecule(preset.molecule);
              }}
            >
              {t(preset.nameFa, preset.nameEn)} <span className="mono">{preset.formula}</span>
            </Button>
          ))}
        </div>
        <form
          className="row mt-4"
          onSubmit={(event) => {
            event.preventDefault();
            void fetchByCid(cidInput);
          }}
        >
          <div style={{ flex: "1 1 220px", maxWidth: 320 }}>
            <Field label={t("شناسه PubChem (CID)", "PubChem CID")}>
              <Input value={cidInput} onChange={(event) => setCidInput(event.target.value)} placeholder="962" dir="ltr" />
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
      </div>

      <div className="grid" style={{ gridTemplateColumns: "minmax(0, 1.5fr) minmax(300px, 0.8fr)", alignItems: "start" }}>
        <div className="scene-box" style={{ height: 560 }}>
          <Canvas camera={{ position: [5.2, 3.4, 6.4], fov: 45 }} dpr={[1, 2]} gl={{ antialias: true, alpha: true }}>
            <MoleculeScene molecule={molecule} representation={representation} autoRotate={autoRotate} />
          </Canvas>
          <div className="scene-overlay" style={{ insetInlineStart: "auto", insetInlineEnd: 12 }}>
            <Badge>{molecule.title || t("مولکول", "Molecule")}</Badge>
          </div>
        </div>

        <div className="grid">
          <div className="card card-pad">
            <h3 className="card-title">{t("مدل نمایش", "Representation")}</h3>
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
      </div>
    </div>
  );
}
