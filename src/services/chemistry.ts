export interface AcidSpec {
  name: string;
  concentration: number;
  volume_ml: number;
  kind: string;
  kas: number[];
  protons: number;
}

export interface BaseSpec {
  name: string;
  concentration: number;
  kind: string;
  kb: number | null;
  hydroxides: number;
}

const KW_25 = 1.008e-14;
const STANDARD_K = 298.15;

export function kwAtTemperature(temperatureC: number): number {
  const c = Math.max(0, Math.min(100, temperatureC));
  const k = c + 273.15;
  const exponent = -(55800 / 8.314462618) * (1 / k - 1 / STANDARD_K);
  return KW_25 * Math.exp(exponent);
}

function averageNegativeCharge(h: number, kas: number[]): number {
  let denom = 1;
  let prod = 1;
  let total = 0;
  for (let i = 1; i <= kas.length; i += 1) {
    prod *= kas[i - 1];
    const term = prod / Math.pow(h, i);
    denom += term;
    total += i * term;
  }
  if (denom === 0) return 0;
  return total / denom;
}

function bisect(fn: (h: number) => number, lo: number, hi: number): number {
  let flo = fn(lo);
  const fhi = fn(hi);
  if (flo * fhi > 0) throw new Error("root not bracketed");
  let a = lo;
  let b = hi;
  for (let i = 0; i < 240; i += 1) {
    const mid = 0.5 * (a + b);
    const fm = fn(mid);
    if (fm === 0 || b - a <= 1e-13 * Math.max(mid, 1e-14)) return mid;
    if (flo * fm < 0) {
      b = mid;
    } else {
      a = mid;
      flo = fm;
    }
  }
  return 0.5 * (a + b);
}

export function solveAcidBasePh(
  acidTotal: number,
  baseTotal: number,
  acidKind: string,
  acidKas: number[],
  baseKind: string,
  baseKb: number | null,
  kw: number,
): number {
  const kaConj = baseKind === "weak" && baseKb ? kw / baseKb : null;
  const fn = (h: number): number => {
    let positive = h;
    if (baseKind === "strong") positive += baseTotal;
    else if (baseKind === "weak" && kaConj) positive += (baseTotal * h) / (h + kaConj);
    let negative = kw / h;
    if (acidKind === "strong") negative += acidTotal;
    else if (acidKas.length > 0) negative += acidTotal * averageNegativeCharge(h, acidKas);
    return positive - negative;
  };
  const hi = Math.max(acidTotal + baseTotal, 1e-6) + 1;
  const h = bisect(fn, 1e-14, hi);
  return -Math.log10(h);
}

export function phAt(acid: AcidSpec, base: BaseSpec, addedMl: number, kw: number): number {
  const totalL = (acid.volume_ml + addedMl) / 1000;
  if (totalL <= 0) return 7;
  const acidTotal = (acid.concentration * (acid.volume_ml / 1000)) / totalL;
  const baseTotal = (base.concentration * (addedMl / 1000)) / totalL;
  return solveAcidBasePh(acidTotal, baseTotal, acid.kind, acid.kas, base.kind, base.kb, kw);
}

export function equivalenceMl(acid: AcidSpec, base: BaseSpec): number {
  if (base.concentration <= 0) return 0;
  const acidMoles = acid.concentration * (acid.volume_ml / 1000);
  return ((acidMoles * acid.protons) / (base.concentration * base.hydroxides)) * 1000;
}
