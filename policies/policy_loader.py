import yaml

from models.policy import Policy


class PolicyLoader:

    @staticmethod
    def load(path: str):

        with open(path, "r") as file:
            data = yaml.safe_load(file)

        policies = []

        for rule in data:
            policies.append(
                Policy(
                    id=rule["id"],
                    tool=rule["tool"],
                    condition=rule["condition"],
                    action=rule["action"]
                )
            )

        return policies