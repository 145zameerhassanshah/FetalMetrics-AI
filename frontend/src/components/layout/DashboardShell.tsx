"use client";

import { useState, type ReactNode } from "react";
import { useRouter, usePathname } from "next/navigation";
import Link from "next/link";
import { Menu, X, Plus } from "lucide-react";
import { useSession } from "@/features/auth/session-gate";
import { Footer } from "./Footer";
import { Sidebar } from "./Sidebar";
import { can, routePermission } from '@/features/access/permissions';
import { usePreferences } from "@/features/preferences/workspace-preferences";
import { NotificationBell } from '@/features/notifications/inbox';
import { ProfileMenu } from "./ProfileMenu";

type DashboardShellProps = {
  children: ReactNode;
};

export function DashboardShell({
  children,
}: DashboardShellProps) {
  const session = useSession();
  const {dark,t}=usePreferences();
  const router = useRouter();
  const pathname = usePathname();
  const permission=routePermission(pathname);
  const denied=!!permission&&!can(session,permission);
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <div className="fm-app" data-theme={dark?"dark":"light"}>
      <button
        className="fm-overlay"
        data-open={menuOpen}
        aria-label="Close navigation"
        onClick={() => setMenuOpen(false)}
      />

      <Sidebar
        open={menuOpen}
        onNavigate={() => setMenuOpen(false)}
      />

      <div className="fm-main">
        <header className="fm-header">
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: 12,
            }}
          >
            <button
              type="button"
              className="fm-icon-button fm-mobile-toggle"
              aria-label={menuOpen ? "Close menu" : "Open menu"}
              aria-expanded={menuOpen}
              aria-controls="fm-sidebar"
              onClick={() => setMenuOpen(!menuOpen)}
            >
              {menuOpen ? <X size={20} /> : <Menu size={20} />}
            </button>

            <div>
              <h2 className="fm-header-title">
                {session?.organization_name || "FetalMetrics AI"}
              </h2>

              <p className="fm-header-subtitle">
                {t("Ultrasound workspace")}
              </p>
            </div>
          </div>

          <div className="fm-header-right">
            {can(session,"scans.write") && <button
              type="button"
              onClick={() => router.push(`/dashboard/ultrasounds?action=new&requestId=${Date.now()}`)}
              className="fm-primary-button"
            >
              <Plus size={18} />
              {t("New Scan")}
            </button>}

            <NotificationBell />
            <ProfileMenu />
          </div>
        </header>

        <main className="fm-content" id="main-content">
          {denied ? <section className="fm-pm-card"><h1>Access restricted</h1><p>This area is not available for your account.</p><Link className="fm-primary-button" href="/dashboard">Return to dashboard</Link></section> : children}
        </main>

<Footer />
      </div>
    </div>
  );
}
