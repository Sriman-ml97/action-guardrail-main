import logging

from sqlalchemy.ext.asyncio import AsyncSession

from models.action import Action
from tools.dispatcher import ToolDispatcher
from app.services.guardrail_service import GuardrailService, _reason_from_rule
from app.repositories.audit_repository import AuditRepository
from app.repositories.hitl_repository import HITLRepository

logger = logging.getLogger("action-guardrails")


class ToolExecutor:

    def __init__(self, guardrail_service: GuardrailService):
        self.guardrail = guardrail_service

    async def execute(
        self,
        tool: str,
        parameters: dict,
        db: AsyncSession,
    ) -> dict:
        action = Action(tool=tool, parameters=parameters)
        result = self.guardrail.evaluate(tool, parameters)
        reason = _reason_from_rule(result.matched_rule)

        if result.outcome == "block":
            await AuditRepository.create(
                db,
                tool=action.tool,
                parameters=action.parameters,
                decision="block",
                matched_rule=result.matched_rule,
                execution_status="blocked",
                reason=reason,
            )
            logger.info("Tool blocked: %s (rule: %s)", tool, result.matched_rule)
            return {
                "status": "blocked",
                "decision": "block",
                "matched_rule": result.matched_rule,
                "reason": reason,
                "execution_status": "not_executed",
            }

        if result.outcome == "require_hitl":
            hitl = await HITLRepository.create(
                db, tool=action.tool, parameters=action.parameters, reason=reason
            )
            await AuditRepository.create(
                db,
                tool=action.tool,
                parameters=action.parameters,
                decision="require_hitl",
                matched_rule=result.matched_rule,
                hitl_status="pending",
                execution_status="pending",
                reason=reason,
            )
            logger.info("Tool requires HITL: %s (request id: %s)", tool, hitl.id)
            return {
                "status": "pending",
                "decision": "require_hitl",
                "matched_rule": result.matched_rule,
                "reason": reason,
                "execution_status": "pending_approval",
                "request_id": hitl.id,
            }

        if result.outcome in ("allow", "log_and_allow"):
            tool_result = ToolDispatcher.dispatch(action)
            await AuditRepository.create(
                db,
                tool=action.tool,
                parameters=action.parameters,
                decision=result.outcome,
                matched_rule=result.matched_rule,
                execution_status="executed",
                reason=reason,
            )
            logger.info("Tool executed: %s -> %s", tool, tool_result)
            return {
                "status": "executed",
                "decision": result.outcome,
                "matched_rule": result.matched_rule,
                "reason": reason,
                "execution_status": "executed",
                "result": tool_result,
            }

        return {
            "status": "error",
            "decision": result.outcome,
            "reason": "Unknown decision outcome",
        }
