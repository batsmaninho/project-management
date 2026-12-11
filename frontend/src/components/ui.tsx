import { createContext, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import {
  api, AXES, AXIS_LABEL, HEALTH_COLOR, HEALTH_LABEL, initials,
  type Axis, type Health, type UserBrief, type Weather,
} from "../api";

// ─── Messages ─────────────────────────────────────────────────────────────

const ToastContext = createContext<(msg: string) => void>(() => {});

export function ToastProvider({ children }: { children: ReactNode }) {
  const [msg, setMsg] = useState<string | null>(null);
  useEffect(() => {
    if (!msg) return;
    const t = setTimeout(() => setMsg(null), 3500);
    return () => clearTimeout(t);
  }, [msg]);
  return (
    <ToastContext.Provider value={setMsg}>
      {children}
      {msg && <div className="toast">{msg}</div>}
    </ToastContext.Provider>
  );
}

export const useToast = () => useContext(ToastContext);

/** Affiche le message d'une erreur d'API. */
export function useErrorToast() {
  const toast = useToast();
  return (e: unknown) => toast(e instanceof Error ? e.message : "Une erreur est survenue");
}

// ─── Fenêtre ──────────────────────────────────────────────────────────────

export function Modal({ title, onClose, children, footer, wide }: {
  title: string; onClose: () => void; children: ReactNode; footer?: ReactNode; wide?: boolean;
}) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  return (
    <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className={`modal${wide ? " wide" : ""}`} role="dialog" aria-label={title}>
        <div className="modal-head">
          <h2>{title}</h2>
          <button className="ghost" onClick={onClose} aria-label="Fermer">✕</button>
        </div>
        <div className="modal-body">{children}</div>
        {footer && <div className="modal-foot">{footer}</div>}
      </div>
    </div>
  );
}

// ─── Menu contextuel qui se ferme au clic extérieur ─────────────────────

export function Popover({ onClose, children, style }: { onClose: () => void; children: ReactNode; style?: React.CSSProperties }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const onDown = (e: MouseEvent) => { if (ref.current && !ref.current.contains(e.target as Node)) onClose(); };
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    document.addEventListener("mousedown", onDown);
    window.addEventListener("keydown", onKey);
    return () => { document.removeEventListener("mousedown", onDown); window.removeEventListener("keydown", onKey); };
  }, [onClose]);
  return <div ref={ref} className="popover" style={style}>{children}</div>;
}

// ─── Petits éléments visuels ──────────────────────────────────────────────

export function Avatar({ user }: { user: { name: string } }) {
  return <span className="avatar" title={user.name}>{initials(user.name)}</span>;
}

export function HealthDot({ value, overridden, title }: { value: Health; overridden?: boolean; title?: string }) {
  return (
    <span
      className={`dot${overridden ? " overridden" : ""}`}
      style={{ background: HEALTH_COLOR[value] }}
      title={title ?? HEALTH_LABEL[value]}
    />
  );
}

/** Météo affichée sur 4 axes ; le repère noir signale une surcharge du portefeuille. */
export function WeatherDots({ weather, labels = false, onClick }: {
  weather: Record<Axis, Weather>; labels?: boolean; onClick?: () => void;
}) {
  return (
    <span className={`weather${onClick ? " clickable" : ""}`} onClick={onClick}>
      {AXES.map((axis) => {
        const w = weather[axis];
        const title = `${AXIS_LABEL[axis]} : ${HEALTH_LABEL[w.shown]}${w.override ? ` (portefeuille ; chef de projet : ${HEALTH_LABEL[w.project]})` : ""}`;
        return (
          <span key={axis} className="weather-item">
            <HealthDot value={w.shown} overridden={!!w.override} title={title} />
            {labels && AXIS_LABEL[axis]}
          </span>
        );
      })}
    </span>
  );
}

export function Criticality({ value }: { value: number | null }) {
  return (
    <span className="crit" title={value ? `Criticité ${value}/5` : "Criticité non évaluée"}>
      {[1, 2, 3, 4, 5].map((n) => <span key={n} className={value && n <= value ? "on" : ""} />)}
    </span>
  );
}

/** CHG-22 : % de charge consommée, en rouge au-delà de 100 %. */
export function LoadRatio({ value }: { value: number | null }) {
  if (value == null) return <span className="muted">—</span>;
  const pct = Math.round(value * 100);
  return <strong style={pct > 100 ? { color: "var(--danger)" } : undefined}>{pct} %</strong>;
}

export function Progress({ value }: { value: number }) {
  return (
    <div className="row" title={`${Math.round(value * 100)} %`}>
      <div className="progress grow"><div style={{ width: `${Math.round(value * 100)}%` }} /></div>
      <span className="small muted">{Math.round(value * 100)} %</span>
    </div>
  );
}

/** Recherche dans l'annuaire. */
export function UserSearch({ onPick, exclude = [] }: { onPick: (u: UserBrief) => void; exclude?: number[] }) {
  const [q, setQ] = useState("");
  const [results, setResults] = useState<UserBrief[]>([]);
  useEffect(() => {
    if (!q.trim()) { setResults([]); return; }
    const t = setTimeout(() => {
      api<UserBrief[]>(`/users/search?q=${encodeURIComponent(q)}`).then(setResults).catch(() => setResults([]));
    }, 200);
    return () => clearTimeout(t);
  }, [q]);
  const shown = results.filter((u) => !exclude.includes(u.id));
  return (
    <div>
      <input placeholder="Rechercher une personne (nom ou e-mail)…" value={q} onChange={(e) => setQ(e.target.value)} />
      {shown.length > 0 && (
        <div className="search-results">
          {shown.map((u) => (
            <div key={u.id} className="opt" onClick={() => { onPick(u); setQ(""); }}>
              <Avatar user={u} /> <span>{u.name}</span> <span className="small muted">{u.email}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
