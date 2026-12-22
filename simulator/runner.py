from policies.policy_loader import PolicyLoader

from simulator.scenarios import SCENARIOS

from simulator.engine import SimulationEngine


def main():

    policies = PolicyLoader.load(
        "policies/policies.yaml"
    )

    engine = SimulationEngine(
        policies
    )

    for scenario in SCENARIOS:

        print("\n======================")

        print(
            f"Scenario: {scenario['name']}"
        )

        result = engine.dry_run(
            scenario["action"]
        )

        print(
            "Policy Decision:",
            result.outcome
        )

        print(
            "Matched Rule:",
            result.matched_rule
        )

        print("======================")


if __name__ == "__main__":

    main()
