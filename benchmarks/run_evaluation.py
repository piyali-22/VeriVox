import json
import subprocess
import sys

from pathlib import Path
from time import perf_counter


ROOT = Path(__file__).resolve().parents[1]


def main():

    started = perf_counter()

    checks = [
        (
            "Backend regression tests",
            ["-m", "pytest", "-q"]
        ),
        (
            "Adversarial safety evaluation",
            ["benchmarks/run_adversarial.py"]
        ),
        (
            "Call-level sample evaluation",
            [
                "benchmarks/run_call_scale.py",
                "--calls", "100",
                "--batch-size", "20",
                "--output", "call_scale_sample.json"
            ]
        )
    ]

    results = []

    print("=" * 60, flush=True)
    print("VERIVOX AUTOMATED EVALUATION", flush=True)
    print("=" * 60, flush=True)

    for name, arguments in checks:

        print(f"\nRunning: {name}", flush=True)

        step_started = perf_counter()

        result = subprocess.run(
            [sys.executable, *arguments],
            cwd=ROOT
        )

        passed = result.returncode == 0

        results.append({
            "check": name,
            "passed": passed,
            "elapsed_seconds": round(
                perf_counter() - step_started, 4
            )
        })

        if not passed:
            print(f"\nFAILED: {name}")
            raise SystemExit(result.returncode)

    elapsed = perf_counter() - started

    report = {
        "status": "passed",
        "checks_passed": len(results),
        "checks": results,
        "evaluation_seconds": round(elapsed, 4),
        "evaluation_under_180_seconds": elapsed < 180,
        "includes_image_build_time": False
    }

    print("\n" + "=" * 60)
    print(json.dumps(report, indent=2))
    print("=" * 60)

    print("\nALL EVALUATION CHECKS PASSED")


if __name__ == "__main__":
    main()