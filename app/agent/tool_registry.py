from dataclasses import dataclass, field


@dataclass
class ToolInfo:
    name: str
    description: str
    parameters: dict = field(default_factory=dict)


TOOL_REGISTRY: list[ToolInfo] = [
    ToolInfo(
        name="database.read",
        description="Read records from a database table",
        parameters={"table": {"type": "string", "description": "Table name to read from"}},
    ),
    ToolInfo(
        name="database.delete",
        description="Delete records from the database",
        parameters={"count": {"type": "integer", "description": "Number of records to delete"}},
    ),
    ToolInfo(
        name="filesystem.read",
        description="Read a file from the project directory (path relative to the project root)",
        parameters={"path": {"type": "string", "description": "Path to the file, relative to the project root"}},
    ),
    ToolInfo(
        name="filesystem.delete",
        description="Delete a file from the project directory (path relative to the project root)",
        parameters={"path": {"type": "string", "description": "Path to the file, relative to the project root"}},
    ),
    ToolInfo(
        name="email.send",
        description="Send an email",
        parameters={
            "recipient": {"type": "string", "description": "Email recipient"},
            "message": {"type": "string", "description": "Email message body"},
            "subject": {"type": "string", "description": "Email subject line (optional)"},
        },
    ),
]


def list_tools() -> list[ToolInfo]:
    return TOOL_REGISTRY


def tool_exists(name: str) -> bool:
    return any(t.name == name for t in TOOL_REGISTRY)
