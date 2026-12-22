from dataclasses import dataclass, field


@dataclass
class ReadinessStatus:
    database: str = "disconnected"
    policy_engine: str = "unloaded"
    llm_provider: str = "unavailable"
    configuration: str = "valid"


readiness = ReadinessStatus()
