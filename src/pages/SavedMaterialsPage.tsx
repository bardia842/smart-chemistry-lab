import { Download, Pencil, Trash2, Upload } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Badge, Button, Dialog, EmptyState, Field, Input, Select, Spinner } from "../components/ui";
import { engineCall, engineCallToPath, isTauriRuntime } from "../services/engine";
import { useApp } from "../store/app-store";
import type { MaterialRecord } from "../types";
import { downloadText, formatNumber } from "../utils/format";

function parseCsv(text: string): Array<Record<string, string>> {
  const lines = text.trim().split(/\r?\n/).filter(Boolean);
  if (lines.length === 0) return [];
  const headers = lines[0].split(",").map((h) => h.trim());
  return lines.slice(1).map((line) => {
    const cells = line.split(",").map((c) => c.trim());
    const row: Record<string, string> = {};
    headers.forEach((header, index) => {
      row[header] = cells[index] ?? "";
    });
    return row;
  });
}

function toCsv(materials: MaterialRecord[]): string {
  const headers = ["id", "name", "formula", "smiles", "molar_mass", "category", "is_acid", "is_base", "ka", "kb", "color", "hazard", "source", "confidence"];
  const lines = [headers.join(",")];
  materials.forEach((m) => {
    lines.push(
      headers
        .map((key) => {
          const value = m[key as keyof MaterialRecord];
          const text = value === null || value === undefined ? "" : String(value);
          return /[",\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
        })
        .join(","),
    );
  });
  return lines.join("\n");
}

export function SavedMaterialsPage() {
  const { t, pushToast } = useApp();
  const [materials, setMaterials] = useState<MaterialRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("all");
  const [kind, setKind] = useState("all");
  const [editing, setEditing] = useState<MaterialRecord | null>(null);
  const [deleting, setDeleting] = useState<MaterialRecord | null>(null);
  const fileRef = useRef<HTMLInputElement | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const data = await engineCall<{ materials: MaterialRecord[] }>("materials.list");
      setMaterials(data.materials);
    } catch (err) {
      pushToast(t("بارگذاری مواد ناموفق بود", "Materials load failed"), err instanceof Error ? err.message : String(err), "error");
    } finally {
      setLoading(false);
    }
  }, [pushToast, t]);

  useEffect(() => {
    void load();
  }, [load]);

  const categories = useMemo(() => Array.from(new Set(materials.map((m) => m.category || "other"))), [materials]);
  const filtered = useMemo(
    () =>
      materials.filter((m) => {
        const q = query.trim().toLowerCase();
        const matchesQuery = !q || m.name.toLowerCase().includes(q) || m.formula.toLowerCase().includes(q) || m.smiles.toLowerCase().includes(q);
        const matchesCategory = category === "all" || m.category === category;
        const matchesKind =
          kind === "all" ||
          (kind === "acid" && m.is_acid) ||
          (kind === "base" && m.is_base) ||
          (kind === "other" && !m.is_acid && !m.is_base);
        return matchesQuery && matchesCategory && matchesKind;
      }),
    [materials, query, category, kind],
  );

  const saveEdit = async (): Promise<void> => {
    if (!editing) return;
    try {
      await engineCall("materials.update", { id: editing.id, fields: editing });
      pushToast(t("ماده به‌روزرسانی شد", "Material updated"), editing.name);
      setEditing(null);
      await load();
    } catch (err) {
      pushToast(t("به‌روزرسانی ناموفق بود", "Update failed"), err instanceof Error ? err.message : String(err), "error");
    }
  };

  const confirmDelete = async (): Promise<void> => {
    if (!deleting) return;
    try {
      await engineCall("materials.delete", { id: deleting.id });
      pushToast(t("ماده حذف شد", "Material deleted"), deleting.name);
      setDeleting(null);
      await load();
    } catch (err) {
      pushToast(t("حذف ناموفق بود", "Delete failed"), err instanceof Error ? err.message : String(err), "error");
    }
  };

  const exportMaterials = async (kindName: "json" | "csv"): Promise<void> => {
    if (isTauriRuntime()) {
      try {
        const result = await engineCallToPath<{ path?: string; count?: number }>("materials.export", {}, `materials.${kindName}`);
        pushToast(t("خروجی ساخته شد", "Export created"), result.path ?? `materials.${kindName}`);
        return;
      } catch (err) {
        pushToast(t("خروجی ناموفق بود", "Export failed"), err instanceof Error ? err.message : String(err), "error");
        return;
      }
    }
    if (kindName === "json") downloadText(JSON.stringify(materials, null, 2), "materials.json", "application/json;charset=utf-8");
    else downloadText(toCsv(materials), "materials.csv", "text/csv;charset=utf-8");
    pushToast(t("خروجی دانلود شد", "Export downloaded"), `${materials.length} ${t("ماده", "materials")}`);
  };

  const importFile = async (file: File): Promise<void> => {
    try {
      const text = await file.text();
      let rows: Array<Record<string, unknown>> = [];
      if (file.name.toLowerCase().endsWith(".csv")) {
        rows = parseCsv(text) as Array<Record<string, unknown>>;
      } else {
        const parsed = JSON.parse(text) as unknown;
        rows = Array.isArray(parsed) ? (parsed as Array<Record<string, unknown>>) : [parsed as Record<string, unknown>];
      }
      const result = await engineCall<{ imported?: number; errors?: string[] }>("materials.importRows", { rows });
      pushToast(t("واردسازی انجام شد", "Import done"), `${result.imported ?? 0} ${t("ماده وارد شد", "materials imported")}`);
      await load();
    } catch (err) {
      pushToast(t("واردسازی ناموفق بود", "Import failed"), err instanceof Error ? err.message : String(err), "error");
    }
  };

  if (loading) return <Spinner />;

  return (
    <div className="page-stack">
      <div className="page-heading">
        <div>
          <h1>{t("مواد ذخیره‌شده", "Saved Chemicals")}</h1>
          <p>{t("مدیریت مواد موجود در SQLite؛ این مواد در آزمایشگاه مجازی هم قابل انتخاب‌اند.", "Manage SQLite materials; they are also selectable in the virtual lab.")}</p>
        </div>
        <div className="row">
          <Button variant="secondary" onClick={() => fileRef.current?.click()}>
            <Upload size={16} />
            {t("واردکردن JSON/CSV", "Import JSON/CSV")}
          </Button>
          <Button variant="secondary" onClick={() => void exportMaterials("json")}>
            <Download size={16} />
            JSON
          </Button>
          <Button variant="secondary" onClick={() => void exportMaterials("csv")}>
            <Download size={16} />
            CSV
          </Button>
          <input
            ref={fileRef}
            type="file"
            accept=".json,.csv,application/json,text/csv"
            hidden
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (file) void importFile(file);
              event.target.value = "";
            }}
          />
        </div>
      </div>

      <div className="card card-pad">
        <div className="form-grid" style={{ gridTemplateColumns: "2fr 1fr 1fr" }}>
          <Field label={t("جست‌وجو", "Search")}>
            <Input value={query} onChange={(event) => setQuery(event.target.value)} placeholder={t("نام، فرمول یا SMILES", "Name, formula or SMILES")} />
          </Field>
          <Field label={t("دسته", "Category")}>
            <Select value={category} onChange={(event) => setCategory(event.target.value)}>
              <option value="all">{t("همه", "All")}</option>
              {categories.map((cat) => (
                <option key={cat} value={cat}>
                  {cat}
                </option>
              ))}
            </Select>
          </Field>
          <Field label={t("نقش", "Role")}>
            <Select value={kind} onChange={(event) => setKind(event.target.value)}>
              <option value="all">{t("همه", "All")}</option>
              <option value="acid">{t("اسید", "Acid")}</option>
              <option value="base">{t("باز", "Base")}</option>
              <option value="other">{t("خنثی", "Neutral")}</option>
            </Select>
          </Field>
        </div>
      </div>

      <div className="card card-pad">
        {filtered.length === 0 ? (
          <EmptyState title={t("ماده‌ای پیدا نشد", "No materials found")} hint={t("از بانک PubChem یک ماده اضافه کنید یا فایل وارد کنید.", "Add a compound from PubChem or import a file.")} />
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>{t("نام", "Name")}</th>
                  <th>{t("فرمول", "Formula")}</th>
                  <th>{t("جرم مولی", "Molar mass")}</th>
                  <th>{t("نقش / دسته", "Role / category")}</th>
                  <th>Ka / Kb</th>
                  <th>{t("منبع", "Source")}</th>
                  <th>{t("عملیات", "Actions")}</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((material) => (
                  <tr key={material.id}>
                    <td>
                      <span style={{ display: "inline-block", width: 10, height: 10, borderRadius: 3, background: material.color || "#4aa3ff", marginInlineEnd: 8 }} />
                      {material.name}
                    </td>
                    <td className="mono">{material.formula || "—"}</td>
                    <td className="mono">{material.molar_mass ? formatNumber(material.molar_mass, 3) : "—"}</td>
                    <td>
                      <div className="row">
                        {material.is_acid ? <Badge tone="danger">{t("اسید", "Acid")}</Badge> : null}
                        {material.is_base ? <Badge tone="info">{t("باز", "Base")}</Badge> : null}
                        <span className="muted small">{material.category}</span>
                      </div>
                    </td>
                    <td className="mono">
                      {material.ka ? material.ka.toExponential(2) : "—"} / {material.kb ? material.kb.toExponential(2) : "—"}
                    </td>
                    <td className="muted small">{material.source}</td>
                    <td>
                      <div className="row">
                        <Button variant="ghost" size="sm" onClick={() => setEditing({ ...material })}>
                          <Pencil size={15} />
                          {t("ویرایش", "Edit")}
                        </Button>
                        <Button variant="ghost" size="sm" onClick={() => setDeleting(material)} style={{ color: "var(--danger)" }}>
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

      <Dialog open={editing !== null} title={t("ویرایش ماده", "Edit material")} onClose={() => setEditing(null)}>
        {editing ? (
          <div className="grid">
            <div className="form-grid">
              <Field label={t("نام", "Name")}>
                <Input value={editing.name} onChange={(event) => setEditing({ ...editing, name: event.target.value })} />
              </Field>
              <Field label={t("فرمول", "Formula")}>
                <Input value={editing.formula} onChange={(event) => setEditing({ ...editing, formula: event.target.value })} dir="ltr" />
              </Field>
              <Field label="SMILES">
                <Input value={editing.smiles} onChange={(event) => setEditing({ ...editing, smiles: event.target.value })} dir="ltr" />
              </Field>
              <Field label={t("جرم مولی", "Molar mass")}>
                <Input
                  type="number"
                  value={editing.molar_mass ?? ""}
                  onChange={(event) => setEditing({ ...editing, molar_mass: event.target.value ? Number(event.target.value) : null })}
                  dir="ltr"
                />
              </Field>
              <Field label={t("دسته", "Category")}>
                <Input value={editing.category} onChange={(event) => setEditing({ ...editing, category: event.target.value })} />
              </Field>
              <Field label={t("رنگ", "Color")}>
                <Input value={editing.color} onChange={(event) => setEditing({ ...editing, color: event.target.value })} dir="ltr" />
              </Field>
              <Field label="Ka">
                <Input value={editing.ka ?? ""} onChange={(event) => setEditing({ ...editing, ka: event.target.value ? Number(event.target.value) : null })} dir="ltr" />
              </Field>
              <Field label="Kb">
                <Input value={editing.kb ?? ""} onChange={(event) => setEditing({ ...editing, kb: event.target.value ? Number(event.target.value) : null })} dir="ltr" />
              </Field>
            </div>
            <Field label={t("خطر / هشدار", "Hazard")}>
              <Input value={editing.hazard} onChange={(event) => setEditing({ ...editing, hazard: event.target.value })} />
            </Field>
            <div className="row">
              <label className="row" style={{ gap: 8 }}>
                <input type="checkbox" checked={editing.is_acid} onChange={(event) => setEditing({ ...editing, is_acid: event.target.checked })} />
                {t("اسید", "Acid")}
              </label>
              <label className="row" style={{ gap: 8 }}>
                <input type="checkbox" checked={editing.is_base} onChange={(event) => setEditing({ ...editing, is_base: event.target.checked })} />
                {t("باز", "Base")}
              </label>
            </div>
            <div className="row">
              <Button variant="primary" onClick={() => void saveEdit()}>
                {t("ذخیره تغییرات", "Save changes")}
              </Button>
              <Button variant="secondary" onClick={() => setEditing(null)}>
                {t("انصراف", "Cancel")}
              </Button>
            </div>
          </div>
        ) : null}
      </Dialog>

      <Dialog open={deleting !== null} title={t("حذف ماده", "Delete material")} onClose={() => setDeleting(null)}>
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
