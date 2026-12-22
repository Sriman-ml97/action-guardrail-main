from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import require_user
from app.schemas.request import EvaluateRequest, ExecuteRequest
from app.schemas.response import EvaluateResponse, ExecuteResponse
from app.services.guardrail_service import GuardrailService, _reason_from_rule
from app.repositories.audit_repository import AuditRepository
from app.repositories.hitl_repository import HITLRepository
from app.database.session import get_db
from tools.dispatcher import ToolDispatcher
from models.action import Action

router = APIRouter(tags=["Actions"], dependencies=[Depends(require_user)])


def get_service() -> GuardrailService:
    from app.main import guardrail_service
    return guardrail_service


@router.post(
    "/evaluate",
    response_model=EvaluateResponse,
    summary="Evaluate an action against policies",
    description="Checks whether a given tool and parameters are allowed, blocked, "
                "or require human approval based on configured policies.",
    responses={
        200: {"description": "Evaluation result returned"},
        401: {"description": "Authentication required"},
        403: {"description": "Insufficient permissions"},
    },
)
async def evaluate_action(
    req: EvaluateRequest,
    request: Request,
    service: GuardrailService = Depends(get_service),
):
    result = service.evaluate(req.tool, req.parameters)
    request.state.decision = result.outcome
    return EvaluateResponse(
        decision=result.outcome,
        matched_rule=result.matched_rule,
        reason=result.explanation or _reason_from_rule(result.matched_rule),
    )


@router.post(
    "/execute",
    response_model=ExecuteResponse,
    summary="Evaluate and execute an action",
    description="Evaluates the action against policies. If allowed, executes it via the tool dispatcher. "
                "If blocked, returns an error. If require_hitl, creates a pending approval request.",
    responses={
        200: {"description": "Action executed or pending"},
        401: {"description": "Authentication required"},
        403: {"description": "Action blocked by policy"},
    },
)
async def execute_action(
    req: ExecuteRequest,
    request: Request,
    service: GuardrailService = Depends(get_service),
    db: AsyncSession = Depends(get_db),
):
    action = Action(tool=req.tool, parameters=req.parameters)
    result = service.evaluate(req.tool, req.parameters)

    reason = result.explanation or _reason_from_rule(result.matched_rule)
    request.state.decision = result.outcome

    if result.outcome == "block":
        request.state.execution_status = "blocked"
        await AuditRepository.create(
            db,
            tool=action.tool,
            parameters=action.parameters,
            decision="block",
            matched_rule=result.matched_rule,
            execution_status="blocked",
            reason=reason,
            explanation=result.explanation,
        )
        raise HTTPException(status_code=403, detail=reason)

    if result.outcome == "require_hitl":
        request.state.execution_status = "pending"
        hitl = await HITLRepository.create(db, tool=action.tool, parameters=action.parameters, reason=reason)
        await AuditRepository.create(
            db,
            tool=action.tool,
            parameters=action.parameters,
            decision="require_hitl",
            matched_rule=result.matched_rule,
            hitl_status="pending",
            execution_status="pending",
            reason=reason,
            explanation=result.explanation,
        )
        return ExecuteResponse(
            status="pending",
            decision="require_hitl",
            reason=reason,
            request_id=hitl.id,
        )

    if result.outcome in ("allow", "log_and_allow"):
        request.state.execution_status = "executed"
        tool_result = ToolDispatcher.dispatch(action)
        await AuditRepository.create(
            db,
            tool=action.tool,
            parameters=action.parameters,
            decision=result.outcome,
            matched_rule=result.matched_rule,
            execution_status="executed",
            reason=reason,
            explanation=result.explanation,
        )
        return ExecuteResponse(
            status="executed",
            decision=result.outcome,
            result=tool_result,
            reason=reason,
        )

    request.state.execution_status = "error"
    return ExecuteResponse(status="error", decision=result.outcome, reason="Unknown decision outcome")
