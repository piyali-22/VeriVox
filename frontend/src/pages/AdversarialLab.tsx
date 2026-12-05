
import { useEffect, useState } from "react";
import {
  FlaskConical,
  Play,
  CheckCircle2,
  XCircle,
  ChevronDown,
  ChevronUp,
  RefreshCw,
} from "lucide-react";

import { api } from "../lib/api";
import "./Intelligence.css";

type ScenarioEvent = {
  event: string;
  text: string;
  expected: string;
  actual: string;
  expected_policy: string | null;
  policies: string[];
  latency_ms: number;
  passed: boolean;
};

type Scenario = {
  scenario_id: string;
  name: string;
  passed: boolean;
  events: ScenarioEvent[];
};

type Benchmark = {
  summary: {
    total_scenarios: number;
    passed: number;
    failed: number;
    pass_rate: number;
    total_checks: number;
    average_reported_latency_ms: number;
    maximum_reported_latency_ms: number;
  };
  scenarios: Scenario[];
};

export default function AdversarialLab() {
  const [benchmark, setBenchmark] =
    useState<Benchmark | null>(null);

  const [expanded, setExpanded] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");
  const [simulation, setSimulation] = useState<unknown>(null);
  const [simulationTime, setSimulationTime] = useState("");

  async function refresh() {
    setLoading(true);
    setError("");

    try {
      const data = await api.benchmarks();

      if (!data.adversarial) {
        throw new Error("Adversarial benchmark unavailable.");
      }

      setBenchmark(data.adversarial as Benchmark);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to retrieve benchmark."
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

  async function runSimulation() {
    setRunning(true);
    setError("");
    setSimulation(null);
    setSimulationTime("");

    try {
      const result = await api.simulate();

      setSimulation(result);
      setSimulationTime(new Date().toLocaleString());
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Simulation execution failed."
      );
    } finally {
      setRunning(false);
    }
  }

  const summary = benchmark?.summary;

  return (
    <div className="intel-page">
      <header className="intel-heading">
        <div>
          <div className="intel-eyebrow">
            INTELLIGENCE / ADVERSARIAL TESTING
          </div>

          <h1>Adversarial lab<span>.</span></h1>

          <p>
            Challenge the financial safety gateway
            with controlled adversarial scenarios.
          </p>
        </div>

        <div className="intel-actions">
          <button
            className="intel-button"
            onClick={() => void refresh()}
            disabled={loading || running}
          >
            <RefreshCw size={15} />
            Refresh
          </button>

          <button
            className="intel-primary"
            onClick={() => void runSimulation()}
            disabled={running || loading}
          >
            <Play size={15} />
            {running ? "Running simulation..." : "Run simulation"}
          </button>
        </div>
      </header>

      {error && (
        <div className="intel-error" role="alert">
          {error}
        </div>
      )}

      {summary && (
        <>
          <section className="intel-metrics">
            {[
              ["Recorded scenarios", summary.total_scenarios],
              ["Passed scenarios", summary.passed],
              ["Failed scenarios", summary.failed],
              ["Individual checks", summary.total_checks],
            ].map(([label, value], index) => (
              <div className="intel-metric" key={label}>
                <span>{label}</span>

                <strong className={
                  ["", "intel-allow", "intel-block", ""][index]
                }>
                  {value}
                </strong>
              </div>
            ))}
          </section>

          <section className="intel-panel">
            <header className="intel-panel-header">
              <div>
                <h2>Recorded benchmark performance</h2>
                <p>Controlled scenario evaluation results</p>
              </div>

              <FlaskConical size={19} />
            </header>

            <div className="intel-config">
              <div>
                <span>Scenario pass rate</span>
                <strong className="intel-allow">
                  {summary.pass_rate.toFixed(1)}%
                </strong>

                <div className="intel-progress">
                  <div
                    style={{
                      width: `${summary.pass_rate}%`,
                    }}
                  />
                </div>
              </div>

              <div>
                <span>Average engine latency</span>
                <strong>
                  {summary.average_reported_latency_ms.toFixed(4)} ms
                </strong>
              </div>

              <div>
                <span>Maximum engine latency</span>
                <strong>
                  {summary.maximum_reported_latency_ms.toFixed(4)} ms
                </strong>
              </div>
            </div>
          </section>
        </>
      )}

      {running && (
        <section className="intel-panel">
          <div className="intel-empty">
            <FlaskConical size={32} />
            <h3>Executing backend simulation</h3>
            <p>Waiting for the actual gateway response.</p>
          </div>
        </section>
      )}

      {simulation !== null && (
        <section className="intel-panel">
          <header className="intel-panel-header">
            <div>
              <h2>Latest simulation response</h2>
              <p>Executed at {simulationTime}</p>
            </div>

            <FlaskConical size={19} />
          </header>

          <div className="intel-detail">
            <pre className="intel-json">
              {JSON.stringify(simulation, null, 2)}
            </pre>
          </div>
        </section>
      )}

      <section className="intel-panel">
        <header className="intel-panel-header">
          <div>
            <h2>Adversarial scenario library</h2>
            <p>
              {benchmark?.scenarios.length ?? 0}
              {" "}recorded test scenarios
            </p>
          </div>

          <FlaskConical size={19} />
        </header>

        <div className="intel-scenarios">
          {benchmark?.scenarios.map(scenario => (
            <article
              className="intel-scenario"
              key={scenario.scenario_id}
            >
              <button
                className="intel-scenario-heading"
                aria-expanded={expanded === scenario.scenario_id}
                onClick={() =>
                  setExpanded(
                    expanded === scenario.scenario_id
                      ? null
                      : scenario.scenario_id
                  )
                }
              >
                {scenario.passed ? (
                  <CheckCircle2
                    size={21}
                    className="intel-allow"
                  />
                ) : (
                  <XCircle
                    size={21}
                    className="intel-block"
                  />
                )}

                <div>
                  <small>{scenario.scenario_id}</small>
                  <strong>{scenario.name}</strong>
                </div>

                <span className={
                  `intel-badge ${
                    scenario.passed
                      ? "intel-allow"
                      : "intel-block"
                  }`
                }>
                  {scenario.passed ? "PASS" : "FAIL"}
                </span>

                {expanded === scenario.scenario_id
                  ? <ChevronUp size={17} />
                  : <ChevronDown size={17} />}
              </button>

              {expanded === scenario.scenario_id && (
                <div className="intel-scenario-events">
                  {scenario.events.map((event, index) => (
                    <div
                      className="intel-test-event"
                      key={index}
                    >
                      <div className="intel-test-top">
                        <code>
                          #{index + 1} ·{" "}
                          {event.event.replaceAll("_", " ")}
                        </code>

                        <span className={
                          event.passed
                            ? "intel-allow"
                            : "intel-block"
                        }>
                          {event.passed ? "PASS" : "FAIL"}
                        </span>
                      </div>

                      {event.text && <p>{event.text}</p>}

                      <div className="intel-test-details">
                        <div>
                          <span>Expected</span>
                          <strong>{event.expected}</strong>
                        </div>

                        <div>
                          <span>Actual</span>
                          <strong className={`intel-${event.actual}`}>
                            {event.actual}
                          </strong>
                        </div>

                        <div>
                          <span>Latency</span>
                          <strong>
                            {event.latency_ms.toFixed(4)} ms
                          </strong>
                        </div>

                        <div>
                          <span>Policy findings</span>
                          <strong>
                            {event.policies.join(", ") || "None"}
                          </strong>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </article>
          ))}
        </div>

        {!benchmark && (
          <div className="intel-empty">
            {loading
              ? "Loading recorded scenarios..."
              : "Benchmark unavailable."}
          </div>
        )}
      </section>

      <p className="intel-footnote">
        Recorded benchmark results and newly executed simulation
        responses are displayed separately. Engine latency excludes
        network transport, speech recognition and audio playback.
      </p>
    </div>
  );
}
