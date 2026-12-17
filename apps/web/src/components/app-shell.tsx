"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Activity, Boxes, ClipboardCheck, Gauge, LogOut, Menu, Wrench } from "lucide-react";
import { createContext, useContext, useState, type ReactNode } from "react";

const MillRoleContext = createContext<string | undefined>(undefined);

export function useMillRole() {
  return useContext(MillRoleContext);
}

const nav = [
  { href: "/workspace", label: "Plant Overview", icon: Gauge },
  { href: "/workspace/process/simulation", label: "Simulation", icon: Activity },
  { href: "/workspace/replay", label: "Historical replay", icon: Activity },
  { href: "/workspace/connections", label: "Data connections", icon: Activity },
  { href: "/workspace/integrations", label: "Integrations", icon: Activity },
  { href: "/workspace/process/milling", label: "Milling", icon: Gauge },
  { href: "/workspace/process/clarification", label: "Clarification", icon: Gauge },
  { href: "/workspace/process/evaporation", label: "Evaporation", icon: Gauge },
  { href: "/workspace/process/crystallization", label: "Crystallization", icon: Gauge },
  { href: "/workspace/process/boilers", label: "Boilers", icon: Gauge },
  { href: "/workspace/process/power", label: "Power", icon: Gauge },
  { href: "/workspace/process/water", label: "Water", icon: Gauge },
  { href: "/workspace/operations", label: "Operations overview", icon: Boxes },
  { href: "/workspace/daily", label: "Daily Mill View", icon: Activity },
  { href: "/workspace/production", label: "Production", icon: Activity },
  { href: "/workspace/equipment", label: "Equipment", icon: Boxes },
  { href: "/workspace/breakdowns", label: "Breakdowns", icon: Wrench },
  { href: "/workspace/handovers", label: "Shift handovers", icon: ClipboardCheck },
  { href: "/workspace/process/reports", label: "Reports", icon: ClipboardCheck },
  { href: "/workspace/process/configuration", label: "Configuration", icon: Wrench },
];

export function AppShell({ children, millName, role }: { children: ReactNode; millName?: string; role?: string }) {
  const pathname = usePathname();
  const router = useRouter();
  const [menuOpen, setMenuOpen] = useState(false);
  async function signOut() {
    await fetch("/api/auth/logout", { method: "POST" });
    router.push("/login");
    router.refresh();
  }
  return <MillRoleContext.Provider value={role}><div className="app-frame">
    <aside className={`app-sidebar ${menuOpen ? "sidebar-open" : ""}`}>
      <Link className="brand-lockup app-brand" href="/"><span className="brand-mark">M</span><span>MillOS</span></Link>
      <div className="sidebar-section-label">MILL WORKSPACE</div>
      <Link className="mill-switcher" href="/select-mill" aria-label="Switch mill"><span className="mill-avatar">{millName?.slice(0, 1).toUpperCase() ?? "M"}</span><span className="mill-switcher-copy"><b>{millName ?? "Select a mill"}</b><small>Operations</small></span><span className="switch-chevron">⌄</span></Link>
      <nav className="app-nav" aria-label="Workspace navigation">{nav.map(({ href, label, icon: Icon }) => {
        const active = href === "/workspace" ? pathname === href : pathname.startsWith(href);
        const group = href === "/workspace" ? "PROCESS MONITORING" : href === "/workspace/operations" ? "OPERATIONS" : href === "/workspace/process/reports" ? "REPORTS & CONFIGURATION" : null;
        return <div key={href}>{group && <div className="nav-group-label">{group}</div>}<Link className={`app-nav-link ${active ? "active" : ""}`} href={href} onClick={() => setMenuOpen(false)}><Icon size={17} strokeWidth={1.8} /><span>{label}</span></Link></div>;
      })}</nav>
      <div className="sidebar-bottom"><div className="environment-note"><span className="env-indicator" /> Evaluation environment <span>·</span> Read-only monitoring</div><button className="signout-button" onClick={signOut}><LogOut size={16} /> Sign out</button></div>
    </aside>
    {menuOpen && <button className="sidebar-scrim" aria-label="Close navigation" onClick={() => setMenuOpen(false)} />}
    <div className="app-main"><header className="app-topbar"><button className="mobile-menu" aria-label="Open navigation" onClick={() => setMenuOpen(true)}><Menu size={19} /></button><div className="breadcrumb"><span>MillOS</span><span className="breadcrumb-slash">/</span><b>{nav.find((item) => item.href === pathname || (item.href !== "/workspace" && pathname.startsWith(item.href)))?.label ?? "Overview"}</b></div><div className="topbar-right"><span className="session-indicator"><span /> Connected session</span><div className="user-avatar" aria-label="Signed in user">U</div></div></header><div className="app-content">{children}</div></div>
  </div></MillRoleContext.Provider>;
}
