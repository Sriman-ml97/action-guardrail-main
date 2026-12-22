class HumanApproval:


    @staticmethod
    def request_approval(request):


        print("\nHuman Approval Required")
        print("----------------------")

        print(
            f"Tool: {request.action.tool}"
        )

        print(
            f"Parameters: {request.action.parameters}"
        )

        print(
            f"Reason: {request.reason}"
        )


        decision = input(
            "\nApprove? (yes/no): "
        )


        if decision.lower() == "yes":

            request.approve()

        else:

            request.reject()


        return request