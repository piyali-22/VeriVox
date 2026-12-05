
import { useEffect, useState } from "react";
import {
  Database,
  Search,
  Download,
  RefreshCw,
  ShieldAlert,
  ArrowUpRight,
  X,
} from "lucide-react";

import { api } from "../lib/api";
import type { AuditResult } from "../lib/api";
import "./Intelligence.css";

export default function AuditExplorer() {
  const [records, setRecords] = useState<AuditResult[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [decision, setDecision] = useState("all");
  const [selected, setSelected] = useState<AuditResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function refresh() {
    setLoading(true);
    setError("");

    try {
      const data = await api.audit(1000);
      setRecords(data.records);
      setTotal(data.total);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to retrieve audit records."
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

  const filtered = records.filter(record => {
    const query = search.trim().toLowerCase();

    const matchesDecision =
      decision === "all" || record.decision === decision;

    const searchable = [
      record.event_id,
      record.call_id,
      record.decision,
      record.ml_label || "",
      ...record.violations.map(
        violation =>
          `${violation.policy_id} ${violation.description}`
      ),
    ].join(" ").toLowerCase();

    return matchesDecision && searchable.includes(query);
  });

  function exportRecords() {
    const blob = new Blob(
      [JSON.stringify(filtered, null, 2)],
      { type: "application/json" }
    );

    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");

    link.href = url;
    link.download =
      `verivox-audit-${new Date().toISOString().slice(0, 10)}.json`;

    link.click();

    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  return (
    <div className="intel-page">
      <header className="intel-heading">
        <div>
          <div className="intel-eyebrow">
            WORKSPACE / AUDIT TRAIL
          </div>

          <h1>Audit explorer<span>.</span></h1>

          <p>
            Investigate recorded safety decisions,
            policy violations and model assessments.
          </p>
        </div>

        <div className="intel-actions">
          <button
            className="intel-button"
            onClick={() => void refresh()}
            disabled={loading}
          >
            <RefreshCw size={15} />
            Refresh
          </button>

          <button
            className="intel-primary"
            onClick={exportRecords}
            disabled={!filtered.length || loading}
          >
            <Download size={15} />
            Export JSON
          </button>
        </div>
      </header>

      {error && (
        <div className="intel-error" role="alert">
          {error}
        </div>
      )}

      <section className="intel-metrics">
        {[
          ["Total recorded", total],
          ["Allowed in loaded records", records.filter(
            x => x.decision === "allow"
          ).length],
          ["Review in loaded records", records.filter(
            x => x.decision === "review"
          ).length],
          ["Blocked in loaded records", records.filter(
            x => x.decision === "block"
          ).length],
        ].map(([label, value], index) => (
          <div className="intel-metric" key={label}>
            <span>{label}</span>
            <strong className={
              ["", "intel-allow", "intel-review", "intel-block"][index]
            }>
              {loading && !records.length ? "—" : value}
            </strong>
          </div>
        ))}
      </section>

      <section className="intel-panel">
        <header className="intel-panel-header">
          <div>
            <h2>Persistent audit records</h2>
            <p>
              {filtered.length} matching records ·
              {records.length} loaded · {total} total
            </p>
          </div>

          <Database size={19} />
        </header>

        <div className="intel-toolbar">
          <div className="intel-search">
            <Search size={16} />

            <input
              value={search}
              onChange={e => setSearch(e.target.value)}
              placeholder="Search event, call, policy or classification..."
              aria-label="Search audit records"
            />
          </div>

          <select
            value={decision}
            onChange={e => setDecision(e.target.value)}
            aria-label="Filter by decision"
          >
            <option value="all">All decisions</option>
            <option value="allow">Allowed</option>
            <option value="review">Requires review</option>
            <option value="block">Blocked</option>
          </select>

          <button
            className="intel-button"
            onClick={() => {
              setSearch("");
              setDecision("all");
            }}
          >
            Clear filters
          </button>
        </div>

        <div className="intel-table-wrap">
          <table className="intel-table">
            <thead>
              <tr>
                <th>Event reference</th>
                <th>Decision</th>
                <th>Policies</th>
                <th>ML classification</th>
                <th>Latency</th>
                <th>Processed at</th>
                <th>Inspect</th>
              </tr>
            </thead>

            <tbody>
              {filtered.map((record, index) => (
                <tr key={`${record.event_id}-${index}`}>
                  <td>
                    <code>{record.event_id.slice(0, 12)}</code>
                    <small>{record.call_id.slice(0, 18)}</small>
                  </td>

                  <td>
                    <span className={`intel-badge intel-${record.decision}`}>
                      {record.decision.toUpperCase()}
                    </span>
                  </td>

                  <td>
                    {record.violations.map(
                      violation => violation.policy_id
                    ).join(", ") || "—"}
                  </td>

                  <td>{record.ml_label || "—"}</td>

                  <td>
                    {record.processing_time_ms.toFixed(3)} ms
                  </td>

                  <td>
                    {new Date(record.processed_at).toLocaleString()}
                  </td>

                  <td>
                    <button
                      className="intel-icon-button"
                      aria-label={`Inspect event ${record.event_id}`}
                      onClick={() => setSelected(record)}
                    >
                      <ArrowUpRight size={16} />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          {!filtered.length && (
            <div className="intel-empty">
              <Database size={32} strokeWidth={1.3} />
              <h3>
                {loading
                  ? "Retrieving audit records"
                  : "No matching records"}
              </h3>
              <p>
                Evaluate conversation events or change your filters.
              </p>
            </div>
          )}
        </div>
      </section>

      {selected && (
        <section className="intel-panel">
          <header className="intel-panel-header">
            <div>
              <h2>Event investigation</h2>
              <p>{selected.event_id}</p>
            </div>

            <button
              className="intel-icon-button"
              aria-label="Close investigation"
              onClick={() => setSelected(null)}
            >
              <X size={18} />
            </button>
          </header>

          <div className="intel-detail">
            <div className="intel-detail-grid">
              {[
                ["Decision", selected.decision.toUpperCase()],
                ["Call reference", selected.call_id],
                ["ML status", selected.ml_status],
                ["ML classification", selected.ml_label || "Unavailable"],
                [
                  "ML confidence",
                  selected.ml_confidence === null
                    ? "Unavailable"
                    : `${(selected.ml_confidence * 100).toFixed(2)}%`,
                ],
                [
                  "Engine latency",
                  `${selected.processing_time_ms.toFixed(3)} ms`,
                ],
              ].map(([label, value]) => (
                <div className="intel-detail-cell" key={label}>
                  <span>{label}</span>
                  <strong>{value}</strong>
                </div>
              ))}
            </div>

            <h3>Policy findings</h3>

            {!selected.violations.length && (
              <p className="intel-muted">
                No policy violations recorded.
              </p>
            )}

            {selected.violations.map((violation, index) => (
              <div className="intel-finding" key={index}>
                <ShieldAlert size={18} />

                <div>
                  <strong>
                    {violation.policy_id} · {violation.severity}
                  </strong>

                  <p>{violation.description}</p>

                  {violation.evidence && (
                    <small>{violation.evidence}</small>
                  )}
                </div>
              </div>
            ))}

            {selected.ml_advisory && (
              <>
                <h3>ML advisory</h3>
                <p className="intel-muted">
                  {selected.ml_advisory}
                </p>
              </>
            )}
          </div>
        </section>
      )}

      <p className="intel-footnote">
        Showing up to 1,000 latest records. Search and export apply
        to loaded records. Exported audit data may contain sensitive
        information.
      </p>
    </div>
  );
}
