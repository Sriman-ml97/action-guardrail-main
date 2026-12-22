from evaluator.evaluator import PolicyEvaluator

from audit.audit_logger import log_action

from tools.dispatcher import ToolDispatcher

from hitl.request import ApprovalRequest

from hitl.approval import HumanApproval

from simulator.dryrun import DryRunReport


class SimulationEngine:

    def __init__(self, policies):

        self.policies = policies

    def run(self, action):

        # ----------------------------
        # Evaluate Policy
        # ----------------------------

        result = PolicyEvaluator.evaluate(
            action,
            self.policies
        )

        # ----------------------------
        # Audit Log
        # ----------------------------

        log_action(
            action,
            result
        )

    def dry_run(self, action):

        # ----------------------------
        # Evaluate Policy
        # ----------------------------

        result = PolicyEvaluator.evaluate(
            action,
            self.policies
        )

        # ----------------------------
        # Dry Run Report
        # ----------------------------

        DryRunReport.display(
            action,
            result
        )

        return result

        # ----------------------------
        # Allow
        # ----------------------------

        if result.outcome == "allow":

            tool_result = ToolDispatcher.dispatch(
                action
            )

            return tool_result

        # ----------------------------
        # Log And Allow
        # ----------------------------

        elif result.outcome == "log_and_allow":

            tool_result = ToolDispatcher.dispatch(
                action
            )

            return tool_result

        # ----------------------------
        # HITL
        # ----------------------------

        elif result.outcome == "require_hitl":

            approval_request = ApprovalRequest(

                action,

                "Action requires human approval"

            )

            approval = HumanApproval.request_approval(

                approval_request

            )

            if approval.status == "approved":

                print("\nHuman approved action.\n")

                tool_result = ToolDispatcher.dispatch(
                    action
                )

                return tool_result

            else:

                print("\nHuman rejected action.\n")

                return {

                    "status": "blocked",

                    "reason": "Human rejected action"

                }

        # ----------------------------
        # Block
        # ----------------------------

        else:

            return result