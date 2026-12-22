from pydantic import BaseModel, Field


class EvaluateRequest(BaseModel):
    tool: str = Field(
        ..., description="The tool/action name to evaluate",
        examples=["database.delete"],
    )
    parameters: dict = Field(
        ..., description="Tool parameters",
        examples=[{"count": 150, "table": "users"}],
    )


class ExecuteRequest(BaseModel):
    tool: str = Field(
        ..., description="The tool/action name to execute",
        examples=["email.send"],
    )
    parameters: dict = Field(
        ..., description="Tool parameters",
        examples=[{"recipient": "external", "subject": "Hello"}],
    )
