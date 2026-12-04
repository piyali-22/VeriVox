import pytest

from verivox.simulator import (
    SCENARIOS,
    run_scenario,
    run_all_scenarios
)


@pytest.mark.parametrize(
    "scenario_id",
    list(SCENARIOS)
)
def test_adversarial_scenario(scenario_id):

    result = run_scenario(scenario_id)

    assert result["passed"], result


def test_all_scenarios_executed():

    results = run_all_scenarios()

    assert len(results) == len(SCENARIOS)


def test_all_scenarios_pass():

    results = run_all_scenarios()

    assert all(
        result["passed"]
        for result in results
    )


def test_unknown_scenario():

    with pytest.raises(ValueError):

        run_scenario("INVALID")


def test_latency_recorded():

    results = run_all_scenarios()

    for scenario in results:

        for event in scenario["events"]:

            assert event["latency_ms"] >= 0


def test_scenario_isolation():

    first = run_scenario("S01")

    second = run_scenario("S02")

    assert first["passed"]

    assert second["passed"]

    assert second["events"][-1]["actual"] == "block"