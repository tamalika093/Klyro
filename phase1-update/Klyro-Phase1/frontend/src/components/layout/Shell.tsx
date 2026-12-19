import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import {
  ArrowRightToLine,
  BookOpen,
  Library,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  Plus,
  Settings2,
  TerminalSquare,
  TriangleAlert,
  X,
} from "lucide-react";
import { getBackendHealth } from "../../api/memories";
import { useAsync } from "../../hooks/useAsync";

const NAV = [
  { to: "/", label: "Intelligence workspace", icon: TerminalSquare, end: true },
  { to: "/memories", label: "Memory explorer", icon: Library, end: false },
  { to: "/failures", label: "Failure intelligence", icon: TriangleAlert, end: false },
  { to: "/briefing", label: "What do you remember?", icon: BookOpen, end: false },
  { to: "/handoffs", label: "Agent handoffs", icon: ArrowRightToLine, end: false },
];

function readCollapsed(): boolean {
  try {
    return localStorage.getItem("klyro.sidebar") === "collapsed";
  } catch {
    return false;
  }
}

export function Wordmark() {
  return (
    <span className="wordmark" aria-label="Klyro">
      <span className="wm-bar" aria-hidden />
      <span className="wm-chev" aria-hidden>
        ›
      </span>
      <span className="wm-text">klyro</span>
    </span>
  );
}

export default function Shell() {
  const [collapsed, setCollapsed] = useState(readCollapsed);
  const [open, setOpen] = useState(false);
  const loc = useLocation();
  const health = useAsync(getBackendHealth, []);

  useEffect(() => setOpen(false), [loc.pathname]);

  const toggle = () => {
    setCollapsed((c) => {
      try {
        localStorage.setItem("klyro.sidebar", c ? "expanded" : "collapsed");
      } catch {
        /* storage unavailable: the toggle still works for this session */
      }
      return !c;
    });
  };

  const status = health.loading ? "checking" : health.error ? "offline" : "online";
  const statusText = { checking: "Checking backend", offline: "Backend offline", online: "Backend connected" }[status];

  return (
    <div className={`shell ${collapsed ? "is-collapsed" : ""} ${open ? "nav-open" : ""}`}>
      <header className="topbar">
        <button className="icon-btn" onClick={() => setOpen(true)} aria-label="Open navigation">
          <Menu size={20} />
        </button>
        <Link to="/" className="brand">
          <Wordmark />
        </Link>
      </header>
      {open && <div className="scrim" onClick={() => setOpen(false)} aria-hidden />}

      <aside className="sidebar" aria-label="Primary">
        <div className="side-top">
          <Link to="/" className="brand" aria-label="Klyro home">
            <Wordmark />
          </Link>
          <button className="icon-btn side-close" onClick={() => setOpen(false)} aria-label="Close navigation">
            <X size={18} />
          </button>
        </div>

        <Link to="/memories/new" className="btn btn-primary side-new" title="New memory">
          <Plus size={16} aria-hidden /> <span className="label">New memory</span>
        </Link>

        <nav className="side-nav">
          {NAV.map(({ to, label, icon: Icon, end }) => (
            <NavLink key={to} to={to} end={end} className="nav-link" title={label}>
              <Icon size={18} aria-hidden />
              <span className="label">{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="side-foot">
          <NavLink to="/settings" className="nav-link status-link" title={statusText}>
            <span className={`dot dot-${status}`} aria-hidden />
            <span className="label">{statusText}</span>
          </NavLink>
          <NavLink to="/settings" className="nav-link" title="Settings">
            <Settings2 size={18} aria-hidden />
            <span className="label">Settings</span>
          </NavLink>
          <button className="nav-link collapse-btn" onClick={toggle} aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}>
            {collapsed ? <PanelLeftOpen size={18} /> : <PanelLeftClose size={18} />}
            <span className="label">Collapse</span>
          </button>
        </div>
      </aside>

      <main className="main" id="main">
        <Outlet />
      </main>
    </div>
  );
}
