import csv
import json
from datetime import datetime, timezone
from pathlib import Path


class ReportGenerator:
    def __init__(self, project_name: str = "experiment"):
        self.project_name = project_name

    def build_markdown(self, context: dict, measurements=None, ai_summary=None) -> str:
        lines = [
            f"# گزارش آزمایش: {context.get('project_name', self.project_name)}",
            "",
            f"تاریخ تولید: {datetime.now(timezone.utc).isoformat()}",
            "",
            "## مشخصات آزمایش",
        ]
        for key, value in context.items():
            if key == "project_name":
                continue
            lines.append(f"- **{key}**: {value}")
        lines.append("")
        if measurements:
            lines.append("## اندازه‌گیری‌ها")
            lines.append("")
            lines.append("| حجم افزوده‌شده (mL) | pH |")
            lines.append("|---|---|")
            for m in measurements:
                lines.append(f"| {m.get('volume_ml', 0):.2f} | {m.get('ph', 0):.3f} |")
            lines.append("")
        if ai_summary:
            lines.append("## تحلیل هوش مصنوعی")
            lines.append("")
            lines.append(ai_summary)
            lines.append("")
        return "\n".join(lines)

    def write_json(self, path: str, payload: dict) -> str:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
        return path

    def write_csv(self, path: str, measurements) -> str:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as fh:
            writer = csv.writer(fh)
            writer.writerow(["volume_ml", "ph"])
            for m in measurements:
                writer.writerow([m.get("volume_ml", 0), m.get("ph", 0)])
        return path

    def write_markdown(self, path: str, content: str) -> str:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content)
        return path

    def write_pdf(self, path: str, title, sections, chart_png=None) -> str:
        """Write a real multi-section PDF report via Matplotlib PdfPages.

        ``sections`` is a list of ``(heading, body)`` pairs; ``body`` may be
        a string or a list of ``(label, value)`` pairs. ``chart_png`` (when
        given and present) is embedded as the last page.
        """
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.backends.backend_pdf import PdfPages

        try:
            from app.styles.theme import register_fonts

            class _App:
                def setFont(self, *_a, **_k):
                    pass

            register_fonts(_App())
            family = "Vazirmatn"
        except Exception:  # noqa: BLE001 - best effort font registration
            family = "DejaVu Sans"

        def _body(value):
            if isinstance(value, (list, tuple)):
                lines = []
                for item in value:
                    if isinstance(item, (list, tuple)) and len(item) == 2:
                        lines.append(f"{item[0]}: {item[1]}")
                    else:
                        lines.append(str(item))
                return "\n".join(lines)
            return "" if value is None else str(value)

        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        with PdfPages(str(target)) as pdf:
            fig = plt.figure(figsize=(8.27, 11.69))
            fig.text(0.5, 0.72, title or "Smart Chemistry Lab — Report",
                     ha="center", fontsize=20, fontweight="bold",
                     family=family, color="#0284C7")
            fig.text(0.5, 0.64,
                     f"Generated: {datetime.now(timezone.utc).isoformat()}",
                     ha="center", fontsize=11, family=family, color="#5C718F")
            fig.text(0.5, 0.58, "Smart Chemistry Lab", ha="center",
                     fontsize=13, family=family, color="#16263F")
            plt.axis("off")
            pdf.savefig(fig)
            plt.close(fig)

            for heading, body in sections or []:
                fig = plt.figure(figsize=(8.27, 11.69))
                fig.text(0.08, 0.92, str(heading), fontsize=15,
                         fontweight="bold", family=family, color="#0284C7",
                         ha="left", va="top")
                fig.text(0.08, 0.87, _body(body), fontsize=10.5,
                         family=family, color="#16263F", ha="left",
                         va="top", wrap=True)
                plt.axis("off")
                pdf.savefig(fig)
                plt.close(fig)

            if chart_png and Path(chart_png).exists():
                image = plt.imread(str(chart_png))
                fig = plt.figure(figsize=(8.27, 11.69))
                ax = fig.add_axes([0.05, 0.15, 0.9, 0.75])
                ax.imshow(image)
                ax.axis("off")
                ax.set_title("Titration curve", family=family, fontsize=13,
                             color="#0284C7", fontweight="bold")
                pdf.savefig(fig)
                plt.close(fig)
        return str(target)
