import { Atom, Plus, Search, ShieldAlert } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Badge, Button, EmptyState, Field, Input, Select, Spinner } from "../components/ui";
import { engineCall } from "../services/engine";
import { useApp } from "../store/app-store";
import type { ChemicalRecord } from "../types";
import { formatNumber } from "../utils/format";

export function PubChemPage() {
  const { t, pushToast, setPage, setMoleculeCid } = useApp();
  const [query, setQuery] = useState("water");
  const [inputType, setInputType] = useState("auto");
  const [results, setResults] = useState<ChemicalRecord[]>([]);
  const [selected, setSelected] = useState<ChemicalRecord | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [role, setRole] = useState<"none" | "acid" | "base">("none");
  const [kaText, setKaText] = useState("");
  const [kbText, setKbText] = useState("");
  const [safety, setSafety] = useState<Record<string, unknown> | null>(null);
  const [safetyLoading, setSafetyLoading] = useState(false);

  const search = useCallback(
    async (term: string, type: string) => {
      if (!term.trim()) return;
      setLoading(true);
      setError("");
      setSafety(null);
      try {
        const data = await engineCall<{ chemicals: ChemicalRecord[] }>("pubchem.search", {
          query: term.trim(),
          input_type: type,
        });
        setResults(data.chemicals);
        setSelected(data.chemicals[0] ?? null);
        if (data.chemicals.length === 0) {
          pushToast(t("ماده‌ای پیدا نشد", "No compound found"), term, "info");
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : String(err));
        setResults([]);
        setSelected(null);
      } finally {
        setLoading(false);
      }
    },
    [pushToast, t],
  );

  useEffect(() => {
    void search("water", "auto");
  }, [search]);

  const open3d = (): void => {
    if (!selected?.cid) return;
    setMoleculeCid(String(selected.cid));
    setPage("molecule");
  };

  const addMaterial = async (): Promise<void> => {
    if (!selected) return;
    try {
      await engineCall("pubchem.addMaterial", {
        chemical: selected,
        is_acid: role === "acid",
        is_base: role === "base",
        ka: kaText ? Number(kaText) : null,
        kb: kbText ? Number(kbText) : null,
        category: role === "acid" ? "acid" : role === "base" ? "base" : "other",
      });
      pushToast(t("به مواد ذخیره‌شده اضافه شد", "Added to saved materials"), selected.name);
    } catch (err) {
      pushToast(t("افزودن ماده ناموفق بود", "Could not add material"), err instanceof Error ? err.message : String(err), "error");
    }
  };

  const loadSafety = async (): Promise<void> => {
    if (!selected?.cid) return;
    setSafetyLoading(true);
    try {
      const data = await engineCall<{ safety: Record<string, unknown> }>("pubchem.safety", { cid: selected.cid });
      setSafety(data.safety ?? {});
    } catch (err) {
      pushToast(t("دریافت اطلاعات ایمنی ناموفق بود", "Safety lookup failed"), err instanceof Error ? err.message : String(err), "error");
    } finally {
      setSafetyLoading(false);
    }
  };

  const hazards = Array.isArray(safety?.hazards) ? (safety.hazards as unknown[]).map(String) : [];
  const ghs = Array.isArray(safety?.ghs) ? (safety.ghs as unknown[]).map(String) : [];

  return (
    <div className="page-stack">
      <div className="page-heading">
        <div>
          <h1>{t("بانک مواد شیمیایی", "Chemical Database")}</h1>
          <p>{t("جست‌وجوی واقعی در PubChem با نام، فرمول، CID، SMILES یا InChI و کش محلی SQLite.", "Live PubChem search by name, formula, CID, SMILES or InChI with local SQLite cache.")}</p>
        </div>
        <Badge tone="info">PubChem PUG REST</Badge>
      </div>

      <div className="card card-pad">
        <form
          className="row"
          onSubmit={(event) => {
            event.preventDefault();
            void search(query, inputType);
          }}
        >
          <div style={{ flex: "1 1 280px" }}>
            <Field label={t("عبارت جست‌وجو", "Search term")}>
              <Input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="water / H2O / 962 / CO" />
            </Field>
          </div>
          <div style={{ flex: "0 1 180px" }}>
            <Field label={t("نوع ورودی", "Input type")}>
              <Select value={inputType} onChange={(event) => setInputType(event.target.value)}>
                <option value="auto">{t("خودکار", "Auto")}</option>
                <option value="name">{t("نام", "Name")}</option>
                <option value="formula">{t("فرمول", "Formula")}</option>
                <option value="cid">CID</option>
                <option value="smiles">SMILES</option>
                <option value="inchi">InChI</option>
              </Select>
            </Field>
          </div>
          <Button variant="primary" type="submit" disabled={loading}>
            <Search size={16} />
            {t("جست‌وجو", "Search")}
          </Button>
        </form>
        {error ? (
          <div className="mt-4" style={{ color: "var(--danger)", fontWeight: 600 }}>
            {error}
          </div>
        ) : null}
      </div>

      {loading ? (
        <Spinner />
      ) : (
        <div className="grid" style={{ gridTemplateColumns: "minmax(300px, 0.9fr) minmax(0, 1.4fr)", alignItems: "start" }}>
          <div className="card card-pad">
            <h3 className="card-title">{t("نتایج", "Results")}</h3>
            {results.length === 0 ? (
              <EmptyState title={t("نتیجه‌ای وجود ندارد", "No results")} hint={t("یک نام، فرمول یا CID جست‌وجو کنید.", "Search a name, formula or CID.")} />
            ) : (
              <div className="grid">
                {results.map((chemical, index) => (
                  <button
                    key={`${chemical.cid ?? "x"}-${index}`}
                    type="button"
                    className="session-item"
                    onClick={() => {
                      setSelected(chemical);
                      setSafety(null);
                    }}
                    style={selected === chemical ? { borderColor: "var(--accent)", background: "var(--accent-soft)" } : undefined}
                  >
                    <div style={{ fontWeight: 700 }}>{chemical.name}</div>
                    <div className="muted small">
                      <span className="mono">{chemical.formula || chemical.molecular_formula || "—"}</span>
                      {chemical.cid ? <span> · CID {chemical.cid}</span> : null}
                      {chemical.molar_mass ? <span> · {formatNumber(chemical.molar_mass, 3)} g/mol</span> : null}
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="card card-pad">
            {selected ? (
              <>
                <div className="row-between">
                  <div>
                    <h3 className="card-title" style={{ marginBottom: 4 }}>
                      {selected.name}
                    </h3>
                    <div className="muted small">
                      {t("منبع", "Source")}: {selected.source || "PubChem"} {selected.cid ? `· CID ${selected.cid}` : ""}
                    </div>
                  </div>
                  <Badge tone="success">{t("داده واقعی PubChem", "Live PubChem data")}</Badge>
                </div>

                <div className="kv-grid mt-4">
                  <div className="kv-item">
                    <div className="kv-key">{t("فرمول مولکولی", "Molecular formula")}</div>
                    <div className="kv-value mono">{selected.formula || selected.molecular_formula || "—"}</div>
                  </div>
                  <div className="kv-item">
                    <div className="kv-key">{t("جرم مولی", "Molar mass")}</div>
                    <div className="kv-value mono">{selected.molar_mass ? `${formatNumber(selected.molar_mass, 4)} g/mol` : "—"}</div>
                  </div>
                  <div className="kv-item" style={{ gridColumn: "1 / -1" }}>
                    <div className="kv-key">IUPAC</div>
                    <div className="kv-value">{selected.iupac_name || "—"}</div>
                  </div>
                  <div className="kv-item" style={{ gridColumn: "1 / -1" }}>
                    <div className="kv-key">SMILES</div>
                    <div className="kv-value mono">{selected.smiles || selected.canonical_smiles || "—"}</div>
                  </div>
                  <div className="kv-item" style={{ gridColumn: "1 / -1" }}>
                    <div className="kv-key">InChI</div>
                    <div className="kv-value mono">{selected.inchi || "—"}</div>
                  </div>
                  <div className="kv-item">
                    <div className="kv-key">InChIKey</div>
                    <div className="kv-value mono">{selected.inchi_key || selected.inchikey || "—"}</div>
                  </div>
                  <div className="kv-item">
                    <div className="kv-key">CAS</div>
                    <div className="kv-value mono">{selected.cas || selected.cas_number || "—"}</div>
                  </div>
                  <div className="kv-item">
                    <div className="kv-key">{t("جرم دقیق", "Exact mass")}</div>
                    <div className="kv-value mono">{formatNumber(selected.exact_mass ?? selected.monoisotopic_mass ?? null, 5)}</div>
                  </div>
                  <div className="kv-item">
                    <div className="kv-key">TPSA</div>
                    <div className="kv-value mono">{selected.tpsa ? `${formatNumber(selected.tpsa, 2)} Å²` : "—"}</div>
                  </div>
                </div>

                {selected.synonyms && selected.synonyms.length > 0 ? (
                  <div className="mt-4">
                    <div className="field-label">{t("نام‌های دیگر", "Synonyms")}</div>
                    <div className="row mt-2">
                      {selected.synonyms.slice(0, 10).map((syn) => (
                        <Badge key={syn}>{syn}</Badge>
                      ))}
                    </div>
                  </div>
                ) : null}

                <div className="form-grid mt-4">
                  <Field label={t("نقش در آزمایشگاه", "Lab role")}>
                    <Select value={role} onChange={(event) => setRole(event.target.value as "none" | "acid" | "base")}>
                      <option value="none">{t("خنثی / ماده", "Neutral material")}</option>
                      <option value="acid">{t("اسید", "Acid")}</option>
                      <option value="base">{t("باز", "Base")}</option>
                    </Select>
                  </Field>
                  <div className="grid grid-2" style={{ gap: 12 }}>
                    <Field label="Ka">
                      <Input value={kaText} onChange={(event) => setKaText(event.target.value)} placeholder="1.8e-5" dir="ltr" />
                    </Field>
                    <Field label="Kb">
                      <Input value={kbText} onChange={(event) => setKbText(event.target.value)} placeholder="1.8e-5" dir="ltr" />
                    </Field>
                  </div>
                </div>

                <div className="row mt-4">
                  <Button variant="primary" onClick={() => void addMaterial()}>
                    <Plus size={16} />
                    {t("افزودن به مواد ذخیره‌شده", "Add to saved materials")}
                  </Button>
                  <Button variant="secondary" disabled={!selected.cid} onClick={open3d}>
                    <Atom size={16} />
                    {t("مشاهده سه‌بعدی", "View in 3D")}
                  </Button>
                  <Button variant="secondary" disabled={!selected.cid || safetyLoading} onClick={() => void loadSafety()}>
                    <ShieldAlert size={16} />
                    {safetyLoading ? t("در حال دریافت...", "Loading...") : t("اطلاعات ایمنی", "Safety")}
                  </Button>
                </div>

                {safety ? (
                  <div className="mt-4 card card-pad" style={{ boxShadow: "none", background: "var(--surface-2)" }}>
                    <div className="field-label">{t("ایمنی و خطرات", "Safety & hazards")}</div>
                    {hazards.length > 0 ? (
                      <ul style={{ margin: "8px 0", paddingInlineStart: 20 }}>
                        {hazards.map((hazard) => (
                          <li key={hazard}>{hazard}</li>
                        ))}
                      </ul>
                    ) : (
                      <div className="muted small mt-2">{t("هشدار ساخت‌یافته‌ای از منبع برنگشت؛ برای کار با ماده SDS را بررسی کنید.", "No structured hazard returned; check the SDS before handling.")}</div>
                    )}
                    {ghs.length > 0 ? (
                      <div className="row mt-2">
                        {ghs.map((code) => (
                          <Badge key={code} tone="danger">
                            {code}
                          </Badge>
                        ))}
                      </div>
                    ) : null}
                  </div>
                ) : null}
              </>
            ) : (
              <EmptyState title={t("ماده‌ای انتخاب نشده است", "No compound selected")} />
            )}
          </div>
        </div>
      )}
    </div>
  );
}
