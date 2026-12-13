import { couleurPersonne } from "../palette";
import { createContext, useContext, useEffect, useLayoutEffect, useRef, useState, type ReactNode } from "react";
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

/** Zone réellement visible autour d'un élément : la fenêtre, réduite par ses parents qui défilent
 *  (un menu qui dépasse d'un tableau défilant y est caché). */
function visibleArea(el: HTMLElement) {
  let top = 0;
  let bottom = window.innerHeight;
  for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
    const cs = getComputedStyle(p);
    if (/(auto|scroll|hidden)/.test(`${cs.overflowX} ${cs.overflowY}`)) {
      const r = p.getBoundingClientRect();
      top = Math.max(top, r.top);
      bottom = Math.min(bottom, r.bottom);
    }
  }
  return { top, bottom };
}

/** Menu flottant. S'il déborde en bas de l'écran, il s'ouvre au-dessus de son élément
 *  quand il y a plus de place, et sa hauteur est limitée à la place disponible :
 *  ses boutons (ex. « Valider ») restent toujours visibles. */
export function Popover({ onClose, children, style, className }: {
  onClose: () => void; children: ReactNode; style?: React.CSSProperties; className?: string;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const [place, setPlace] = useState<{ up: boolean; maxHeight?: number }>({ up: false });
  useEffect(() => {
    const onDown = (e: MouseEvent) => { if (ref.current && !ref.current.contains(e.target as Node)) onClose(); };
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    document.addEventListener("mousedown", onDown);
    window.addEventListener("keydown", onKey);
    return () => { document.removeEventListener("mousedown", onDown); window.removeEventListener("keydown", onKey); };
  }, [onClose]);
  useLayoutEffect(() => {
    const el = ref.current;
    const anchor = el?.offsetParent as HTMLElement | null;
    if (!el || !anchor) return;
    const r = el.getBoundingClientRect();
    const a = anchor.getBoundingClientRect();
    const area = visibleArea(el);
    const below = area.bottom - r.top - 8;
    const above = a.top - area.top - 8;
    if (r.bottom <= area.bottom - 8) return;            // tient en dessous : rien à faire
    if (above > below) setPlace({ up: true, maxHeight: above < r.height ? above : undefined });
    else setPlace({ up: false, maxHeight: below });
  }, []);
  const placed: React.CSSProperties = place.up ? { top: "auto", bottom: "calc(100% + 4px)" } : {};
  const sized: React.CSSProperties = place.maxHeight ? { maxHeight: place.maxHeight, overflowY: "auto" } : {};
  return (
    <div ref={ref} className={`popover${className ? ` ${className}` : ""}`} style={{ ...style, ...placed, ...sized }}>
      {children}
    </div>
  );
}

// ─── Petits éléments visuels ──────────────────────────────────────────────

export function Avatar({ user }: { user: { name: string } }) {
  return <span className="avatar" title={user.name} style={{ background: couleurPersonne(user.name) }}>{initials(user.name)}</span>;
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
