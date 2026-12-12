import { Navigate, Route, Routes } from "react-router-dom";
import { useMe, usePortfolios, useWorkspaces } from "./hooks";
import Layout from "./components/Layout";
import LoginPage from "./pages/LoginPage";
import BoardPage from "./pages/BoardPage";
import PortfolioPage from "./pages/PortfolioPage";
import AdminPage from "./pages/AdminPage";
import AuditPage from "./pages/AuditPage";
import PlatformAuditPage from "./pages/PlatformAuditPage";
import TemplatesPage from "./pages/TemplatesPage";

export default function App() {
  const me = useMe();
  if (me.isLoading) return null;
  if (me.isError || !me.data) return <LoginPage />;
  return (
    <Layout user={me.data}>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/boards/:id" element={<BoardPage />} />
        <Route path="/portfolios/:id" element={<PortfolioPage />} />
        <Route path="/templates" element={<TemplatesPage />} />
        <Route path="/workspaces/:id/audit" element={<AuditPage />} />
        <Route path="/admin" element={me.data.is_superadmin ? <AdminPage /> : <Navigate to="/" />} />
        <Route path="/admin/audit" element={me.data.is_superadmin ? <PlatformAuditPage /> : <Navigate to="/" />} />
        <Route path="*" element={<Navigate to="/" />} />
      </Routes>
    </Layout>
  );
}

/** UI-04 : premier portefeuille, sinon premier projet, sinon invitation à créer un espace. */
function Home() {
  const portfolios = usePortfolios();
  const workspaces = useWorkspaces();
  if (portfolios.isLoading || workspaces.isLoading) return null;
  if (portfolios.data?.length) return <Navigate to={`/portfolios/${portfolios.data[0]!.id}`} replace />;
  const board = workspaces.data?.flatMap((w) => w.boards)[0];
  if (board) return <Navigate to={`/boards/${board.id}`} replace />;
  return (
    <div className="empty">
      <h2>Bienvenue</h2>
      <p>Créez un espace de travail dans la barre latérale (« + Espace »), puis votre premier projet.</p>
    </div>
  );
}
