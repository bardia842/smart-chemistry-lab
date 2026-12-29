import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.figure import Figure

try:
    import arabic_reshaper
    from bidi.algorithm import get_display

    def _fa(text):
        return get_display(arabic_reshaper.reshape(str(text)))

except Exception:
    def _fa(text):
        return str(text)


def _register_bundled_fonts():
    if getattr(sys, "frozen", False):
        font_dir = Path(getattr(sys, "_MEIPASS", "")) / "assets" / "fonts"
    else:
        font_dir = Path(__file__).resolve().parents[2] / "assets" / "fonts"
    if font_dir.exists():
        for font_file in sorted(font_dir.iterdir()):
            if font_file.suffix.lower() in (".ttf", ".otf"):
                try:
                    font_manager.fontManager.addfont(str(font_file))
                except Exception:
                    continue
    names = {entry.name for entry in font_manager.fontManager.ttflist}
    if "Vazirmatn" in names:
        plt.rcParams["font.family"] = "Vazirmatn"
    plt.rcParams["font.sans-serif"] = ["Vazirmatn", "Noto Sans Arabic", "DejaVu Sans"]


_register_bundled_fonts()


class ChartFactory:
    @staticmethod
    def titration_figure(volumes, ph, equivalence_ml=None, title="منحنی تیتراسیون") -> Figure:
        fig = Figure(figsize=(7, 4.5))
        ax = fig.add_subplot(111)
        ax.plot(volumes, ph, color="#0284C7", linewidth=2.2)
        if equivalence_ml is not None:
            ax.axvline(equivalence_ml, color="#E11D48", linestyle="--", linewidth=1.4,
                       label=_fa(f"نقطه هم‌ارزی ≈ {equivalence_ml:.2f} mL"))
            ax.legend(loc="best", fontsize=9)
        ax.set_xlabel(_fa("حجم محلول افزوده‌شده (mL)"))
        ax.set_ylabel("pH")
        ax.set_title(_fa(title))
        ax.grid(True, alpha=0.25)
        fig.tight_layout()
        return fig

    @staticmethod
    def ph_trend_figure(volumes, ph, title="روند تغییر pH") -> Figure:
        fig = Figure(figsize=(7, 4.0))
        ax = fig.add_subplot(111)
        ax.plot(volumes, ph, marker="o", markersize=3, color="#0F766E")
        ax.set_xlabel(_fa("زمان / حجم (mL)"))
        ax.set_ylabel("pH")
        ax.set_title(_fa(title))
        ax.grid(True, alpha=0.25)
        fig.tight_layout()
        return fig

    @staticmethod
    def bar_figure(labels, values, title="مقایسه") -> Figure:
        fig = Figure(figsize=(6, 4))
        ax = fig.add_subplot(111)
        ax.bar([_fa(label) for label in labels], values, color="#65A30D")
        ax.set_title(_fa(title))
        ax.tick_params(axis="x", labelrotation=0)
        ax.grid(True, axis="y", alpha=0.25)
        fig.tight_layout()
        return fig

    @staticmethod
    def close_figure(fig: Figure):
        plt.close(fig)
