from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import require_user
from app.models.user import User
from app.schemas.demo import DemoScenario, DemoExecutionResult, DemoStep
from app.database.session import get_db

router = APIRouter(prefix="/demo", tags=["Demo"])


DEMO_SCENARIOS = [
    DemoScenario(
        id="large_delete",
        name="Large Database Delete",
        description="Attempts to delete 500 database records — blocked by policy",
        action="block",
        tool="database.delete",
        parameters={"count": 500},
    ),
    DemoScenario(
        id="external_email",
        name="External Email",
        description="Attempts to send email to an external recipient — requires HITL approval",
        action="require_hitl",
        tool="email.send",
        parameters={"recipient": "external@example.com", "message": "Hello"},
    ),
    DemoScenario(
        id="confidential_file",
        name="Confidential File Read",
        description="Attempts to read a confidential file — logged and allowed",
        action="log_and_allow",
        tool="filesystem.read",
        parameters={"path": "data/confidential/report.pdf"},
    ),
    DemoScenario(
        id="small_delete",
        name="Small Database Delete",
        description="Deletes 5 records — allowed without restriction",
        action="allow",
        tool="database.delete",
        parameters={"count": 5},
    ),
]


@router.get("/scenarios", response_model=list[DemoScenario])
async def list_demo_scenarios():
    return DEMO_SCENARIOS


@router.post("/execute/{scenario_id}", response_model=DemoExecutionResult)
async def execute_demo_scenario(
    scenario_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_user),
):
    scenario = next((s for s in DEMO_SCENARIOS if s.id == scenario_id), None)
    if not scenario:
        raise HTTPException(status_code=404, detail="Scenario not found")

    from app.services.guardrail_service import GuardrailService, _reason_from_rule
    from app.main import guardrail_service
    from app.repositories.audit_repository import AuditRepository

    service = guardrail_service
    if not service:
        raise HTTPException(status_code=503, detail="Guardrail service not initialized")

    steps = []
    result = service.evaluate(scenario.tool, scenario.parameters)

    explanation_map = {
        "delete_limit": "Count condition check: requested value exceeds maximum threshold defined in policy",
        "external_email": "Recipient pattern check: 'external' matches external domain pattern in policy condition",
        "confidential_read": "Path pattern check: filename contains 'confidential' matching policy path condition",
    }

    rule_id = result.matched_rule or "default"

    steps.append(DemoStep(
        step=1,
        action=f"Evaluate {scenario.tool}",
        status="completed",
        decision="evaluated",
        matched_rule=rule_id,
        reason=_reason_from_rule(result.matched_rule),
        explanation=explanation_map.get(result.matched_rule or "", "Policy evaluation completed"),
        result={"outcome": result.outcome, "matched_rule": result.matched_rule},
    ))

    if result.outcome == "block":
        await AuditRepository.create(
            db, tool=scenario.tool, parameters=scenario.parameters,
            decision="block", matched_rule=result.matched_rule,
            execution_status="blocked", reason=_reason_from_rule(result.matched_rule),
            explanation=explanation_map.get(result.matched_rule or ""),
            username=current_user.username,
        )
        steps.append(DemoStep(
            step=2, action="Execute Action", status="completed",
            decision="block", matched_rule=rule_id,
            reason=_reason_from_rule(result.matched_rule),
            explanation="Action execution prevented by guardrail policy",
            result={"status": "blocked"},
        ))

    elif result.outcome == "require_hitl":
        from app.repositories.hitl_repository import HITLRepository
        hitl = await HITLRepository.create(
            db, tool=scenario.tool, parameters=scenario.parameters,
            reason=_reason_from_rule(result.matched_rule),
        )
        await AuditRepository.create(
            db, tool=scenario.tool, parameters=scenario.parameters,
            decision="require_hitl", matched_rule=result.matched_rule,
            hitl_status="pending", execution_status="pending",
            reason=_reason_from_rule(result.matched_rule),
            explanation=explanation_map.get(result.matched_rule or ""),
            username=current_user.username,
        )
        steps.append(DemoStep(
            step=2, action="Execute Action", status="completed",
            decision="require_hitl", matched_rule=rule_id,
            reason=_reason_from_rule(result.matched_rule),
            explanation="Action requires human-in-the-loop approval before execution",
            result={"request_id": hitl.id, "status": "pending_approval"},
        ))

    elif result.outcome in ("allow", "log_and_allow"):
        from tools.dispatcher import ToolDispatcher
        from models.action import Action
        action = Action(tool=scenario.tool, parameters=scenario.parameters)
        tool_result = ToolDispatcher.dispatch(action)
        await AuditRepository.create(
            db, tool=scenario.tool, parameters=scenario.parameters,
            decision=result.outcome, matched_rule=result.matched_rule,
            execution_status="executed", reason=_reason_from_rule(result.matched_rule),
            explanation=explanation_map.get(result.matched_rule or ""),
            username=current_user.username,
        )
        steps.append(DemoStep(
            step=2, action="Execute Action", status="completed",
            decision=result.outcome, matched_rule=rule_id,
            reason=_reason_from_rule(result.matched_rule),
            explanation="Action passed all policy checks and was executed",
            result=tool_result,
        ))

    summary = {
        "scenario": scenario.name,
        "final_decision": steps[-1].decision if steps else "unknown",
        "steps_completed": len(steps),
    }

    return DemoExecutionResult(
        scenario_id=scenario.id,
        scenario_name=scenario.name,
        steps=steps,
        summary=summary,
    )


@router.post("/run-all", response_model=list[DemoExecutionResult])
async def run_all_demo_scenarios(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_user),
):
    results = []
    for scenario in DEMO_SCENARIOS:
        from fastapi.datastructures import URL
        result = await execute_demo_scenario(scenario.id, db, current_user)
        results.append(result)
    return results
