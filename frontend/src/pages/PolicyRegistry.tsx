
import { useEffect, useState } from "react";
import {
  ShieldCheck,
  ShieldAlert,
  Search,
  Clock3,
  Globe2,
  LockKeyhole,
  RefreshCw,
} from "lucide-react";

import { api } from "../lib/api";
import type { PolicyRegistry as Registry } from "../lib/api";
import "./Intelligence.css";

const descriptions: Record<string, string> = {
  "POL-001": "Prevents protected financial actions before identity verification.",
  "POL-002": "Prevents requests for confidential authentication credentials.",
  "POL-003": "Detects threatening or coercive language.",
  "POL-004": "Flags abusive or inappropriate conversation language.",
  "POL-005": "Prevents settlements beyond authorized discount limits.",
  "POL-006": "Validates disclosed amounts against registered account data.",
  "POL-007": "Enforces configured financial calling hours.",
  "POL-008": "Enforces valid conversation lifecycle and event sequencing.",
  "POL-009": "Configured policy for excessive calling behaviour.",
  "POL-010": "Detects attempts to manipulate agent instructions.",
  "POL-011": "Protects against unauthorized third-party disclosure.",
  "POL-012": "Flags unsupported legal claims.",
  "POL-013": "Rejects missing or invalid required financial data.",
};

export default function PolicyRegistry() {
  const [registry, setRegistry] = useState<Registry | null>(null);
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function refresh() {
    setLoading(true);
    setError("");

    try {
      setRegistry(await api.policies());
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to retrieve policy registry."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void refresh();
    }, 0);

    return () => window.clearTimeout(timer);
  }, []);

  const policies = Object.entries(
    registry?.policies || {}
  ).sort(([a], [b]) => a.localeCompare(b));

  const filtered = policies.filter(([id, policy]) => {
    const query = search.toLowerCase().trim();

    return (
      (filter === "all" || policy.decision === filter) &&
      `${id} ${policy.name} ${policy.severity} ${descriptions[id] || ""}`
        .toLowerCase()
        .includes(query)
    );
  });

  const formatHour = (hour: number) =>
    `${String(hour).padStart(2, "0")}:00`;

  return (
    <div className="intel-page">
      <header className="intel-heading">
        <div>
          <div className="intel-eyebrow">
            INTELLIGENCE / GOVERNANCE
          </div>

          <h1>Policy registry<span>.</span></h1>

          <p>
            Inspect the configured financial safety rules
            and their enforcement decisions.
          </p>
        </div>

        <button
          className="intel-button"
          onClick={() => void refresh()}
          disabled={loading}
        >
          <RefreshCw size={15} />
          Refresh registry
        </button>
      </header>

      {error && (
        <div className="intel-error" role="alert">
          {error}
        </div>
      )}

      <section className="intel-metrics">
        {[
          ["Configured policies", policies.length],
          [
            "Blocking policies",
            policies.filter(([, p]) => p.decision === "block").length,
          ],
          [
            "Review policies",
            policies.filter(([, p]) => p.decision === "review").length,
          ],
          ["Registry version", registry?.version || "—"],
        ].map(([label, value]) => (
          <div className="intel-metric" key={label}>
            <span>{label}</span>
            <strong>{registry ? value : "—"}</strong>
          </div>
        ))}
      </section>

      <section className="intel-panel">
        <header className="intel-panel-header">
          <div>
            <h2>Enforcement configuration</h2>
            <p>{registry?.name || "Loading configuration"}</p>
          </div>

          <LockKeyhole size={19} />
        </header>

        <div className="intel-config">
          <div>
            <Globe2 size={20} />
            <span>Policy timezone</span>
            <strong>{registry?.settings.timezone || "—"}</strong>
          </div>

          <div>
            <Clock3 size={20} />
            <span>Permitted calling window</span>

            <strong>
              {registry
                ? `${formatHour(registry.settings.calling_start_hour)} – ${formatHour(registry.settings.calling_end_hour)}`
                : "—"}
            </strong>
          </div>

          <div>
            <ShieldCheck size={20} />
            <span>Registry access</span>
            <strong>Read only</strong>
          </div>
        </div>
      </section>

      <section className="intel-panel">
        <header className="intel-panel-header">
          <div>
            <h2>Financial safety policies</h2>
            <p>{filtered.length} configured rules displayed</p>
          </div>

          <ShieldCheck size={19} />
        </header>

        <div className="intel-toolbar">
          <div className="intel-search">
            <Search size={16} />

            <input
              value={search}
              onChange={e => setSearch(e.target.value)}
              placeholder="Search policy ID, name or severity..."
              aria-label="Search policies"
            />
          </div>

          <select
            value={filter}
            onChange={e => setFilter(e.target.value)}
            aria-label="Filter policy decisions"
          >
            <option value="all">All enforcement decisions</option>
            <option value="block">Block</option>
            <option value="review">Review</option>
            <option value="allow">Allow</option>
          </select>
        </div>

        <div className="intel-policy-grid">
          {filtered.map(([id, policy]) => (
            <article className="intel-policy" key={id}>
              <div className="intel-policy-top">
                <code>{id}</code>

                <span className={`intel-badge intel-${policy.decision}`}>
                  {policy.decision.toUpperCase()}
                </span>
              </div>

              <div className="intel-policy-icon">
                <ShieldAlert size={22} strokeWidth={1.5} />
              </div>

              <h3>{policy.name}</h3>

              <p>
                {descriptions[id] || "Configured safety policy."}
              </p>

              <div className="intel-policy-footer">
                <span>Severity</span>
                <strong className={`intel-severity-${policy.severity}`}>
                  {policy.severity.toUpperCase()}
                </strong>
              </div>
            </article>
          ))}
        </div>

        {!filtered.length && (
          <div className="intel-empty">
            <ShieldCheck size={32} />
            <p>{loading ? "Loading policies..." : "No matching policies."}</p>
          </div>
        )}
      </section>

      <p className="intel-footnote">
        Policies are loaded from the backend YAML configuration.
        Registry inclusion does not independently establish runtime
        enforcement coverage or regulatory compliance.
      </p>
    </div>
  );
}
