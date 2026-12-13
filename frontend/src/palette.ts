// UI-80 : toutes les couleurs de l'interface sont définies ici, et seulement ici.
// styles.css n'utilise que les variables CSS créées à partir de ce fichier (appliquerPalette).

/** UI-81 : palette des groupes et des étiquettes. */
export const TEINTES = {
  petrole: "#1d6f8a",
  indigo: "#4f5bd5",
  prune: "#8e4a8c",
  sauge: "#3f8f5f",
  ambre: "#d97706",
  brique: "#c2410c",
  ardoise: "#64748b",
  sable: "#b08a4a",
} as const;

/** Ordre de proposition des couleurs de groupe (un nouveau groupe prend la suivante). */
export const COULEURS_GROUPES: string[] = Object.values(TEINTES);
/** UI-81 : couleur par défaut d'un nouveau groupe ou d'une nouvelle étiquette. */
export const COULEUR_PAR_DEFAUT = TEINTES.petrole;

/** UI-83 : météo et indicateurs. */
export const METEO = { green: TEINTES.sauge, amber: TEINTES.ambre, red: TEINTES.brique } as const;

/** Couleurs de l'interface (UI-85), exposées en variables CSS `--<nom>`. */
const INTERFACE = {
  "bg": "#f5f6f8",
  "panel": "#ffffff",
  "blanc": "#ffffff",
  "sidebar": "#16303a",
  "sidebar-text": "#c3d2d8",
  "sidebar-active": "#22434f",
  "sidebar-sep": "#2b4b57",
  "text": "#1f2937",
  "muted": "#6b7280",
  "placeholder": "#a8afb9",
  "border": "#e3e6ea",
  "primary": TEINTES.petrole,
  "primary-hover": "#175a70",
  "danger": TEINTES.brique,
  "green": METEO.green,
  "amber": METEO.amber,
  "red": METEO.red,
  "jalon": TEINTES.prune,
  "fleche": "#8b93a0",
  "sans-statut": "#9aa1ab",
  "neutre-50": "#f9fafb",
  "neutre-100": "#f1f3f5",
  "neutre-200": "#e6e9ed",
  "neutre-300": "#d3d8de",
  "neutre-400": "#b9c0c9",
  "surlignage": "#fbeeb0",
  "voile": "rgba(15, 25, 35, 0.45)",
  "ombre": "rgba(15, 25, 35, 0.12)",
  "ombre-legere": "rgba(0, 0, 0, 0.08)",
  "ombre-forte": "rgba(0, 0, 0, 0.25)",
} as const;

/** Couleurs de l'interface, pour les rares endroits qui ne passent pas par une variable CSS (SVG). */
export const COULEURS = INTERFACE;
/** Statut vide ou colonne « Sans statut » du Kanban. */
export const SANS_STATUT = INTERFACE["sans-statut"];

function rgb(hex: string): [number, number, number] {
  const h = hex.replace("#", "");
  const n = parseInt(h.length === 3 ? h.split("").map((c) => c + c).join("") : h, 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

function melanger(hex: string, vers: [number, number, number], part: number): string {
  if (!/^#[0-9a-f]{3}([0-9a-f]{3})?$/i.test(hex)) return hex;
  const [r, g, b] = rgb(hex);
  const m = (a: number, z: number) => Math.round(a + (z - a) * part).toString(16).padStart(2, "0");
  return `#${m(r, vers[0])}${m(g, vers[1])}${m(b, vers[2])}`;
}

/** Fond pâle d'une couleur (badges de statut, encadrés). */
export function pale(hex: string): string { return melanger(hex, [255, 255, 255], 0.86); }
/** Bordure claire d'une couleur. */
export function claire(hex: string): string { return melanger(hex, [255, 255, 255], 0.6); }
/** Texte foncé d'une couleur, lisible sur son fond pâle (UI-32). */
export function foncee(hex: string): string { return melanger(hex, [0, 0, 0], 0.3); }

/** UI-84 : couleur de la pastille d'une personne, calculée à partir de son nom. */
export function couleurPersonne(nom: string): string {
  let h = 0;
  for (const c of nom.trim().toLowerCase()) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  return COULEURS_GROUPES[h % COULEURS_GROUPES.length]!;
}

/** Crée les variables CSS de l'interface, dont les variantes pâles et foncées des couleurs d'état. */
export function appliquerPalette(racine: HTMLElement = document.documentElement): void {
  const vars: Record<string, string> = { ...INTERFACE };
  for (const [nom, c] of Object.entries({ ...TEINTES, danger: INTERFACE.danger, primary: INTERFACE.primary,
    green: INTERFACE.green, amber: INTERFACE.amber })) {
    vars[`${nom}-pale`] = pale(c);
    vars[`${nom}-claire`] = claire(c);
    vars[`${nom}-foncee`] = foncee(c);
  }
  for (const [nom, valeur] of Object.entries(vars)) racine.style.setProperty(`--${nom}`, valeur);
}
