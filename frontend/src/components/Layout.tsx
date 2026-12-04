import { Activity, BarChart3, BookOpen, ChevronLeft, ChevronRight, Clock, Lightbulb, Menu, Moon, ScanEye, Settings, Sun } from "lucide-react";
import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { useTheme } from "../hooks/useTheme";
import { LoaderOverlay } from "./ui";
import Logo from "./Logo";

const NAV = [
  { to: "/", label: "Dashboard", icon: BarChart3, end: true },
  { to: "/live", label: "Live Monitoring", icon: ScanEye },
  { to: "/activity", label: "Activity Analysis", icon: Activity },
  { to: "/recommendations", label: "Recommandations", icon: Lightbulb },
  { to: "/history", label: "Historique", icon: Clock },
  { to: "/settings", label: "Réglages", icon: Settings },
  { to: "/about", label: "À propos", icon: BookOpen },
];

export default function Layout() {
  const { theme, toggle } = useTheme();
  const [open, setOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(() => {
    try { return localStorage.getItem("sidebar") === "collapsed"; } catch { return false; }
  });
  const location = useLocation();
  const [navBusy, setNavBusy] = useState(false);

  useEffect(() => {
    try { localStorage.setItem("sidebar", collapsed ? "collapsed" : "expanded"); } catch { /* stockage indisponible */ }
  }, [collapsed]);

  // Affiche brievement le loader pyramide lors des changements de page.
  useEffect(() => {
    setNavBusy(true);
    const id = window.setTimeout(() => setNavBusy(false), 420);
    return () => window.clearTimeout(id);
  }, [location.key]);

  return (
    <div className={`app ${collapsed ? "collapsed" : ""}`}>
      <aside className={`sidebar ${open ? "open" : ""}`} onClick={() => setOpen(false)}>
        <div className="brand">
          <span className="brand-logo"><Logo size={36} /></span>
          <span className="brand-text">Smart Office</span>
        </div>
        {NAV.map(({ to, label, icon: Icon, end }) => (
          <NavLink key={to} to={to} end={end} title={label}
            className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}>
            <Icon size={18} /> <span className="nav-label">{label}</span>
          </NavLink>
        ))}
        <button className="sidebar-toggle" aria-label="Réduire le menu"
          title={collapsed ? "Déployer le menu" : "Réduire le menu"}
          onClick={(e) => { e.stopPropagation(); setCollapsed((c) => !c); }}>
          {collapsed ? <ChevronRight size={18} /> : <ChevronLeft size={18} />}
          <span className="nav-label">Réduire</span>
        </button>
        <div className="sidebar-foot">
          Indicateurs ergonomiques uniquement.<br />Aucun diagnostic médical.
        </div>
      </aside>
      <div className="main">
        <div className="topbar">
          <button className="icon-btn menu-btn" aria-label="Ouvrir le menu" onClick={() => setOpen(true)}><Menu size={18} /></button>
          <span style={{ flex: 1 }} />
          <button className="icon-btn" onClick={toggle} aria-label="Changer le thème" title={theme === "light" ? "Mode sombre" : "Mode clair"}>
            {theme === "light" ? <Moon size={18} /> : <Sun size={18} />}
          </button>
        </div>
        <main className="content"><Outlet /></main>
      </div>
      {navBusy && <LoaderOverlay label="Chargement…" />}
    </div>
  );
}
