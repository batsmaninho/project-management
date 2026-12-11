import { useEffect, useState } from "react";

/** Texte modifiable en cliquant (Entrée ou perte du focus pour valider, Échap pour annuler). */
export function EditableText({ value, onSave, disabled, className, inputStyle }: {
  value: string; onSave: (v: string) => void; disabled?: boolean; className?: string; inputStyle?: React.CSSProperties;
}) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(value);
  useEffect(() => setDraft(value), [value]);
  if (disabled) return <span className={className}>{value}</span>;
  if (!editing) {
    return <span className={`editable ${className ?? ""}`} onClick={() => setEditing(true)} title="Cliquer pour modifier">{value}</span>;
  }
  const commit = () => {
    setEditing(false);
    const v = draft.trim();
    if (v && v !== value) onSave(v); else setDraft(value);
  };
  return (
    <input autoFocus value={draft} style={inputStyle} onChange={(e) => setDraft(e.target.value)} onBlur={commit}
      onKeyDown={(e) => { if (e.key === "Enter") commit(); if (e.key === "Escape") { setDraft(value); setEditing(false); } }} />
  );
}
