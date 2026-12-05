

import { useEffect, useState } from "react";

import {
  Activity,
  AudioLines,
  ShieldCheck,
  FlaskConical,
  Database,
  BrainCircuit,
  LayoutDashboard,
  PanelLeftClose,
  PanelLeftOpen,
  ChevronRight,
  ArrowUpRight,
  Sun,
  Moon,
  Menu,
  X,
  CircleHelp,
  RefreshCw,
  Command,
} from "lucide-react";

import { api } from "./lib/api";
import type { Health } from "./lib/api";

import Overview from "./pages/Overview";
import ConversationStudio from "./pages/ConversationStudio";
import AuditExplorer from "./pages/AuditExplorer";
import PolicyRegistry from "./pages/PolicyRegistry";
import ModelIntelligence from "./pages/ModelIntelligence";
import AdversarialLab from "./pages/AdversarialLab";

import "./App.css";
import SystemHealth from "./pages/SystemHealth";

const navigation = [
  {
    label: "WORKSPACE",
    items: [
      { name: "Overview", icon: LayoutDashboard },
      { name: "Conversation Studio", icon: AudioLines },
      { name: "Audit Explorer", icon: Database },
    ],
  },
  {
    label: "INTELLIGENCE",
    items: [
      { name: "Policy Registry", icon: ShieldCheck },
      { name: "Model Intelligence", icon: BrainCircuit },
      { name: "Adversarial Lab", icon: FlaskConical },
    ],
  },
  {
    label: "SYSTEM",
    items: [
      { name: "System Health", icon: Activity },
    ],
  },
];

function App() {
  const [page, setPage] = useState("Overview");
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  const [theme, setTheme] = useState(
    () => localStorage.getItem("verivox-theme") || "dark"
  );

  const [, setHealth] = useState<Health | null>(null);
  const [connection, setConnection] = useState("checking");
  const [checking, setChecking] = useState(false);

  async function checkHealth() {
    setChecking(true);

    try {
      const result = await api.health();

      setHealth(result);

      setConnection(
        result.status === "healthy"
          ? "online"
          : "degraded"
      );
    } catch {
      setHealth(null);
      setConnection("offline");
    } finally {
      setChecking(false);
    }
  }

  useEffect(() => {
  const initialTimer = window.setTimeout(() => {
    void checkHealth();
  }, 0);

  const timer = window.setInterval(() => {
    void checkHealth();
  }, 15000);

  return () => {
    window.clearTimeout(initialTimer);
    window.clearInterval(timer);
  };
}, []);
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("verivox-theme", theme);
  }, [theme]);

  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setMobileOpen(false);
      }
    }

    window.addEventListener("keydown", handleKeyDown);

    return () => {
      window.removeEventListener(
        "keydown",
        handleKeyDown
      );
    };
  }, []);

  function navigate(name: string) {
    setPage(name);
    setMobileOpen(false);
    window.scrollTo({ top: 0, behavior: "instant" });
  }

  const online = connection === "online";

  return (
    <div
      className={`app-shell ${collapsed ? "collapsed" : ""}`}
    >

      {mobileOpen && (
        <button
          className="mobile-overlay"
          aria-label="Close navigation"
          onClick={() => setMobileOpen(false)}
        />
      )}

      <aside
        className={`sidebar ${mobileOpen ? "mobile-open" : ""}`}
      >

        <div className="brand">
          <img
            src="/verivox.svg"
            alt="VeriVox logo"
          />

          <div className="brand-copy">
            <div className="brand-name">
              Veri<span>Vox</span>
            </div>

            <div className="brand-caption">
              SAFETY INTELLIGENCE
            </div>
          </div>

          <button
            className="icon-button collapse-button"
            aria-label="Toggle sidebar"
            onClick={() => setCollapsed(!collapsed)}
          >
            {collapsed
              ? <PanelLeftOpen size={17} />
              : <PanelLeftClose size={17} />}
          </button>

          <button
            className="icon-button mobile-close"
            aria-label="Close navigation"
            onClick={() => setMobileOpen(false)}
          >
            <X size={18} />
          </button>
        </div>

        <div className="environment">
          <div className="environment-icon">
            <Command size={17} />
          </div>

          <div className="environment-copy">
            <strong>Safety workspace</strong>
            <span>Local demonstration</span>
          </div>
        </div>

        <nav
          className="navigation"
          aria-label="Main navigation"
        >
          {navigation.map(group => (
            <div
              className="nav-group"
              key={group.label}
            >
              <div className="nav-label">
                {group.label}
              </div>

              {group.items.map(({ name, icon: Icon }) => (
                <button
                  key={name}
                  title={name}
                  aria-current={
                    page === name ? "page" : undefined
                  }
                  className={`nav-item ${page === name ? "active" : ""}`}
                  onClick={() => navigate(name)}
                >
                  <Icon
                    size={18}
                    strokeWidth={1.7}
                  />

                  <span>{name}</span>

                  {page === name && (
                    <ChevronRight
                      className="nav-arrow"
                      size={14}
                    />
                  )}
                </button>
              ))}
            </div>
          ))}
        </nav>

        <div className="sidebar-bottom">

          <a
            className="nav-item"
            href={`${import.meta.env.VITE_API_URL || "http://127.0.0.1:8000"}/docs`}
            target="_blank"
            rel="noreferrer"
            title="API documentation"
          >
            <CircleHelp
              size={18}
              strokeWidth={1.7}
            />

            <span>API documentation</span>

            <ArrowUpRight
              size={13}
              className="nav-arrow"
            />
          </a>

          <div className="sidebar-status">
            <span
              className={`status-dot ${connection}`}
            />

            <div className="status-copy">
              <strong>
                {online
                  ? "Gateway operational"
                  : connection}
              </strong>

              <span>VeriVox  |  v1.0</span>
            </div>
          </div>
        </div>
      </aside>

      <div className="main-workspace">

        <header className="topbar">

          <div className="breadcrumbs">

            <button
              className="icon-button mobile-menu"
              aria-label="Open navigation"
              onClick={() => setMobileOpen(true)}
            >
              <Menu size={21} />
            </button>

            <span className="breadcrumb-root">
              Workspace
            </span>

            <ChevronRight size={14} />

            <strong>{page}</strong>
          </div>

          <div className="topbar-actions">

            <div className="connection-status">
              <span
                className={`status-dot ${connection}`}
              />

              <span>
                {online ? "Operational" : connection}
              </span>
            </div>

            <div className="topbar-divider" />

            <button
              className="icon-button"
              title="Refresh connection"
              aria-label="Refresh connection"
              disabled={checking}
              onClick={() => void checkHealth()}
            >
              <RefreshCw
                size={17}
                className={checking ? "spinning" : ""}
              />
            </button>

            <button
              className="icon-button"
              title="Switch theme"
              aria-label="Switch theme"
              onClick={() =>
                setTheme(
                  theme === "dark" ? "light" : "dark"
                )
              }
            >
              {theme === "dark"
                ? <Sun size={18} />
                : <Moon size={18} />}
            </button>

          </div>
        </header>

        <main
          className="workspace-content"
          
        >

          <div style={{ display: page === "Conversation Studio" ? "block" : "none" }}>
           <ConversationStudio
  isVisible={page === "Conversation Studio"}
/>
          </div>

          {page === "Conversation Studio" ? null : page === "Overview" ? (

            <Overview navigate={navigate} />

          ) : page === "Audit Explorer" ? (
            <AuditExplorer />
          ) : page === "Policy Registry" ? (
            <PolicyRegistry />
          ) : page === "Model Intelligence" ? (
            <ModelIntelligence />
          ) : page === "Adversarial Lab" ? (
            <AdversarialLab />
          ) : page === "System Health" ? (
             <SystemHealth />
           
          ) : (

            <>
              <div className="page-heading">
                <div>
                  <div className="eyebrow">
                    VERIVOX WORKSPACE
                  </div>

                  <h1>{page}</h1>
                </div>
              </div>

              <div className="pending-panel">
                <Activity
                  size={30}
                  strokeWidth={1.3}
                />

                <h2>{page}</h2>

                <p>
                  This workspace is currently being
                  implemented.
                </p>

                <button
                  className="btn"
                  onClick={() => navigate("Overview")}
                >
                  Return to overview
                </button>
              </div>
            </>

          )}

        </main>

        <footer className="workspace-footer">
          <span>
            VeriVox / Financial Voice Safety Gateway
          </span>

          <span className="mono">
            LOCAL DEMO  |  v1.0.0
          </span>
        </footer>

      </div>
    </div>
  );
}

export default App;



