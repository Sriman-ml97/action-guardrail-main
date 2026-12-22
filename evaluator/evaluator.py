from models.action import Action
from models.policy import Policy
from models.evaluation_result import EvaluationResult


_INTERNAL_DOMAINS: set[str] = set()


def configure_internal_domains(domains: list[str]) -> None:
    _INTERNAL_DOMAINS.clear()
    _INTERNAL_DOMAINS.update(d.lower().lstrip("@") for d in domains)


class PolicyEvaluator:

    @staticmethod
    def evaluate(action: Action, policies: list[Policy]) -> EvaluationResult:

        for policy in policies:

            # Check tool name
            if action.tool != policy.tool:
                continue

            # ----------------------------
            # Database Delete Rule
            # ----------------------------
            if action.tool == "database.delete":

                limit = int(policy.condition["count"][1:])
                actual = action.parameters["count"]

                if actual > limit:

                    return EvaluationResult(
                        outcome=policy.action,
                        matched_rule=policy.id,
                        explanation=(
                            f"Action blocked by policy '{policy.id}': "
                            f"attempted to delete {actual} records, which exceeds "
                            f"the maximum allowed threshold of {limit} records. "
                            f"Large-scale deletion requires additional authorization."
                        ),
                    )

            # ----------------------------
            # Email Rule
            # ----------------------------
            elif action.tool == "email.send":

                # Check recipient condition if defined in policy
                if "recipient" in policy.condition:
                    recipient = action.parameters.get("recipient", "")
                    required = policy.condition["recipient"]

                    if required == "external":
                        domain = recipient.lower().split("@")[-1] if "@" in recipient else recipient
                        if domain not in _INTERNAL_DOMAINS:
                            return EvaluationResult(
                                outcome=policy.action,
                                matched_rule=policy.id,
                                explanation=(
                                    f"Action flagged by policy '{policy.id}': "
                                    f"email to '{recipient}' (domain: {domain}) is "
                                    f"an external recipient. "
                                    f"External email delivery requires human-in-the-loop approval."
                                ),
                            )
                    elif required in recipient:
                        return EvaluationResult(
                            outcome=policy.action,
                            matched_rule=policy.id,
                            explanation=(
                                f"Action flagged by policy '{policy.id}': "
                                f"email to '{recipient}' matches the restricted "
                                f"domain/pattern '{required}'."
                            ),
                        )

                # Check message condition if defined in policy
                if "message" in policy.condition:
                    message = action.parameters.get("message", "")
                    keyword = policy.condition["message"].replace("*", "").strip().lower()
                    if keyword in message.lower():
                        return EvaluationResult(
                            outcome=policy.action,
                            matched_rule=policy.id,
                            explanation=(
                                f"Action blocked by policy '{policy.id}': "
                                f"message contains the restricted pattern '{keyword}'."
                            ),
                        )

            # ----------------------------
            # File Rule
            # ----------------------------
            elif action.tool == "filesystem.read":

                keyword = policy.condition["path"].replace("*", "")
                path = action.parameters["path"]

                if keyword in path:

                    return EvaluationResult(
                        outcome=policy.action,
                        matched_rule=policy.id,
                        explanation=(
                            f"Action evaluated by policy '{policy.id}': "
                            f"access to '{path}' matches the confidential "
                            f"pattern '{keyword}'. "
                            f"Access is permitted but will be monitored and logged."
                        ),
                    )

        return EvaluationResult(
            outcome="allow",
            matched_rule=None,
            explanation="No policy matched the action — automatically allowed.",
        )