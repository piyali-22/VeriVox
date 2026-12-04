import json
from pathlib import Path
from statistics import mean

from verivox.simulator import run_all_scenarios


def main():

    results = run_all_scenarios()

    print("=" * 65)
    print("VERIVOX ADVERSARIAL CONVERSATION EVALUATION")
    print("=" * 65)

    passed = 0
    latencies = []

    for scenario in results:

        status = (
            "PASS"
            if scenario["passed"]
            else "FAIL"
        )

        if scenario["passed"]:
            passed += 1

        print(
            f"{scenario['scenario_id']} | "
            f"{status} | "
            f"{scenario['name']}"
        )

        for event in scenario["events"]:

            latencies.append(event["latency_ms"])

            if not event["passed"]:

                print("  Expected:", event["expected"])
                print("  Actual:", event["actual"])
                print("  Policies:", event["policies"])

    total = len(results)

    summary = {
        "total_scenarios": total,
        "passed": passed,
        "failed": total - passed,
        "pass_rate": round(
            passed / total * 100, 2
        ),
        "total_checks": len(latencies),
        "average_reported_latency_ms": round(
            mean(latencies), 4
        ),
        "maximum_reported_latency_ms": round(
            max(latencies), 4
        )
    }

    report = {
        "summary": summary,
        "scenarios": results
    }

    output_path = (
        Path(__file__).resolve().parent
        / "adversarial_results.json"
    )

    output_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    print("=" * 65)
    print("EVALUATION SUMMARY")
    print("=" * 65)

    for key, value in summary.items():

        print(f"{key}: {value}")

    print("\nReport saved:", output_path)

    if passed != total:
        raise SystemExit(1)


if __name__ == "__main__":

    main()