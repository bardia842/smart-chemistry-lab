import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, SelectHTMLAttributes, TextareaHTMLAttributes } from "react";
import { useApp } from "../../store/app-store";

export function Button({
  variant = "secondary",
  size = "md",
  className = "",
  type = "button",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "secondary" | "danger" | "ghost"; size?: "sm" | "md" }) {
  const variantClass =
    variant === "primary" ? "btn-primary" : variant === "danger" ? "btn-danger" : variant === "ghost" ? "btn-ghost" : "btn-secondary";
  const sizeClass = size === "sm" ? "btn-sm" : "";
  return <button type={type} className={`btn ${variantClass} ${sizeClass} ${className}`} {...props} />;
}

export function IconButton({
  className = "",
  type = "button",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement>) {
  return <button type={type} className={`icon-button ${className}`} {...props} />;
}

export function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <label className="field">
      <span className="field-label">{label}</span>
      {children}
    </label>
  );
}

export function Input(props: InputHTMLAttributes<HTMLInputElement>) {
  return <input {...props} className={`input ${props.className ?? ""}`} />;
}

export function Textarea(props: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea {...props} className={`textarea ${props.className ?? ""}`} />;
}

export function Select(props: SelectHTMLAttributes<HTMLSelectElement>) {
  return <select {...props} className={`select ${props.className ?? ""}`} />;
}

export function Badge({ tone = "default", children }: { tone?: "default" | "success" | "danger" | "info"; children: ReactNode }) {
  const cls = tone === "success" ? "badge-success" : tone === "danger" ? "badge-danger" : tone === "info" ? "badge-info" : "";
  return <span className={`badge ${cls}`}>{children}</span>;
}

export function Spinner() {
  return (
    <div className="empty-state" role="status" aria-label="loading">
      <div className="spinner" />
    </div>
  );
}

export function EmptyState({ title, hint }: { title: string; hint?: string }) {
  return (
    <div className="empty-state">
      <strong>{title}</strong>
      {hint ? <span>{hint}</span> : null}
    </div>
  );
}

export function SwitchRow({
  label,
  hint,
  checked,
  onChange,
}: {
  label: string;
  hint?: string;
  checked: boolean;
  onChange: (value: boolean) => void;
}) {
  return (
    <div className="switch-row">
      <div>
        <div style={{ fontWeight: 600 }}>{label}</div>
        {hint ? <div className="muted small">{hint}</div> : null}
      </div>
      <button
        type="button"
        className={`switch ${checked ? "on" : ""}`}
        aria-pressed={checked}
        onClick={() => onChange(!checked)}
      />
    </div>
  );
}

export function SliderRow({
  label,
  value,
  min,
  max,
  step = 0.1,
  unit,
  onChange,
  format,
}: {
  label: string;
  value: number;
  min: number;
  max: number;
  step?: number;
  unit?: string;
  onChange: (value: number) => void;
  format?: (value: number) => string;
}) {
  const display = format ? format(value) : `${value}${unit ? ` ${unit}` : ""}`;
  return (
    <div className="field">
      <div className="row-between">
        <span className="field-label">{label}</span>
        <span className="slider-value mono">{display}</span>
      </div>
      <input
        type="range"
        className="slider"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(event) => onChange(Number(event.target.value))}
      />
    </div>
  );
}

export function Dialog({
  open,
  title,
  onClose,
  children,
}: {
  open: boolean;
  title: string;
  onClose: () => void;
  children: ReactNode;
}) {
  const { t } = useApp();
  if (!open) return null;
  return (
    <div className="dialog-backdrop" onMouseDown={onClose}>
      <div className="dialog" role="dialog" aria-modal="true" aria-label={title} onMouseDown={(event) => event.stopPropagation()}>
        <div className="row-between">
          <h2>{title}</h2>
          <Button variant="ghost" size="sm" onClick={onClose}>
            {t("بستن", "Close")}
          </Button>
        </div>
        {children}
      </div>
    </div>
  );
}
