
import type { ReactNode } from "react";

import { SessionGate } from "@/features/auth/session-gate";
import { WorkspacePreferences } from "@/features/preferences/workspace-preferences";
import { DashboardShell } from "../../components/layout/DashboardShell";

export default function DashboardLayout({
  children,
}: {
  children: ReactNode;
}) {
  return <SessionGate><WorkspacePreferences><DashboardShell>{children}</DashboardShell></WorkspacePreferences></SessionGate>;
}