class DryRunReport:

    @staticmethod
    def display(action, result):

        print("\n========== DRY RUN ==========")

        print(f"Tool: {action.tool}")

        print(f"Parameters: {action.parameters}")

        print(f"Policy Decision: {result.outcome}")

        print(f"Matched Rule: {result.matched_rule}")

        if result.outcome == "allow":

            print("Would Execute: YES")

        elif result.outcome == "log_and_allow":

            print("Would Execute: YES (WITH AUDIT LOG)")

        elif result.outcome == "require_hitl":

            print("Would Execute: AFTER HUMAN APPROVAL")

        else:

            print("Would Execute: NO")

        print("=============================\n")