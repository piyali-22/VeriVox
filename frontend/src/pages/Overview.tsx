
import { useEffect, useState } from "react";
import {
  ArrowUpRight,
  ArrowRight,
  ShieldCheck,
  ShieldAlert,
  Activity,
  CircleCheck,
  Clock3,
  Ban,
  RefreshCw,
  AudioLines,
  Database,
  FlaskConical,
} from "lucide-react";

import "./Overview.css";

type Props = {
  navigate: (page: string) => void;
};

type Statistics = {
  total: number;
  allow: number;
  review: number;
  block: number;
};

type AuditRecord = {
  event_id: string;
  call_id: string;
  decision: string;
  processed_at: string;
  processing_time_ms: number;
};

type Benchmarks = {
  ml?: {
    accuracy: number;
    evaluation_samples: number;
    f1_macro: number;
  };
  adversarial?: {
    summary: {
      passed: number;
      total_scenarios: number;
      total_checks: number;
    };
  };
};

const BASE = `${import.meta.env.VITE_API_URL || "http://127.0.0.1:8000"}/api`;

async function request<T>(path: string): Promise<T> {
  const response = await fetch(`${BASE}/${path}`);

  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }

  return response.json();
}

export default function Overview({ navigate }: Props) {
  const [stats, setStats] = useState<Statistics | null>(null);
  const [records, setRecords] = useState<AuditRecord[]>([]);
  const [benchmarks, setBenchmarks] = useState<Benchmarks | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [updated, setUpdated] = useState("");

  async function refresh() {
    setLoading(true);
    setError("");

    try {
      const [statistics, audit, evaluation] = await Promise.all([
        request<Statistics>("statistics"),
        request<{ records: AuditRecord[] }>("audit"),
        request<Benchmarks>("benchmarks"),
      ]);

      setStats(statistics);
      setRecords(audit.records);
      setBenchmarks(evaluation);
      setUpdated(new Date().toLocaleTimeString());
    } catch {
      setError("Unable to retrieve gateway data. Check the backend connection.");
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

  const total = stats?.total ?? 0;

  const percent = (value: number) =>
    total ? (value / total) * 100 : 0;

  const allowed = percent(stats?.allow ?? 0);
  const reviewed = percent(stats?.review ?? 0);

  const metrics = [
    {
      label: "Evaluated events",
      value: stats?.total,
      detail: "All recorded decisions",
      icon: Activity,
      tone: "neutral",
    },
    {
      label: "Allowed",
      value: stats?.allow,
      detail: "Passed safety evaluation",
      icon: CircleCheck,
      tone: "allow",
    },
    {
      label: "Requires review",
      value: stats?.review,
      detail: "Human intervention required",
      icon: Clock3,
      tone: "review",
    },
    {
      label: "Blocked",
      value: stats?.block,
      detail: "Unsafe events intercepted",
      icon: Ban,
      tone: "block",
    },
  ];

  const distribution = [
    { label: "Allowed", value: stats?.allow ?? 0, tone: "allow" },
    { label: "Review", value: stats?.review ?? 0, tone: "review" },
    { label: "Blocked", value: stats?.block ?? 0, tone: "block" },
  ];

  const ml = benchmarks?.ml;
  const adversarial = benchmarks?.adversarial?.summary;

  return (
    <div className="ov-page">
      <div className="ov-heading">
        <div>
          <div className="ov-eyebrow">
            OPERATIONS / OVERVIEW
          </div>

          <h1>Safety command centre<span>.</span></h1>

          <p>
            Monitor financial conversation safety,
            policy enforcement and gateway decisions.
          </p>
        </div>

        <button
          className="ov-primary"
          onClick={() => navigate("Conversation Studio")}
        >
          <AudioLines size={17} />
          New conversation
          <ArrowUpRight size={15} />
        </button>
      </div>

      <div className="ov-toolbar">
        <div className="ov-source">
          <Database size={14} />
          Persistent audit database
        </div>

        <div className="ov-toolbar-right">
          <span>
            {updated ? `Updated ${updated}` : "Awaiting data"}
          </span>

          <button
            className="ov-refresh"
            onClick={() => void refresh()}
            disabled={loading}
            aria-label="Refresh dashboard"
          >
            <RefreshCw
              size={15}
              className={loading ? "ov-spin" : ""}
            />
          </button>
        </div>
      </div>

      {error && (
        <div className="ov-error" role="alert">
          <ShieldAlert size={18} />
          {error}
        </div>
      )}

      <section className="ov-metrics">
        {metrics.map(({ label, value, detail, icon: Icon, tone }) => (
          <article className="ov-metric" key={label}>
            <div className="ov-metric-top">
              <span>{label}</span>
              <Icon size={17} className={`ov-${tone}`} />
            </div>

            <strong className={`ov-number ov-${tone}`}>
              {value === undefined ? "—" : value.toLocaleString()}
            </strong>

            <div className="ov-metric-detail">{detail}</div>
          </article>
        ))}
      </section>

      <div className="ov-analysis">
        <section className="ov-panel">
          <header className="ov-panel-header">
            <div>
              <h2>Decision distribution</h2>
              <p>All recorded safety evaluations</p>
            </div>
            <Activity size={19} />
          </header>

          <div className="ov-distribution">
            <div
              className="ov-donut"
              style={{
                background: total
                  ? `conic-gradient(
                    #56dfb5 0% ${allowed}%,
                    #e8b66a ${allowed}% ${allowed + reviewed}%,
                    #f07878 ${allowed + reviewed}% 100%
                  )`
                  : "var(--ov-border)",
              }}
            >
              <div className="ov-donut-centre">
                <strong>{stats ? total : "—"}</strong>
                <span>TOTAL EVENTS</span>
              </div>
            </div>

            <div className="ov-legend">
              {distribution.map(item => (
                <div className="ov-legend-row" key={item.label}>
                  <span className={`ov-dot ov-bg-${item.tone}`} />
                  <span>{item.label}</span>
                  <strong>
                    {stats ? item.value : "—"}
                  </strong>
                  <small>
                    {stats ? `${percent(item.value).toFixed(1)}%` : "—"}
                  </small>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="ov-panel">
          <header className="ov-panel-header">
            <div>
              <h2>Engine evaluation</h2>
              <p>Recorded benchmark results</p>
            </div>
            <ShieldCheck size={19} />
          </header>

          <div className="ov-evaluation">
            <div className="ov-evaluation-row">
              <span>ML classification accuracy</span>
              <strong>
                {ml ? `${(ml.accuracy * 100).toFixed(2)}%` : "—"}
              </strong>
            </div>

            <div className="ov-progress">
              <div
                style={{
                  width: `${ml ? ml.accuracy * 100 : 0}%`,
                }}
              />
            </div>

            <p>
              {ml
                ? `${ml.evaluation_samples} synthetic evaluation samples`
                : "Benchmark unavailable"}
            </p>

            <div className="ov-separator" />

            <div className="ov-evaluation-row">
              <span>Adversarial scenarios</span>
              <strong>
                {adversarial
                  ? `${adversarial.passed} / ${adversarial.total_scenarios}`
                  : "—"}
              </strong>
            </div>

            <p>
              {adversarial
                ? `${adversarial.total_checks} individual safety checks`
                : "Benchmark unavailable"}
            </p>

            <button
              className="ov-link"
              onClick={() => navigate("Adversarial Lab")}
            >
              Inspect evaluation results
              <ArrowUpRight size={13} />
            </button>
          </div>
        </section>
      </div>

      <section className="ov-panel">
        <header className="ov-panel-header">
          <div>
            <h2>Recent safety events</h2>
            <p>Recorded gateway decisions</p>
          </div>

          <button
            className="ov-link"
            onClick={() => navigate("Audit Explorer")}
          >
            View audit log
            <ArrowRight size={14} />
          </button>
        </header>

        {records.length === 0 ? (
          <div className="ov-empty">
            <Database size={27} strokeWidth={1.4} />

            <h3>
              {loading
                ? "Retrieving activity"
                : error
                  ? "Activity unavailable"
                  : "Awaiting conversation activity"}
            </h3>

            <p>
              {error
                ? "Reconnect to the gateway and refresh."
                : "Evaluated events will appear here."}
            </p>

            {!loading && !error && (
              <button
                className="ov-link"
                onClick={() => navigate("Conversation Studio")}
              >
                Open conversation studio
                <ArrowRight size={14} />
              </button>
            )}
          </div>
        ) : (
          <div className="ov-table-wrap">
            <table className="ov-table">
              <thead>
                <tr>
                  <th>Event ID</th>
                  <th>Call ID</th>
                  <th>Decision</th>
                  <th>Latency</th>
                  <th>Processed</th>
                </tr>
              </thead>

              <tbody>
                {records.slice(0, 5).map((record, index) => (
                  <tr key={`${record.event_id}-${index}`}>
                    <td>{record.event_id.slice(0, 12)}</td>
                    <td>{record.call_id}</td>
                    <td>
                      <span className={`ov-decision ov-${record.decision}`}>
                        {record.decision.toUpperCase()}
                      </span>
                    </td>
                    <td>
                      {record.processing_time_ms.toFixed(2)} ms
                    </td>
                    <td>
                      {new Date(record.processed_at).toLocaleTimeString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <div className="ov-bottom">
        <FlaskConical size={14} />
        Local evaluation environment.
        Benchmark results are based on controlled test scenarios.
      </div>
    </div>
  );
}
