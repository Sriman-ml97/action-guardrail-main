import re

from app.repositories.policy_repository import PolicyRepository
from app.schemas.policy import PolicyCreate, PolicyUpdate, ValidationError, PolicyValidationResult


KNOWN_TOOLS = {
    "database.read", "database.delete",
    "filesystem.read", "filesystem.delete",
    "email.send",
}

VALID_ACTIONS = {"allow", "block", "require_hitl", "log_and_allow"}

VALID_OPERATORS = {">", "<", ">=", "<=", "==", "!=", "contains", "matches", "in", "not_in"}


class PolicyValidationService:

    @staticmethod
    async def validate(data: dict, db=None) -> PolicyValidationResult:
        errors: list[ValidationError] = []
        warnings: list[str] = []

        if not data.get("rule_id"):
            errors.append(ValidationError(field="rule_id", message="Rule ID is required"))
        elif not re.match(r"^[a-zA-Z0-9_-]+$", str(data["rule_id"])):
            errors.append(ValidationError(field="rule_id", message="Rule ID must contain only letters, numbers, hyphens, and underscores"))

        if db:
            existing = await PolicyRepository.get_by_rule_id(db, data.get("rule_id", ""))
            if existing:
                errors.append(ValidationError(field="rule_id", message=f"Rule ID '{data['rule_id']}' already exists"))

        if not data.get("tool"):
            errors.append(ValidationError(field="tool", message="Tool name is required"))
        elif data["tool"] not in KNOWN_TOOLS:
            warnings.append(f"Unknown tool '{data['tool']}' — it will be registered but may not be recognized")

        if not data.get("action"):
            errors.append(ValidationError(field="action", message="Action is required"))
        elif data["action"] not in VALID_ACTIONS:
            errors.append(ValidationError(
                field="action",
                message=f"Invalid action '{data['action']}'. Must be one of: {', '.join(sorted(VALID_ACTIONS))}"
            ))

        condition = data.get("condition", {})
        if not condition:
            errors.append(ValidationError(field="condition", message="Condition is required"))
        else:
            if not isinstance(condition, dict):
                errors.append(ValidationError(field="condition", message="Condition must be a JSON object"))
            else:
                for key, value in condition.items():
                    if isinstance(value, str) and value:
                        operator = None
                        for op in sorted(VALID_OPERATORS, key=len, reverse=True):
                            if value.startswith(op):
                                operator = op
                                break
                        if operator and operator not in VALID_OPERATORS:
                            errors.append(ValidationError(
                                field=f"condition.{key}",
                                message=f"Invalid operator '{operator}' in condition. Valid operators: {', '.join(sorted(VALID_OPERATORS))}"
                            ))

        return PolicyValidationResult(valid=len(errors) == 0, errors=errors, warnings=warnings)

    @staticmethod
    def validate_update(data: dict) -> PolicyValidationResult:
        errors: list[ValidationError] = []
        warnings: list[str] = []

        if "action" in data and data["action"] is not None:
            if data["action"] not in VALID_ACTIONS:
                errors.append(ValidationError(
                    field="action",
                    message=f"Invalid action '{data['action']}'"
                ))

        if "tool" in data and data["tool"] is not None:
            if data["tool"] not in KNOWN_TOOLS:
                warnings.append(f"Unknown tool '{data['tool']}'")

        return PolicyValidationResult(valid=len(errors) == 0, errors=errors, warnings=warnings)


class PolicyHotReloadService:
    _policies_cache: list | None = None
    _file_mtime: float = 0

    @staticmethod
    def get_cached_policies():
        import os
        from policies.policy_loader import PolicyLoader
        from app.core.config import settings

        current_mtime = os.path.getmtime(settings.policies_path)
        if PolicyHotReloadService._policies_cache is None or current_mtime > PolicyHotReloadService._file_mtime:
            PolicyHotReloadService._policies_cache = PolicyLoader.load(settings.policies_path)
            PolicyHotReloadService._file_mtime = current_mtime
        return PolicyHotReloadService._policies_cache
