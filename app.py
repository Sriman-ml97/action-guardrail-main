from models.action import Action

from policies.policy_loader import PolicyLoader

from simulator.engine import SimulationEngine


def main():

    # ----------------------------
    # Load Policies
    # ----------------------------

    policies = PolicyLoader.load(
        "policies/policies.yaml"
    )

    # ----------------------------
    # Create Engine
    # ----------------------------

    engine = SimulationEngine(
        policies
    )

    # ----------------------------
    # Action
    # ----------------------------

    action = Action(
        tool="filesystem.read",
        parameters={
            "path": "/home/user/confidential/report.pdf"
    }
)


    # ----------------------------
    # Dry Run Mode
    # ----------------------------

    DRY_RUN = True

    if DRY_RUN:

        result = engine.dry_run(action)

    else:

        result = engine.run(action)

    print(result)


if __name__ == "__main__":

    main()