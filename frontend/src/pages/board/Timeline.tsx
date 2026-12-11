// Frise chronologique partagée : onglet Gantt (DEP-40) et fenêtre d'impact (DEP-53)
import { addDays, daysBetween, formatDate, todayIso, type Timeline } from "../../api";

const MONTHS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."];

export interface Scale { from: string; days: number; dayW: number }

/** Échelle couvrant toutes les dates, avec une marge. */
export function makeScale(dates: string[], targetWidth: number, min = 8, max = 36): Scale | null {
  if (!dates.length) return null;
  const sorted = [...dates].sort();
  const from = addDays(sorted[0]!, -3);
  const days = daysBetween(from, sorted[sorted.length - 1]!) + 8;
  return { from, days, dayW: Math.max(min, Math.min(max, targetWidth / days)) };
}

export const xOf = (s: Scale, iso: string) => daysBetween(s.from, iso) * s.dayW;
export const widthOf = (s: Scale, t: Timeline) => (daysBetween(t.start, t.end) + 1) * s.dayW;

/** En-tête : mois et lignes de semaines (lundis). */
export function ScaleHeader({ scale }: { scale: Scale }) {
  const marks: { x: number; label: string; month: boolean }[] = [];
  for (let d = 0; d < scale.days; d++) {
    const iso = addDays(scale.from, d);
    const date = new Date(iso + "T00:00:00Z");
    const daysInMonth = new Date(Date.UTC(date.getUTCFullYear(), date.getUTCMonth() + 1, 0)).getUTCDate();
    const roomBeforeNextMonth = (daysInMonth - date.getUTCDate() + 1) * scale.dayW;
    if (date.getUTCDate() === 1 || (d === 0 && roomBeforeNextMonth > 70)) {
      marks.push({ x: d * scale.dayW, label: `${MONTHS[date.getUTCMonth()]} ${date.getUTCFullYear()}`, month: true });
    } else if (date.getUTCDay() === 1 && scale.dayW >= 10) {
      marks.push({ x: d * scale.dayW, label: String(date.getUTCDate()), month: false });
    }
  }
  return (
    <div className="tl-scale" style={{ width: scale.days * scale.dayW }}>
      {marks.map((m, i) => (
        <span key={i} className={m.month ? "month" : "week"} style={{ left: m.x }}>{m.label}</span>
      ))}
    </div>
  );
}

/** Repères verticaux : aujourd'hui et lignes facultatives (fin prévue, fin du planning). */
export function Markers({ scale, height, lines = [] }: {
  scale: Scale; height: number; lines?: { iso: string; color: string; label: string; dashed?: boolean }[];
}) {
  const today = todayIso();
  const all = [...lines];
  if (today >= scale.from && daysBetween(scale.from, today) <= scale.days) {
    all.push({ iso: today, color: "var(--primary)", label: "Aujourd'hui" });
  }
  return (
    <>
      {all.map((l, i) => (
        <div key={i} className="tl-marker" title={`${l.label} : ${formatDate(l.iso)}`}
          style={{ left: xOf(scale, l.iso) + scale.dayW, height, borderLeft: `2px ${l.dashed ? "dashed" : "solid"} ${l.color}` }} />
      ))}
    </>
  );
}
