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
