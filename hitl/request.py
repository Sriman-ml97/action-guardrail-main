from datetime import datetime


class ApprovalRequest:


    def __init__(
        self,
        action,
        reason
    ):

        self.action = action

        self.reason = reason

        self.timestamp = datetime.now()


        self.status = "pending"



    def approve(self):

        self.status = "approved"



    def reject(self):

        self.status = "rejected"