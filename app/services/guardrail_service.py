import json
import logging
from collections import OrderedDict

from models.action import Action
from models.policy import Policy
from models.evaluation_result import EvaluationResult
from policies.policy_loader import PolicyLoader
from evaluator.evaluator import PolicyEvaluator

from app.core.config import settings

logger = logging.getLogger("action-guardrails")

REASON_MAP = {
    "delete_limit": "Delete exceeds configured threshold",
    "external_email": "External email requires human approval",
    "confidential_read": "Confidential file access will be logged",
}

_EVALUATION_CACHE_SIZE = 512


def _reason_from_rule(matched_rule: str | None) -> str:
    if matched_rule:
        return REASON_MAP.get(matched_rule, f"Matched rule: {matched_rule}")
    return "No policy matched — action allowed"


def _policy_model_to_domain(p) -> Policy:
    return Policy(
        id=p.rule_id,
        tool=p.tool,
        condition=p.condition,
        action=p.action,
    )


class LRUCache:
    def __init__(self, capacity: int):
        self._cache: OrderedDict = OrderedDict()
        self._capacity = capacity

    def get(self, key: str) -> EvaluationResult | None:
        if key not in self._cache:
            return None
        self._cache.move_to_end(key)
        return self._cache[key]

    def put(self, key: str, value: EvaluationResult) -> None:
        self._cache[key] = value
        self._cache.move_to_end(key)
        if len(self._cache) > self._capacity:
            self._cache.popitem(last=False)

    def clear(self) -> None:
        self._cache.clear()


class GuardrailService:
    def __init__(self):
        self._policies: list[Policy] = []
        self._evaluate_cache = LRUCache(_EVALUATION_CACHE_SIZE)
        self._load_from_yaml()

    def _make_cache_key(self, tool: str, parameters: dict) -> str:
        return f"{tool}:{json.dumps(parameters, sort_keys=True)}"

    def _load_from_yaml(self) -> None:
        self._policies = PolicyLoader.load(settings.policies_path)
        logger.info("Loaded %d policies from YAML", len(self._policies))

    def set_policies_from_db(self, db_policies: list) -> None:
        enabled = [p for p in db_policies if p.enabled]
        self._policies = [_policy_model_to_domain(p) for p in enabled]
        self._evaluate_cache.clear()
        logger.info("Loaded %d enabled policies from database", len(self._policies))

    @property
    def policies(self) -> list[Policy]:
        return self._policies

    @policies.setter
    def policies(self, value: list[Policy]) -> None:
        self._policies = value
        self._evaluate_cache.clear()

    def evaluate(self, tool: str, parameters: dict) -> EvaluationResult:
        key = self._make_cache_key(tool, parameters)
        cached = self._evaluate_cache.get(key)
        if cached is not None:
            return cached
        action = Action(tool=tool, parameters=parameters)
        result = PolicyEvaluator.evaluate(action, self._policies)
        self._evaluate_cache.put(key, result)
        return result

    def reload_from_yaml(self) -> int:
        self._load_from_yaml()
        self._evaluate_cache.clear()
        return len(self._policies)
