import { Bot, CheckCircle2, Database, Globe, Moon, Sun, Trash2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Badge, Button, Dialog, Field, Input, Select, Spinner } from "../components/ui";
import { engineCall, enginePing, isTauriRuntime } from "../services/engine";
import { useApp } from "../store/app-store";

export function SettingsPage() {
  const { t, settings, updateSettings, pushToast } = useApp();
  const [ping, setPing] = useState<{ version?: string; engine?: string; db_path?: string } | null>(null);
  const [testing, setTesting] = useState(false);
  const [saving, setSaving] = useState(false);
  const [confirmClear, setConfirmClear] = useState(false);

  const testEngine = useCallback(
    async (notify = false) => {
      setTesting(true);
      try {
        const data = await enginePing();
        setPing(data);
        if (notify) pushToast(t("موتور Python پاسخ داد", "Python engine responded"), `${data.engine ?? ""} v${data.version ?? ""}`);
      } catch (err) {
        if (notify) pushToast(t("اتصال به موتور ناموفق بود", "Engine connection failed"), err instanceof Error ? err.message : String(err), "error");
      } finally {
        setTesting(false);
      }
    },
    [pushToast, t],
  );

  useEffect(() => {
    void testEngine(false);
  }, [testEngine]);

  const applySettings = async (): Promise<void> => {
    setSaving(true);
    try {
      const aiMode = settings.aiMode === "openai" ? "direct" : "auto";
      await engineCall("settings.applyAi", {
        ai_mode: aiMode,
        ai_url: settings.aiUrl,
        ai_model: settings.aiModel,
        ai_key: settings.aiKey || undefined,
      });
      await engineCall("settings.applyPubchemBase", { base_url: settings.pubchemBase });
      pushToast(t("تنظیمات اعمال شد", "Settings applied"));
    } catch (err) {
      pushToast(t("اعمال تنظیمات ناموفق بود", "Apply failed"), err instanceof Error ? err.message : String(err), "error");
    } finally {
      setSaving(false);
    }
  };

  const clearLocalData = (): void => {
    [
      "scl-materials-v2",
      "scl-experiments-v2",
      "scl-chemicals-v2",
      "scl-chat-sessions-v2",
      "scl-chat-messages-v2",
    ].forEach((key) => window.localStorage.removeItem(key));
    setConfirmClear(false);
    pushToast(t("داده‌های محلی مرورگر پاک شد", "Browser local data cleared"), t("صفحه را بارگذاری مجدد کنید.", "Reload the page."));
  };

  return (
    <div className="page-stack">
      <div className="page-heading">
        <div>
          <h1>{t("تنظیمات", "Settings")}</h1>
          <p>{t("ظاهر، زبان، هوش مصنوعی و اتصال PubChem. کلید AI فقط در همین سیستم ذخیره می‌شود و هرگز در کد قرار نمی‌گیرد.", "Appearance, language, AI and PubChem connection. The AI key stays on this device and is never in code.")}</p>
        </div>
        <Badge tone={ping ? "success" : "danger"}>{ping ? t("موتور متصل", "Engine connected") : t("موتور آفلاین", "Engine offline")}</Badge>
      </div>

      {testing && !ping ? <Spinner /> : null}

      <div className="grid grid-2">
        <div className="card card-pad">
          <h3 className="card-title">
            <Globe size={18} />
            {t("زبان و ظاهر", "Language & appearance")}
          </h3>
          <div className="field">
            <span className="field-label">{t("زبان رابط", "Interface language")}</span>
            <div className="row">
              <Button variant={settings.lang === "fa" ? "primary" : "secondary"} size="sm" onClick={() => updateSettings({ lang: "fa" })}>
                فارسی (راست‌چین)
              </Button>
              <Button variant={settings.lang === "en" ? "primary" : "secondary"} size="sm" onClick={() => updateSettings({ lang: "en" })}>
                English (LTR)
              </Button>
            </div>
          </div>
          <div className="field mt-4">
            <span className="field-label">{t("تم", "Theme")}</span>
            <div className="row">
              <Button variant={settings.theme === "dark" ? "primary" : "secondary"} size="sm" onClick={() => updateSettings({ theme: "dark" })}>
                <Moon size={15} />
                {t("تیره", "Dark")}
              </Button>
              <Button variant={settings.theme === "light" ? "primary" : "secondary"} size="sm" onClick={() => updateSettings({ theme: "light" })}>
                <Sun size={15} />
                {t("روشن", "Light")}
              </Button>
              <Button variant={settings.theme === "system" ? "primary" : "secondary"} size="sm" onClick={() => updateSettings({ theme: "system" })}>
                {t("سیستم", "System")}
              </Button>
            </div>
          </div>
          <div className="muted small mt-4">
            {t("تغییر زبان جهت صفحه، اعداد و چیدمان پیام‌ها را هم‌زمان به‌روز می‌کند.", "Language switches page direction, layout and chat alignment together.")}
          </div>
        </div>

        <div className="card card-pad">
          <h3 className="card-title">
            <Database size={18} />
            {t("موتور و پایگاه داده", "Engine & database")}
          </h3>
          <div className="kv-grid">
            <div className="kv-item">
              <div className="kv-key">{t("محیط اجرا", "Runtime")}</div>
              <div className="kv-value">{isTauriRuntime() ? "Tauri 2 + Python Engine" : t("مرورگر (موتور محلی)", "Browser (local engine)")}</div>
            </div>
            <div className="kv-item">
              <div className="kv-key">{t("نسخه موتور", "Engine version")}</div>
              <div className="kv-value mono">{ping?.version ?? "—"}</div>
            </div>
            <div className="kv-item" style={{ gridColumn: "1 / -1" }}>
              <div className="kv-key">{t("مسیر پایگاه داده", "Database path")}</div>
              <div className="kv-value mono" style={{ fontSize: 12 }}>
                {ping?.db_path ?? "—"}
              </div>
            </div>
            <div className="kv-item">
              <div className="kv-key">SQLite</div>
              <div className="kv-value">{ping ? t("متصل", "Connected") : "—"}</div>
            </div>
            <div className="kv-item">
              <div className="kv-key">PubChem</div>
              <div className="kv-value mono" style={{ fontSize: 12 }}>
                {settings.pubchemBase}
              </div>
            </div>
          </div>
          <Button variant="secondary" className="mt-4" onClick={() => void testEngine(true)} disabled={testing}>
            <CheckCircle2 size={16} />
            {testing ? t("در حال تست...", "Testing...") : t("تست اتصال موتور", "Test engine")}
          </Button>
        </div>
      </div>

      <div className="card card-pad">
        <h3 className="card-title">
          <Bot size={18} />
          {t("دستیار هوشمند و PubChem", "AI Assistant & PubChem")}
        </h3>
        <div className="form-grid">
          <Field label={t("حالت دستیار", "Assistant mode")}>
            <Select value={settings.aiMode} onChange={(event) => updateSettings({ aiMode: event.target.value as "engine" | "openai" | "local" })}>
              <option value="engine">{t("موتور Python برنامه (پیشنهادی)", "App Python engine (recommended)")}</option>
              <option value="openai">OpenAI-compatible API</option>
              <option value="local">{t("پاسخ محلی آموزشی در مرورگر", "Browser local educational replies")}</option>
            </Select>
          </Field>
          <Field label={t("آدرس API", "API endpoint")}>
            <Input value={settings.aiUrl} onChange={(event) => updateSettings({ aiUrl: event.target.value })} dir="ltr" />
          </Field>
          <Field label={t("مدل", "Model")}>
            <Input value={settings.aiModel} onChange={(event) => updateSettings({ aiModel: event.target.value })} dir="ltr" />
          </Field>
          <Field label={t("کلید API هوش مصنوعی", "AI API key")}>
            <Input
              type="password"
              value={settings.aiKey}
              onChange={(event) => updateSettings({ aiKey: event.target.value })}
              placeholder="sk-..."
              dir="ltr"
              autoComplete="off"
            />
          </Field>
          <Field label="PubChem Base URL">
            <Input value={settings.pubchemBase} onChange={(event) => updateSettings({ pubchemBase: event.target.value })} dir="ltr" />
          </Field>
        </div>
        <div className="row mt-4">
          <Button variant="primary" disabled={saving} onClick={() => void applySettings()}>
            {saving ? t("در حال اعمال...", "Applying...") : t("اعمال تنظیمات موتور", "Apply engine settings")}
          </Button>
          <span className="muted small">{t("حالت موتور Python: خودکار بین Providerهای موجود انتخاب می‌کند.", "Python engine mode:auto-selects among configured providers.")}</span>
        </div>
      </div>

      <div className="grid grid-2">
        <div className="card card-pad">
          <h3 className="card-title">{t("درباره برنامه", "About")}</h3>
          <div className="kv-grid">
            <div className="kv-item">
              <div className="kv-key">{t("نسخه", "Version")}</div>
              <div className="kv-value mono">2.0.0</div>
            </div>
            <div className="kv-item">
              <div className="kv-key">{t("معماری", "Architecture")}</div>
              <div className="kv-value">Tauri 2 · React · Python · SQLite</div>
            </div>
            <div className="kv-item">
              <div className="kv-key">{t("فونت", "Font")}</div>
              <div className="kv-value">Vazirmatn (OFL-1.1)</div>
            </div>
            <div className="kv-item">
              <div className="kv-key">{t("مجوز پروژه", "Project license")}</div>
              <div className="kv-value">MIT</div>
            </div>
          </div>
        </div>
        <div className="card card-pad">
          <h3 className="card-title" style={{ color: "var(--danger)" }}>
            <Trash2 size={18} />
            {t("منطقه خطر در مرورگر", "Browser danger zone")}
          </h3>
          <p className="muted" style={{ marginTop: 0 }}>
            {t("داده‌های محلی مرورگر (مواد، تاریخچه و گفت‌وگوها) پاک می‌شود. دیتابیس SQLite نسخه دسکتاپ تحت تأثیر این دکمه نیست.", "Browser local data (materials, history and chats) will be cleared. Desktop SQLite is not affected.")}
          </p>
          <Button variant="danger" onClick={() => setConfirmClear(true)}>
            <Trash2 size={16} />
            {t("پاک‌کردن داده محلی مرورگر", "Clear browser local data")}
          </Button>
        </div>
      </div>

      <Dialog open={confirmClear} title={t("پاک‌کردن داده محلی", "Clear local data")} onClose={() => setConfirmClear(false)}>
        <p>{t("این عمل مواد ذخیره‌شده مرورگر، تاریخچه و گفت‌وگوها را حذف می‌کند.", "This removes browser saved materials, history and conversations.")}</p>
        <div className="row">
          <Button variant="danger" onClick={clearLocalData}>
            {t("بله، پاک کن", "Yes, clear")}
          </Button>
          <Button variant="secondary" onClick={() => setConfirmClear(false)}>
            {t("انصراف", "Cancel")}
          </Button>
        </div>
      </Dialog>
    </div>
  );
}
