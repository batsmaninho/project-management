import { useQuery } from "@tanstack/react-query";
import { api, type PortfolioSummary, type User, type Workspace } from "./api";

export const useMe = () => useQuery({ queryKey: ["me"], queryFn: () => api<User>("/auth/me") });
export const useWorkspaces = () => useQuery({ queryKey: ["workspaces"], queryFn: () => api<Workspace[]>("/workspaces") });
export const usePortfolios = () => useQuery({ queryKey: ["portfolios"], queryFn: () => api<PortfolioSummary[]>("/portfolios") });
