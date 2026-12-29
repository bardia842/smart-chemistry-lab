import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.figure import Figure


class ChartFactory:
    @staticmethod
    def titration_figure(volumes, ph, equivalence_ml=None, title="منحنی تیتراسیون") -> Figure:
        fig = Figure(figsize=(7, 4.5))
        ax = fig.add_subplot(111)
        ax.plot(volumes, ph, color="#1f6feb", linewidth=2)
        if equivalence_ml is not None:
            ax.axvline(equivalence_ml, color="#d6336c", linestyle="--", linewidth=1.2,
                       label=f"نقطه هم‌ارزی ≈ {equivalence_ml:.2f} mL")
            ax.legend(loc="best")
        ax.set_xlabel("حجم محلول افزوده‌شده (mL)")
        ax.set_ylabel("pH")
        ax.set_title(title)
        ax.grid(True, alpha=0.25)
        fig.tight_layout()
        return fig

    @staticmethod
    def ph_trend_figure(volumes, ph, title="روند تغییر pH") -> Figure:
        fig = Figure(figsize=(7, 4.0))
        ax = fig.add_subplot(111)
        ax.plot(volumes, ph, marker="o", markersize=3, color="#0b7285")
        ax.set_xlabel("زمان / حجم (mL)")
        ax.set_ylabel("pH")
        ax.set_title(title)
        ax.grid(True, alpha=0.25)
        fig.tight_layout()
        return fig

    @staticmethod
    def bar_figure(labels, values, title="مقایسه") -> Figure:
        fig = Figure(figsize=(6, 4))
        ax = fig.add_subplot(111)
        ax.bar(labels, values, color="#5c940d")
        ax.set_title(title)
        ax.grid(True, axis="y", alpha=0.25)
        fig.tight_layout()
        return fig

    @staticmethod
    def close_figure(fig: Figure):
        plt.close(fig)
