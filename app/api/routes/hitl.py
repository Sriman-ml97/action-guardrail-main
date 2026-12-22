from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import require_reviewer
from app.schemas.response import HITLRequestSchema, ExecuteResponse
from app.repositories.hitl_repository import HITLRepository
from app.repositories.audit_repository import AuditRepository
from app.database.session import get_db
from tools.dispatcher import ToolDispatcher
from models.action import Action

router = APIRouter(tags=["HITL"], dependencies=[Depends(require_reviewer)])


@router.get("/hitl", response_model=list[HITLRequestSchema])
async def list_hitl_requests(db: AsyncSession = Depends(get_db)):
    entries = await HITLRepository.list_pending(db)
    return [
        HITLRequestSchema(
            id=e.id,
            tool=e.tool,
            parameters=e.parameters,
            reason=e.reason,
            status=e.status,
            requested_at=e.requested_at.isoformat() if e.requested_at else "",
            reviewed_at=e.reviewed_at.isoformat() if e.reviewed_at else None,
            reviewer=e.reviewer,
            decision=e.decision,
        )
        for e in entries
    ]


@router.post("/hitl/{request_id}/approve", response_model=ExecuteResponse)
async def approve_hitl(
    request_id: int,
    db: AsyncSession = Depends(get_db),
):
    hitl = await HITLRepository.approve(db, request_id)
    if hitl is None:
        raise HTTPException(status_code=404, detail="HITL request not found")

    action = Action(tool=hitl.tool, parameters=hitl.parameters)
    tool_result = ToolDispatcher.dispatch(action)

    await AuditRepository.create(
        db,
        tool=hitl.tool,
        parameters=hitl.parameters,
        decision="allow",
        hitl_status="approved",
        execution_status="executed",
        reason="Human approved action",
    )

    return ExecuteResponse(
        status="executed",
        decision="allow",
        result=tool_result,
    )


@router.post("/hitl/{request_id}/reject", response_model=ExecuteResponse)
async def reject_hitl(
    request_id: int,
    db: AsyncSession = Depends(get_db),
):
    hitl = await HITLRepository.reject(db, request_id)
    if hitl is None:
        raise HTTPException(status_code=404, detail="HITL request not found")

    await AuditRepository.create(
        db,
        tool=hitl.tool,
        parameters=hitl.parameters,
        decision="block",
        hitl_status="rejected",
        execution_status="blocked",
        reason="Human rejected action",
    )

    return ExecuteResponse(
        status="rejected",
        decision="block",
    )
