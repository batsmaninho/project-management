import { useState, type ReactNode } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { api, ROLE_LABEL, type User, type Workspace } from "../api";
import { usePortfolios, useWorkspaces } from "../hooks";
import { DeleteWorkspaceDialog, MembersDialog, NewProjectDialog, NewWorkspaceDialog, RenameWorkspaceDialog } from "./dialogs";
import { Popover } from "./ui";
import { DuplicateProjectDialog, SaveTemplateDialog } from "./templates";

/** UI-01, UI-02 : barre latérale, repliable sur téléphone. */
export default function Layout({ user, children }: { user: User; children: ReactNode }) {
  const qc = useQueryClient();
  const location = useLocation();
  const workspaces = useWorkspaces();
  const portfolios = usePortfolios();
  const [open, setOpen] = useState(false);
  const [dialog, setDialog] = useState<ReactNode>(null);
  const close = () => setDialog(null);
  // UI-02 : sur téléphone, ouvrir une fenêtre depuis le menu latéral referme ce menu
  // UI-05 : ouvrir une fenêtre depuis le menu referme le menu (téléphone)
  const openDialog = (n: ReactNode) => { setOpen(false); setDialog(n); };

  async function logout() {
    await api("/auth/logout", { method: "POST" });
    qc.clear();
    window.location.href = "/";
  }

  return (
    <div className="app">
      <div className="mobile-bar">
        <button onClick={() => setOpen(!open)} aria-label="Menu">☰</button>
        <strong>project-management</strong>
      </div>
      {open && <div className="sidebar-backdrop" onClick={() => setOpen(false)} aria-hidden="true" />}
      <nav className={`sidebar${open ? " open" : ""}`} onClick={(e) => (e.target as HTMLElement).tagName === "A" && setOpen(false)}>
        <div className="brand">◆ project-management</div>

        <div className="section">Portefeuilles</div>
        {portfolios.data?.map((p) => (
          <NavLink key={p.id} to={`/portfolios/${p.id}`}>📊 {p.name}</NavLink>
        ))}
        {portfolios.data?.length === 0 && <div className="link small">Aucun portefeuille</div>}
        <NavLink to="/templates">📋 Mes modèles</NavLink>{/* MOD-41 */}

        <div className="section">
          Espaces
          <button className="ghost" style={{ color: "inherit", padding: "0 6px" }} title="Nouvel espace"
            onClick={() => openDialog(<NewWorkspaceDialog onClose={close} />)}>＋</button>
        </div>
        {workspaces.data?.map((ws) => (
          <WorkspaceEntry key={ws.id} ws={ws} pathname={location.pathname} openDialog={openDialog} close={close} />
        ))}

        <div className="footer">
          {user.is_superadmin && <NavLink to="/admin">⚙ Administration</NavLink>}
          <div className="who">{user.name}</div>
          <button className="side-btn" onClick={logout}>Se déconnecter</button>
        </div>
      </nav>
      <main className="main">{children}</main>
      {dialog}
    </div>
  );
}

function WorkspaceEntry({ ws, pathname, openDialog, close }: {
  ws: Workspace; pathname: string; openDialog: (n: ReactNode) => void; close: () => void;
}) {
  const [menu, setMenu] = useState(false);
  const canEdit = ws.role !== "viewer";
  return (
    <div>
      <div className="ws-name" style={{ position: "relative" }}>
        <span title={ROLE_LABEL[ws.role]}>{ws.name}</span>
        <span>
          {canEdit && <button title="Nouveau projet" onClick={() => openDialog(<NewProjectDialog workspaceId={ws.id} onClose={close} />)}>＋</button>}
          <button title="Options de l'espace" onClick={() => setMenu(true)}>⋯</button>
        </span>
        {menu && (
          <Popover onClose={() => setMenu(false)} style={{ right: 0, top: 28, color: "var(--text)" }}>
            <button className="opt" onClick={() => {
              setMenu(false);
              openDialog(<MembersDialog title={`Membres — ${ws.name}`} path={`/workspaces/${ws.id}/members`}
                roles={ROLE_LABEL} canManage={ws.role === "owner"} onClose={close} invalidate={[["workspaces"]]} />);
            }}>👥 Membres</button>
            {ws.role === "owner" && (
              <Link className="opt" to={`/workspaces/${ws.id}/audit`} onClick={() => setMenu(false)}>🕘 Journal</Link>
            )}
            {ws.role === "owner" && (
              <button className="opt" onClick={() => { setMenu(false); openDialog(<RenameWorkspaceDialog ws={ws} onClose={close} />); }}>
                ✏️ Renommer
              </button>
            )}
            {ws.role === "owner" && (
              <button className="opt danger" onClick={() => { setMenu(false); openDialog(<DeleteWorkspaceDialog ws={ws} onClose={close} />); }}>
                🗑 Supprimer l'espace
              </button>
            )}
          </Popover>
        )}
      </div>
      {ws.boards.map((b) => (
        <BoardEntry key={b.id} board={b} ws={ws} pathname={pathname} canEdit={canEdit} openDialog={openDialog} close={close} />
      ))}
      {ws.boards.length === 0 && <div className="link board-link small">Aucun projet</div>}
    </div>
  );
}

/** Projet dans la barre latérale, avec son menu « ⋯ » (DUP-10, MOD-01). */
function BoardEntry({ board, ws, pathname, canEdit, openDialog, close }: {
  board: { id: number; name: string }; ws: Workspace; pathname: string; canEdit: boolean;
  openDialog: (n: ReactNode) => void; close: () => void;
}) {
  const [menu, setMenu] = useState(false);
  return (
    <div className="board-entry">
      <NavLink to={`/boards/${board.id}`} className={({ isActive }) => `board-link${isActive || pathname === `/boards/${board.id}` ? " active" : ""}`}>
        {board.name}
      </NavLink>
      {canEdit && (
        <button className="board-menu" title="Options du projet" onClick={() => setMenu(true)}>⋯</button>
      )}
      {menu && (
        <Popover onClose={() => setMenu(false)} style={{ right: 0, top: 30, color: "var(--text)", width: 230 }}>
          <button className="opt" onClick={() => {
            setMenu(false);
            openDialog(<DuplicateProjectDialog board={{ ...board, workspace_id: ws.id }} onClose={close} />);
          }}>⧉ Dupliquer le projet</button>
          <button className="opt" onClick={() => {
            setMenu(false);
            openDialog(<SaveTemplateDialog kind="project" path={`/boards/${board.id}/template`} defaultName={board.name} onClose={close} />);
          }}>📋 Enregistrer comme modèle</button>
        </Popover>
      )}
    </div>
  );
}
