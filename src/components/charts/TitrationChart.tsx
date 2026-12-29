import * as echarts from "echarts";
import { useEffect, useRef } from "react";
import { useApp } from "../../store/app-store";
import type { TitrationCurve } from "../../types";

export function TitrationChart({
  curve,
  currentVolume,
  currentPh,
  tall = false,
  measured,
  analytic = false,
}: {
  curve: TitrationCurve;
  currentVolume?: number;
  currentPh?: number;
  tall?: boolean;
  measured?: Array<[number, number]>;
  analytic?: boolean;
}) {
  const ref = useRef<HTMLDivElement | null>(null);
  const chartRef = useRef<echarts.ECharts | null>(null);
  const instanceId = useRef<string>("");
  const { resolvedTheme, t } = useApp();

  useEffect(() => {
    if (!ref.current) return;
    if (!chartRef.current || instanceId.current !== resolvedTheme) {
      if (chartRef.current) chartRef.current.dispose();
      chartRef.current = echarts.init(ref.current, resolvedTheme === "dark" ? "dark" : undefined);
      instanceId.current = resolvedTheme;
    }
    const chart = chartRef.current;
    const axisColor = resolvedTheme === "dark" ? "#9fb0c7" : "#54697f";
    const splitColor = resolvedTheme === "dark" ? "rgba(148,184,220,0.16)" : "rgba(30,64,100,0.12)";
    const points = curve.volumes.map((v, index) => [v, curve.ph[index]]);
    const derivative = points.map((point, index) => {
      const prev = points[Math.max(0, index - 1)];
      const next = points[Math.min(points.length - 1, index + 1)];
      const slope = next[0] === prev[0] ? 0 : (next[1] - prev[1]) / (next[0] - prev[0]);
      return [point[0], slope];
    });
    const maxSlope = derivative.reduce((best, point) => (point[1] > best[1] ? point : best), [curve.equivalence_ml, 0]);
    const theoryName = t("منحنی نظری pH", "Theoretical pH curve");
    const measuredName = t("نقاط اندازه‌گیری", "Measured points");
    const markLines: Array<Record<string, unknown>> = [
      {
        name: t("هم‌ارزی", "Equivalence"),
        xAxis: curve.equivalence_ml,
        lineStyle: { color: "#dc2626", width: 2, type: "dashed" },
        label: {
          color: "#dc2626",
          rotate: 0,
          distance: 6,
          formatter: `${curve.equivalence_ml.toFixed(2)} mL`,
          position: "insideEndTop",
        },
      },
    ];
    if (typeof currentVolume === "number" && Math.abs(currentVolume - curve.equivalence_ml) > 3) {
      markLines.push({
        name: t("نقطه فعلی", "Current"),
        xAxis: currentVolume,
        lineStyle: { color: "#0d9488", width: 2 },
        label: {
          color: "#0d9488",
          rotate: 0,
          distance: 6,
          formatter: typeof currentPh === "number" ? `pH ${currentPh.toFixed(2)}` : "",
          position: "insideEndBottom",
        },
      });
    }
    chart.setOption(
      {
        animation: false,
        legend: analytic
          ? {
              data: [theoryName, "dpH/dV", measuredName],
              textStyle: { color: axisColor },
              top: 0,
            }
          : undefined,
        tooltip: {
          trigger: "axis",
          formatter: (params: unknown) => {
            const arr = params as Array<{ value: [number, number] }>;
            const value = arr[0]?.value;
            if (!value) return "";
            return `<div dir="ltr" style="text-align:left"><b>${t("حجم", "Volume")}:</b> ${Number(value[0]).toFixed(3)} mL<br/><b>pH:</b> ${Number(value[1]).toFixed(3)}</div>`;
          },
        },
        grid: { left: 54, right: analytic ? 62 : 24, top: analytic ? 58 : 42, bottom: 48 },
        xAxis: {
          type: "value",
          name: `${t("باز افزوده‌شده", "Base added")} (mL)`,
          nameLocation: "middle",
          nameGap: 32,
          axisLabel: { color: axisColor },
          nameTextStyle: { color: axisColor },
          splitLine: { lineStyle: { color: splitColor } },
        },
        yAxis: [
          {
            type: "value",
            min: 0,
            max: 14,
            name: "pH",
            nameLocation: "middle",
            nameGap: 36,
            axisLabel: { color: axisColor },
            nameTextStyle: { color: axisColor },
            splitLine: { lineStyle: { color: splitColor } },
          },
          ...(analytic
            ? [
                {
                  type: "value" as const,
                  name: "dpH/dV",
                  nameLocation: "middle" as const,
                  nameGap: 42,
                  axisLabel: { color: axisColor },
                  nameTextStyle: { color: axisColor },
                  splitLine: { show: false },
                },
              ]
            : []),
        ],
        series: [
          {
            name: theoryName,
            type: "line",
            data: points,
            smooth: false,
            showSymbol: false,
            lineStyle: { width: 2.6, color: "#0d9488" },
            itemStyle: { color: "#0d9488" },
            areaStyle: { color: "rgba(13,148,136,0.10)" },
            markLine: { silent: true, symbol: "none", data: markLines },
            markPoint:
              typeof currentVolume === "number" && typeof currentPh === "number"
                ? {
                    symbol: "circle",
                    symbolSize: 11,
                    itemStyle: { color: "#0d9488", borderColor: "#ffffff", borderWidth: 2 },
                    label: { show: false },
                    data: [{ coord: [currentVolume, currentPh] }],
                  }
                : undefined,
          },
          ...(analytic
            ? [
                {
                  name: "dpH/dV",
                  type: "line",
                  yAxisIndex: 1,
                  data: derivative,
                  showSymbol: false,
                  smooth: false,
                  lineStyle: { width: 2, color: "#f59e0b", type: "dashed" },
                  itemStyle: { color: "#f59e0b" },
                  markPoint: {
                    symbol: "pin",
                    symbolSize: 42,
                    itemStyle: { color: "#f59e0b" },
                    label: { color: "#ffffff", fontSize: 10, formatter: `${maxSlope[0].toFixed(2)} mL` },
                    data: [{ coord: [maxSlope[0], maxSlope[1]] }],
                  },
                },
                {
                  name: measuredName,
                  type: "scatter",
                  data: measured ?? [],
                  symbolSize: 9,
                  itemStyle: { color: "#2563eb", borderColor: "#ffffff", borderWidth: 1.5 },
                  emphasis: { scale: 1.4 },
                },
              ]
            : []),
        ],
      },
      true,
    );
    const resize = (): void => chart.resize();
    window.addEventListener("resize", resize);
    const observer = new ResizeObserver(resize);
    if (ref.current) observer.observe(ref.current);
    chart.resize();
    return () => {
      window.removeEventListener("resize", resize);
      observer.disconnect();
    };
  }, [curve, currentVolume, currentPh, resolvedTheme, t, measured, analytic]);

  useEffect(() => {
    return () => {
      if (chartRef.current) chartRef.current.dispose();
      chartRef.current = null;
    };
  }, []);

  return <div ref={ref} className={`chart-box ${tall ? "tall" : ""}`} role="img" aria-label={t("نمودار تیتراسیون", "Titration curve")} />;
}
