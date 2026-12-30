import { invoke } from "@tauri-apps/api/core";
import type {
  AppSettings,
  ChemicalRecord,
  DashboardData,
  ExperimentContext,
  ExperimentDetail,
  ExperimentSummary,
  LabResult,
  LabSpecInput,
  LabState,
  MaterialRecord,
  TitrationCurve,
} from "../types";
import { indicatorColor } from "../utils/color";
import { kwAtTemperature, phAt, equivalenceMl, type AcidSpec, type BaseSpec } from "./chemistry";
import { fetchPubChemMoleculeJson, fetchPubChemProperties, fetchPubChemSafety, searchPubChem } from "./pubchem";

export function isTauriRuntime(): boolean {
  return "__TAURI_INTERNALS__" in window;
}

const MATERIALS_KEY = "scl-materials-v2";
const EXPERIMENTS_KEY = "scl-experiments-v2";
const SETTINGS_KEY = "scl-settings-v2";

function readJson<T>(key: string, fallback: T): T {
  try {
    const raw = window.localStorage.getItem(key);
    if (raw) return JSON.parse(raw) as T;
  } catch {
    return fallback;
  }
  return fallback;
}

function writeJson(key: string, value: unknown): void {
  try {
    window.localStorage.setItem(key, JSON.stringify(value));
  } catch {
    return;
  }
}

function seedMaterials(): MaterialRecord[] {
  return [
    {
      id: 1,
      name: "Hydrochloric acid",
      formula: "HCl",
      smiles: "[H]Cl",
      molar_mass: 36.46,
      category: "acid",
      is_acid: true,
      is_base: false,
      ka: null,
      kb: null,
      color: "#e03131",
      hazard: "Corrosive",
      source: "seed",
      confidence: "verified",
    },
    {
      id: 2,
      name: "Acetic acid",
      formula: "CH3COOH",
      smiles: "CC(=O)O",
      molar_mass: 60.05,
      category: "acid",
      is_acid: true,
      is_base: false,
      ka: 1.75e-5,
      kb: null,
      color: "#f08c00",
      hazard: "Irritant",
      source: "seed",
      confidence: "verified",
    },
    {
      id: 3,
      name: "Sodium hydroxide",
      formula: "NaOH",
      smiles: "[OH-].[Na+]",
      molar_mass: 40.0,
      category: "base",
      is_acid: false,
      is_base: true,
      ka: null,
      kb: null,
      color: "#1971c2",
      hazard: "Corrosive",
      source: "seed",
      confidence: "verified",
    },
    {
      id: 4,
      name: "Ammonia",
      formula: "NH3",
      smiles: "N",
      molar_mass: 17.03,
      category: "base",
      is_acid: false,
      is_base: true,
      ka: null,
      kb: 1.8e-5,
      color: "#2f9e44",
      hazard: "Toxic, corrosive",
      source: "seed",
      confidence: "verified",
    },
    {
      id: 5,
      name: "Methanol",
      formula: "CH4O",
      smiles: "CO",
      molar_mass: 32.04,
      category: "solvent",
      is_acid: false,
      is_base: false,
      ka: null,
      kb: null,
      color: "#9775fa",
      hazard: "Flammable, toxic",
      source: "PubChem",
      confidence: "verified",
    },
  ];
}

class LocalEngine {
  acid: AcidSpec = { name: "Hydrochloric acid", concentration: 0.1, volume_ml: 25, kind: "strong", kas: [], protons: 1 };
  base: BaseSpec = { name: "Sodium hydroxide", concentration: 0.1, kind: "strong", kb: null, hydroxides: 1 };
  indicator = "universal";
  temperatureC = 25;
  stirrerOn = false;
  stirrerRpm = 300;
  hotplateOn = false;
  hotplateTempC = 25;
  addedMl = 0;
  buretteMl = 50;
  measurements: Array<{ volume_ml: number; ph: number }> = [];

  constructor() {
    this.recordMeasurement();
  }

  materials(): MaterialRecord[] {
    const stored = readJson<MaterialRecord[] | null>(MATERIALS_KEY, null);
    if (stored) return stored;
    const seed = seedMaterials();
    writeJson(MATERIALS_KEY, seed);
    return seed;
  }

  saveMaterials(list: MaterialRecord[]): void {
    writeJson(MATERIALS_KEY, list);
  }

  experiments(): ExperimentSummary[] {
    return readJson<ExperimentSummary[]>(EXPERIMENTS_KEY, []);
  }

  saveExperiments(list: ExperimentSummary[]): void {
    writeJson(EXPERIMENTS_KEY, list);
  }

  kw(): number {
    return kwAtTemperature(this.temperatureC);
  }

  currentPh(): number {
    return phAt(this.acid, this.base, this.addedMl, this.kw());
  }

  eqMl(): number {
    return equivalenceMl(this.acid, this.base);
  }

  recordMeasurement(): void {
    const item = { volume_ml: Number(this.addedMl.toFixed(4)), ph: this.currentPh() };
    if (this.measurements.length > 0 && this.measurements[this.measurements.length - 1].volume_ml === item.volume_ml) {
      this.measurements[this.measurements.length - 1] = item;
    } else {
      this.measurements.push(item);
    }
  }

  state(): LabState {
    const ph = this.currentPh();
    const beakerTotal = this.acid.volume_ml + this.addedMl;
    return {
      ph,
      ph_display: ph.toFixed(3),
      added_ml: this.addedMl,
      equivalence_ml: this.eqMl(),
      equivalence_ph: phAt(this.acid, this.base, this.eqMl(), this.kw()),
      acid_name: this.acid.name,
      base_name: this.base.name,
      liquid_color: indicatorColor(ph, this.indicator),
      indicator_color: indicatorColor(ph, this.indicator),
      beaker_fill_fraction: Math.min(1, beakerTotal / Math.max(this.acid.volume_ml * 3, 100)),
      beaker_volume_ml: beakerTotal,
      burette_remaining_ml: this.buretteMl,
      temperature_c: this.temperatureC,
      stirrer_on: this.stirrerOn,
      stirrer_rpm: this.stirrerRpm,
      hotplate_on: this.hotplateOn,
      hotplate_temperature_c: this.hotplateTempC,
      indicator: this.indicator,
      measurements: [...this.measurements],
    };
  }

  curve(): TitrationCurve {
    const maxMl = Math.max(this.eqMl() * 2, this.addedMl, 1);
    const volumes: number[] = [];
    const ph: number[] = [];
    for (let i = 0; i < 220; i += 1) {
      const v = (maxMl * i) / 219;
      volumes.push(Number(v.toFixed(4)));
      ph.push(Number(phAt(this.acid, this.base, v, this.kw()).toFixed(4)));
    }
    return { volumes, ph, equivalence_ml: this.eqMl(), equivalence_ph: phAt(this.acid, this.base, this.eqMl(), this.kw()) };
  }

  labResult(): LabResult {
    return { state: this.state(), curve: this.curve() };
  }

  context(): ExperimentContext {
    return {
      acid_name: this.acid.name,
      acid_concentration: this.acid.concentration,
      acid_volume_ml: this.acid.volume_ml,
      acid_kind: this.acid.kind,
      acid_kas: this.acid.kas,
      acid_protons: this.acid.protons,
      base_name: this.base.name,
      base_concentration: this.base.concentration,
      base_volume_ml: this.addedMl,
      base_kind: this.base.kind,
      base_kb: this.base.kb,
      base_hydroxides: this.base.hydroxides,
      temperature_c: this.temperatureC,
      indicator: this.indicator,
      measured_ph: this.currentPh(),
      equivalence_volume_ml: this.eqMl(),
    };
  }

  specsFromParams(params: Record<string, unknown>): void {
    const acid = (params.acid ?? {}) as Partial<LabSpecInput>;
    const base = (params.base ?? {}) as Partial<LabSpecInput>;
    this.acid = {
      name: String(acid.name || "Acid"),
      concentration: Number(acid.concentration ?? 0.1),
      volume_ml: Number(acid.volume_ml ?? 25),
      kind: String(acid.kind || "strong"),
      kas: Array.isArray(acid.kas) ? acid.kas.map(Number) : [],
      protons: Number(acid.protons ?? 1),
    };
    this.base = {
      name: String(base.name || "Base"),
      concentration: Number(base.concentration ?? 0.1),
      kind: String(base.kind || "strong"),
      kb: base.kb === null || base.kb === undefined ? null : Number(base.kb),
      hydroxides: Number(base.hydroxides ?? 1),
    };
    this.indicator = String(params.indicator || "universal");
    this.addedMl = 0;
    this.buretteMl = 50;
    this.measurements = [];
    this.recordMeasurement();
  }

  addBase(volumeMl: number): LabResult {
    const requested = Math.max(0, volumeMl);
    const dispensed = Math.min(requested, this.buretteMl);
    this.buretteMl -= dispensed;
    this.addedMl += dispensed;
    this.recordMeasurement();
    return this.labResult();
  }

  async call(method: string, params: Record<string, unknown>): Promise<unknown> {
    switch (method) {
      case "ping":
        return { version: "2.5.2", engine: "browser-local", db_path: "localStorage" };
      case "dashboard": {
        const experiments = this.experiments();
        const data: DashboardData = {
          materials_count: this.materials().length,
          chemicals_count: readJson<unknown[]>( "scl-chemicals-v2", []).length,
          experiments_count: experiments.length,
          context: this.context(),
          state: this.state(),
          curve: this.curve(),
          recent_experiments: experiments.slice(0, 6),
        };
        return data;
      }
      case "lab.reset":
        this.specsFromParams(params);
        return this.labResult();
      case "lab.addBase":
        return this.addBase(Number(params.volume_ml ?? 0));
      case "lab.drops":
        return this.addBase(Number(params.drops ?? 1) * Number(params.drop_ml ?? 0.05));
      case "lab.equivalence": {
        const remaining = this.eqMl() - this.addedMl;
        if (remaining > 0) this.addBase(remaining);
        return this.labResult();
      }
      case "lab.fillBurette":
        this.buretteMl = 50;
        return this.labResult();
      case "lab.equipment": {
        if (typeof params.indicator === "string") this.indicator = params.indicator;
        if (typeof params.temperature_c === "number") this.temperatureC = params.temperature_c;
        if (typeof params.stirrer_on === "boolean") this.stirrerOn = params.stirrer_on;
        if (typeof params.stirrer_rpm === "number") this.stirrerRpm = params.stirrer_rpm;
        if (typeof params.hotplate_on === "boolean") this.hotplateOn = params.hotplate_on;
        if (typeof params.hotplate_temperature_c === "number") this.hotplateTempC = params.hotplate_temperature_c;
        return this.labResult();
      }
      case "lab.state":
        return this.labResult();
      case "lab.phAt":
        return { volume_ml: Number(params.volume_ml ?? 0), ph: phAt(this.acid, this.base, Number(params.volume_ml ?? 0), this.kw()) };
      case "pubchem.search": {
        const results = await searchPubChem(String(params.query ?? ""), String(params.input_type ?? "auto"));
        const cached = readJson<ChemicalRecord[]>("scl-chemicals-v2", []);
        const merged = [...results, ...cached.filter((c) => !results.some((r) => r.cid === c.cid))];
        writeJson("scl-chemicals-v2", merged.slice(0, 100));
        return { chemicals: results };
      }
      case "pubchem.safety":
        return { safety: await fetchPubChemSafety(Number(params.cid ?? 0)) };
      case "pubchem.molecule": {
        const recordType = String(params.record_type ?? "3d") === "2d" ? "2d" : "3d";
        const molecule = await fetchPubChemMoleculeJson(
          String(params.identifier ?? ""),
          String(params.input_type ?? "cid"),
          recordType,
        );
        return { molecule };
      }
      case "pubchem.image2d":
        return { png_base64: null };
      case "pubchem.addMaterial": {
        const chemical = (params.chemical ?? {}) as ChemicalRecord;
        const nextId = Math.max(0, ...this.materials().map((m) => m.id)) + 1;
        const material: MaterialRecord = {
          id: nextId,
          name: chemical.name || "Unnamed",
          formula: chemical.formula || chemical.molecular_formula || "",
          smiles: chemical.smiles || chemical.canonical_smiles || "",
          molar_mass: chemical.molar_mass ?? chemical.molecular_weight ?? null,
          category: String(params.category ?? "other"),
          is_acid: Boolean(params.is_acid),
          is_base: Boolean(params.is_base),
          ka: (params.ka as number | null) ?? null,
          kb: (params.kb as number | null) ?? null,
          color: "#4aa3ff",
          hazard: "",
          source: chemical.source || "PubChem",
          confidence: chemical.confidence || "verified",
        };
        this.saveMaterials([material, ...this.materials()]);
        return { material };
      }
      case "materials.list":
        return { materials: this.materials() };
      case "materials.update": {
        const id = Number(params.id ?? 0);
        const fields = (params.fields ?? {}) as Partial<MaterialRecord>;
        const list = this.materials().map((m) => (m.id === id ? { ...m, ...fields, id: m.id } : m));
        this.saveMaterials(list);
        return { material: list.find((m) => m.id === id) ?? null };
      }
      case "materials.delete": {
        const id = Number(params.id ?? 0);
        this.saveMaterials(this.materials().filter((m) => m.id !== id));
        return { deleted: true };
      }
      case "materials.importRows": {
        const rows = Array.isArray(params.rows) ? (params.rows as Array<Record<string, unknown>>) : [];
        let imported = 0;
        const list = [...this.materials()];
        rows.forEach((row) => {
          if (!String(row.name ?? "").trim()) return;
          const nextId = Math.max(0, ...list.map((m) => m.id)) + 1;
          list.unshift({
            id: nextId,
            name: String(row.name),
            formula: String(row.formula ?? row.molecular_formula ?? ""),
            smiles: String(row.smiles ?? row.canonical_smiles ?? ""),
            molar_mass: row.molar_mass ? Number(row.molar_mass) : row.molecular_weight ? Number(row.molecular_weight) : null,
            category: String(row.category ?? "other"),
            is_acid: Boolean(row.is_acid),
            is_base: Boolean(row.is_base),
            ka: row.ka ? Number(row.ka) : null,
            kb: row.kb ? Number(row.kb) : null,
            color: String(row.color ?? "#4aa3ff"),
            hazard: String(row.hazard ?? ""),
            source: String(row.source ?? "import"),
            confidence: String(row.confidence ?? "user"),
          });
          imported += 1;
        });
        this.saveMaterials(list);
        return { imported, errors: [] as string[] };
      }
      case "ai.ask":
        return this.askAi(String(params.question ?? ""));
      case "ai.newSession":
        return { session_id: `local-${Date.now()}` };
      case "ai.deleteSession":
        return { session_id: `local-${Date.now()}` };
      case "history.list": {
        const experiments = this.experiments().map((e) => ({
          ...e,
          points_count: Number((e as unknown as { points_count?: number }).points_count ?? 0),
          last_ph: e.context?.measured_ph ?? null,
        }));
        return { experiments };
      }
      case "history.get": {
        const id = Number(params.id ?? 0);
        const found = this.experiments().find((e) => e.id === id);
        if (!found) throw new Error("Experiment not found");
        const points = ((found as unknown as { points?: [number, number][] }).points ?? []) as [number, number][];
        const detail: ExperimentDetail = {
          project: { id: found.id, name: found.name, created_at: found.created_at },
          context: found.context ?? {},
          points,
        };
        return detail;
      }
      case "history.delete": {
        const id = Number(params.id ?? 0);
        this.saveExperiments(this.experiments().filter((e) => e.id !== id));
        return { deleted: true };
      }
      case "history.saveCurrent": {
        const points = this.measurements.map((m) => [m.volume_ml, m.ph] as [number, number]);
        const signature = (r: { name?: unknown; context?: unknown; points?: unknown }) =>
          JSON.stringify({
            name: r.name,
            context: r.context,
            points: ((r.points as [number, number][] | undefined) ?? []).map(([v, p]) => [Number(Number(v).toFixed(4)), Number(Number(p).toFixed(6))]),
          });
        const candidate = {
          name: String(params.name ?? "Untitled experiment"),
          context: this.context(),
          points,
        };
        const dup = this.experiments().find((e) => signature(e) === signature(candidate));
        if (dup) return { id: dup.id };
        const record = {
          id: Date.now(),
          name: String(params.name ?? "Untitled experiment"),
          created_at: new Date().toISOString(),
          context: this.context(),
          points,
          points_count: points.length,
          last_ph: this.currentPh(),
        } as unknown as ExperimentSummary;
        this.saveExperiments([record, ...this.experiments()]);
        return { id: record.id };
      }
      case "settings.applyAi":
      case "settings.applyPubchemBase":
        return { applied: true };
      case "reports.export":
      case "reports.exportHistory":
      case "materials.export":
      case "project.save":
        return { path: "" };
      case "project.load":
        return { project: null };
      default:
        throw new Error(`Unknown method: ${method}`);
    }
  }

  async askAi(question: string): Promise<unknown> {
    const settings = readJson<AppSettings>(SETTINGS_KEY, {
      lang: "fa",
      theme: "dark",
      aiMode: "local",
      aiUrl: "https://api.openai.com/v1/chat/completions",
      aiModel: "gpt-4o-mini",
      aiKey: "",
      pubchemBase: "https://pubchem.ncbi.nlm.nih.gov/rest/pug",
    });
    if (settings.aiMode === "openai" && settings.aiKey) {
      const response = await fetch(settings.aiUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${settings.aiKey}`,
        },
        body: JSON.stringify({
          model: settings.aiModel,
          messages: [
            { role: "system", content: "Answer in the language of the user. Use Markdown. Do not invent pH values." },
            { role: "user", content: `${question}\n\nCurrent experiment context: ${JSON.stringify(this.context())}` },
          ],
        }),
      });
      if (!response.ok) throw new Error(`AI HTTP ${response.status}`);
      const data = (await response.json()) as { choices?: Array<{ message?: { content?: string } }> };
      const content = data.choices?.[0]?.message?.content ?? "";
      return {
        ok: true,
        markdown: content,
        parsed: null,
        internal_computation: { ph: this.currentPh(), source: "chemistry_engine" },
        context_summary: this.contextSummary(),
        session_id: "browser-openai",
      };
    }
    const ph = this.currentPh();
    const fa = /[\u0600-\u06FF]/.test(question) || settings.lang === "fa";
    const markdown = fa
      ? [
          "## تحلیل آزمایش",
          "",
          `در شرایط فعلی، اسید **${this.acid.name}** با غلظت \`${this.acid.concentration} mol/L\` و حجم \`${this.acid.volume_ml} mL\` با باز **${this.base.name}** تیتر می‌شود.`,
          "",
          "## نتیجه محاسبات",
          "",
          `- pH فعلی محاسبه‌شده توسط موتور شیمی: **${ph.toFixed(3)}**`,
          `- حجم هم‌ارزی: **${this.eqMl().toFixed(3)} mL**`,
          `- حجم افزوده‌شده: **${this.addedMl.toFixed(3)} mL**`,
          "",
          "## تفسیر",
          "",
          "با نزدیک‌شدن حجم باز افزوده به نقطه هم‌ارزی، pH با شیب بیشتری تغییر می‌کند؛ زیرا ظرفیت بافری محلول در این ناحیه کمتر می‌شود. برای عدد دقیق در هر لحظه، مقدار pH نمایش‌داده‌شده در صفحه آزمایشگاه را ملاک قرار دهید.",
          "",
          "> در نسخه مرورگر بدون کلید AI، این پاسخ محلی و آموزشی است. برای گفت‌وگوی کامل هوش مصنوعی، در تنظیمات حالت OpenAI را با کلید خود فعال کنید یا از نسخه دسکتاپ با موتور Python استفاده کنید.",
        ].join("\n")
      : [
          "## Experiment analysis",
          "",
          `Acid **${this.acid.name}** at \`${this.acid.concentration} mol/L\` and \`${this.acid.volume_ml} mL\` is being titrated with **${this.base.name}**.`,
          "",
          "## Computed result",
          "",
          `- Current pH from the chemistry engine: **${ph.toFixed(3)}**`,
          `- Equivalence volume: **${this.eqMl().toFixed(3)} mL**`,
          `- Added volume: **${this.addedMl.toFixed(3)} mL**`,
          "",
          "## Interpretation",
          "",
          "As the added base approaches the equivalence point, pH changes more steeply because buffer capacity is lowest in this region.",
          "",
          "> Browser-local mode: this is an educational local answer. Configure OpenAI mode in Settings or use the desktop app with the Python engine for full AI chat.",
        ].join("\n");
    return {
      ok: true,
      markdown,
      parsed: null,
      internal_computation: { ph, source: "chemistry_engine" },
      context_summary: this.contextSummary(),
      session_id: "browser-local",
    };
  }

  contextSummary(): string {
    return `${this.acid.name} ${this.acid.concentration} mol/L in ${this.acid.volume_ml} mL | ${this.base.name} ${this.base.concentration} mol/L | added ${this.addedMl} mL | pH ${this.currentPh().toFixed(3)}`;
  }
}

const localEngine = new LocalEngine();

function withAiParams(method: string, params: Record<string, unknown>): Record<string, unknown> {
  if (method === "ai.ask" && !params.active_page) params = { ...params, active_page: "assistant" };
  if (method === "ai.ask" && !params.active_molecule) {
    try {
      const rawMolecule = window.localStorage.getItem("scl-active-molecule");
      if (rawMolecule) params = { ...params, active_molecule: JSON.parse(rawMolecule) as unknown };
    } catch {
      /* localStorage unavailable */
    }
  }
  return params;
}

function parseVolumesLocal(question: string): { kind: "delta" | "target"; value: number } | null {
  let text = question.replace(/\u200c/g, " ").replace(/[يى]/g, "ی").replace(/ك/g, "ک");
  const digitMap: Record<string, string> = {
    "۰": "0", "۱": "1", "۲": "2", "۳": "3", "۴": "4", "۵": "5", "۶": "6", "۷": "7", "۸": "8", "۹": "9",
    "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4", "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9",
  };
  text = text.replace(/[۰-۹٠-٩]/g, (d) => digitMap[d] ?? d);
  const words: Record<string, string> = {
    "یک": "1", "دو": "2", "سه": "3", "چهار": "4", "پنج": "5", "شش": "6", "هفت": "7", "هشت": "8", "نه": "9", "ده": "10",
    one: "1", two: "2", three: "3", four: "4", five: "5", six: "6", seven: "7", eight: "8", nine: "9", ten: "10",
  };
  for (const [w, d] of Object.entries(words)) {
    text = text.replace(new RegExp(`(?<=^|\\s)${w}(?=\\s|$)`, "g"), d);
  }
  const target = text.match(/(?:به|تا)\s*(\d+(?:\.\d+)?)\s*(?:میلی\s*لیتر|میلیلیتر|ml\b)/i);
  if (target && /(برس|برسان|رسید|برسه)/.test(text)) return { kind: "target", value: Number(target[1]) };
  const m = text.match(/(\d+(?:\.\d+)?)\s*(?:میلی\s*لیتر|میلیلیتر|ml\b)/i) ?? text.match(/(?:add|اضافه|بیشتر)\s*(\d+(?:\.\d+)?)/i);
  return m ? { kind: "delta", value: Number(m[1]) } : null;
}

async function appendLocalAiExtras(method: string, params: Record<string, unknown>, result: unknown): Promise<void> {
  if (method !== "ai.ask") return;
  const activeMolecule = (params as { active_molecule?: { cid?: number | null; formula?: string; title?: string } }).active_molecule;
  const questionText = String((params as { question?: unknown }).question ?? "");
  const cidInQuestion = questionText.match(/CID\s*[-#:]?\s*(\d{1,7})/i)?.[1];
  const pubchemCid = activeMolecule?.cid ?? (cidInQuestion ? Number(cidInQuestion) : null);
  const target = result as unknown as { markdown?: string; actions?: unknown };
  let props: Awaited<ReturnType<typeof fetchPubChemProperties>> = null;
  if (pubchemCid && typeof target.markdown === "string" && !target.markdown.includes("داده PubChem")) {
    try {
      props = await fetchPubChemProperties(Number(pubchemCid));
      if (props) {
        const lines = [`- CID: **${props.cid}**`];
        if (props.formula) lines.push(`- فرمول: **${props.formula}**`);
        if (props.molarMass !== null) lines.push(`- جرم مولی: **${props.molarMass.toFixed(3)} g/mol**`);
        if (props.tpsa !== null || props.xlogp !== null) lines.push(`- TPSA: **${props.tpsa} Å²** · XLogP: **${props.xlogp}**`);
        if (props.hbd !== null) lines.push(`- دهنده/گیرنده پیوند H: **${props.hbd} / ${props.hba}**`);
        if (props.iupac) lines.push(`- نام IUPAC: ${props.iupac}`);
        target.markdown += `\n\n## داده PubChem (REST JSON)\n\n${lines.join("\n")}`;
      }
    } catch {
      /* PubChem unavailable in browser mode */
    }
  }
  // Exact engine prediction for hypothetical volume changes (browser parity
  // with the Python engine's prediction section + predict/titrant actions).
  let predictionCtx: { extra_ml: number; volume_before_ml: number; volume_after_ml: number; ph_before: number; ph_after: number; equivalence_ml: number } | null = null;
  try {
    const parsedVol = parseVolumesLocal(questionText);
    if (parsedVol && typeof target.markdown === "string") {
      const st = (await localEngine.call("lab.state", {})) as { state: { added_ml: number; ph: number; equivalence_ml: number } };
      const before = Number(st.state.added_ml ?? 0);
      const after = parsedVol.kind === "target" ? parsedVol.value : Math.max(0, before + parsedVol.value);
      const r = (await localEngine.call("lab.phAt", { volume_ml: after })) as { ph: number };
      predictionCtx = {
        extra_ml: after - before,
        volume_before_ml: before,
        volume_after_ml: after,
        ph_before: Number(st.state.ph),
        ph_after: r.ph,
        equivalence_ml: Number(st.state.equivalence_ml),
      };
      if (!target.markdown.includes("پیش‌بینی موتور") && !/engine prediction/i.test(target.markdown)) {
        const fa = /[\u0600-\u06FF]/.test(questionText);
        target.markdown += fa
          ? `\n\n## پیش‌بینی موتور علمی\n\n- حجم افزوده فعلی: **${before.toFixed(3)} mL**\n- حجم پس از تغییر: **${after.toFixed(3)} mL**\n- pH فعلی: **${predictionCtx.ph_before.toFixed(3)}**\n- pH پیش‌بینی‌شده: **${r.ph.toFixed(3)}**`
          : `\n\n## Engine prediction\n\n- Current added volume: **${before.toFixed(3)} mL**\n- Volume after change: **${after.toFixed(3)} mL**\n- Current pH: **${predictionCtx.ph_before.toFixed(3)}**\n- Predicted pH: **${r.ph.toFixed(3)}**`;
      }
    }
  } catch {
    /* prediction is optional garnish in browser extras */
  }
  if (typeof target.markdown !== "string" || target.markdown.includes("scl-actions")) return;
  const loose = (props ?? {}) as unknown as Record<string, unknown>;
  const propsTitle = typeof loose.title === "string" ? loose.title : undefined;
  const propsSmiles =
    typeof loose.smiles === "string" ? loose.smiles
    : typeof loose.canonicalSmiles === "string" ? loose.canonicalSmiles
    : undefined;
  const actions: Record<string, unknown>[] = [];
  if (pubchemCid) {
    actions.push({
      type: "open_molecule",
      cid: Number(pubchemCid),
      formula: props?.formula ?? activeMolecule?.formula ?? null,
      name: propsTitle ?? activeMolecule?.title ?? null,
    });
    if (props) {
      actions.push({
        type: "add_material",
        name: propsTitle || props.formula || `CID ${props.cid}`,
        formula: props.formula,
        cid: props.cid,
        molar_mass: props.molarMass,
        smiles: propsSmiles ?? null,
        category: "pubchem",
        source: "pubchem-json",
      });
    }
  }
  try {
    const ctx = localEngine.context();
    if (ctx.acid_name && ctx.base_name) {
      actions.push({
        type: "setup_experiment",
        acid: { name: ctx.acid_name, concentration: ctx.acid_concentration, volume_ml: ctx.acid_volume_ml },
        base: { name: ctx.base_name, concentration: ctx.base_concentration },
        indicator: ctx.indicator,
      });
    }
    const curve = localEngine.curve();
    const step = Math.max(1, Math.floor(curve.volumes.length / 48));
    const points: [number, number][] = [];
    for (let i = 0; i < curve.volumes.length; i += step) points.push([curve.volumes[i], curve.ph[i]]);
    if (points.length > 1) {
      actions.push({
        type: "chart",
        title: "منحنی تیتراسیون (محاسبه موتور)",
        x_label: "حجم افزوده (mL)",
        y_label: "pH",
        points,
        equivalence_ml: curve.equivalence_ml,
      });
    }
  } catch {
    /* local curve unavailable */
  }
  if (predictionCtx) {
    actions.push({
      type: "predict_ph",
      extra_ml: predictionCtx.extra_ml,
      volume_before_ml: predictionCtx.volume_before_ml,
      volume_after_ml: predictionCtx.volume_after_ml,
      ph_before: predictionCtx.ph_before,
      ph_after: predictionCtx.ph_after,
      equivalence_ml: predictionCtx.equivalence_ml,
    });
    try {
      const ctx2 = localEngine.context();
      if (ctx2.acid_name && ctx2.base_name) {
        actions.push({
          type: "add_titrant",
          volume_ml: predictionCtx.extra_ml,
          target_volume_ml: predictionCtx.volume_after_ml,
          ph_after: predictionCtx.ph_after,
          equivalence_ml: predictionCtx.equivalence_ml,
          acid: { name: ctx2.acid_name, concentration: ctx2.acid_concentration, volume_ml: ctx2.acid_volume_ml },
          base: { name: ctx2.base_name, concentration: ctx2.base_concentration },
          indicator: ctx2.indicator,
        });
      }
    } catch {
      /* titrant card is optional */
    }
  }
  if (actions.length) {
    target.markdown += `\n\n\`\`\`scl-actions\n${JSON.stringify(actions)}\n\`\`\``;
    target.actions = actions;
  }
}

export async function engineCall<T = unknown>(method: string, params: Record<string, unknown> = {}): Promise<T> {
  params = withAiParams(method, params);
  let localResult: T;
  if (isTauriRuntime()) {
    try {
      return (await invoke("engine_call", { method, params })) as T;
    } catch (invokeError) {
      try {
        localResult = (await localEngine.call(method, params)) as T;
      } catch {
        throw invokeError;
      }
    }
  } else {
    localResult = (await localEngine.call(method, params)) as T;
  }
  await appendLocalAiExtras(method, params, localResult);
  return localResult;
}

async function emitChunked(result: unknown, onDelta: (delta: string) => void): Promise<void> {
  const asObj = result as { markdown?: string; raw_text?: string };
  const text = asObj.markdown || asObj.raw_text || "";
  if (!text) return;
  const tokens = text.split(/(?<=[\s،؛])/);
  for (let i = 0; i < tokens.length; i += 4) {
    onDelta(tokens.slice(i, i + 4).join(""));
    await new Promise((resolve) => window.setTimeout(resolve, 14));
  }
}

export async function engineCallStream<T = unknown>(
  method: string,
  params: Record<string, unknown>,
  onDelta: (delta: string) => void,
): Promise<T> {
  const merged = withAiParams(method, params);
  if (isTauriRuntime()) {
    const streamId = `s-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
    let emitted = false;
    const { listen } = await import("@tauri-apps/api/event");
    const unlisten = await listen<{ sid?: string; delta?: string }>("engine-stream", (event) => {
      if (event.payload?.sid === streamId && event.payload.delta) {
        emitted = true;
        onDelta(event.payload.delta);
      }
    });
    try {
      return (await invoke("engine_call", {
        method,
        params: { ...merged, stream: true, stream_id: streamId },
      })) as T;
    } catch (invokeError) {
      try {
        const local = (await localEngine.call(method, merged)) as T;
        await appendLocalAiExtras(method, merged, local);
        if (!emitted) await emitChunked(local, onDelta);
        return local;
      } catch {
        throw invokeError;
      }
    } finally {
      unlisten();
    }
  }
  const local = (await localEngine.call(method, merged)) as T;
  await appendLocalAiExtras(method, merged, local);
  await emitChunked(local, onDelta);
  return local;
}

export async function engineCallToPath<T = unknown>(
  method: string,
  params: Record<string, unknown>,
  filename: string,
): Promise<T> {
  if (isTauriRuntime()) {
    try {
      return (await invoke("engine_call_to_path", { method, params, filename })) as T;
    } catch (invokeError) {
      try {
        return (await localEngine.call(method, params)) as T;
      } catch {
        throw invokeError;
      }
    }
  }
  return (await localEngine.call(method, params)) as T;
}

export async function enginePing(): Promise<{ version?: string; engine?: string; db_path?: string }> {
  return engineCall("ping");
}
