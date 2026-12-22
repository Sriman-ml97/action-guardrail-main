from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import require_audit
from app.schemas.audit import AuditDetailResponse, PaginatedAuditResponse, AuditSummary
from app.repositories.audit_repository import AuditRepository
from app.database.session import get_db

router = APIRouter(tags=["Audit"], dependencies=[Depends(require_audit)])


def _to_detail(e) -> AuditDetailResponse:
    return AuditDetailResponse(
        id=e.id,
        timestamp=e.timestamp.isoformat() if e.timestamp else "",
        tool=e.tool,
        parameters=e.parameters,
        decision=e.decision,
        matched_rule=e.matched_rule,
        hitl_status=e.hitl_status,
        execution_status=e.execution_status,
        reason=e.reason,
        explanation=e.explanation,
        user_id=e.user_id,
        username=e.username,
        latency_ms=e.latency_ms,
    )


@router.get(
    "/audit",
    response_model=PaginatedAuditResponse,
    summary="Search audit logs",
    description="Search and filter audit log entries with pagination. Supports filtering by date range, "
                "decision, tool, rule, and username. Results are sorted by timestamp descending by default.",
    responses={
        200: {"description": "Paginated audit log results"},
        401: {"description": "Authentication required"},
        403: {"description": "Insufficient permissions"},
    },
)
async def search_audit_logs(
    request: Request,
    search: str | None = Query(None, description="Free-text search across tool, rule, reason, username"),
    date_from: str | None = Query(None, description="Filter entries after this date (ISO 8601)"),
    date_to: str | None = Query(None, description="Filter entries before this date (ISO 8601)"),
    decision: str | None = Query(None, description="Filter by decision outcome"),
    tool: str | None = Query(None, description="Filter by tool name"),
    matched_rule: str | None = Query(None, description="Filter by matched rule ID"),
    username: str | None = Query(None, description="Filter by username"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    sort_by: str = Query("timestamp", description="Sort column"),
    sort_order: str = Query("desc", description="Sort direction (asc/desc)"),
    db: AsyncSession = Depends(get_db),
):
    items, total = await AuditRepository.list(
        db,
        search=search,
        date_from=date_from,
        date_to=date_to,
        decision=decision,
        tool=tool,
        matched_rule=matched_rule,
        username=username,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return PaginatedAuditResponse(
        items=[_to_detail(e) for e in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, (total + page_size - 1) // page_size),
    )


@router.get(
    "/audit/logs",
    response_model=PaginatedAuditResponse,
    summary="List all audit logs (paginated)",
    description="Simple paginated list of audit log entries.",
)
async def list_audit_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    items, total = await AuditRepository.list(db, page=page, page_size=page_size)
    return PaginatedAuditResponse(
        items=[_to_detail(e) for e in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, (total + page_size - 1) // page_size),
    )


@router.get(
    "/audit/logs/{entry_id}",
    response_model=AuditDetailResponse,
    summary="Get audit log detail",
    description="Retrieve a single audit log entry by its ID.",
    responses={
        200: {"description": "Audit log entry"},
        404: {"description": "Audit log not found"},
    },
)
async def get_audit_log_detail(
    entry_id: int,
    db: AsyncSession = Depends(get_db),
):
    entry = await AuditRepository.get(db, entry_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Audit log not found")
    return _to_detail(entry)


@router.get(
    "/audit/summary",
    response_model=AuditSummary,
    summary="Get audit summary with aggregated statistics",
    description="Returns aggregated counts of decisions, tools, top users, and top matched rules. "
                "Uses database-side aggregation for performance.",
)
async def get_audit_summary(
    db: AsyncSession = Depends(get_db),
):
    data = await AuditRepository.get_summary(db)
    return AuditSummary(**data)


@router.get(
    "/audit/export/csv",
    summary="Export audit logs as CSV",
    description="Export filtered audit logs to CSV format.",
)
async def export_audit_csv(
    search: str | None = Query(None),
    date_from: str | None = Query(None),
    date_to: str | None = Query(None),
    decision: str | None = Query(None),
    tool: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    filters = {k: v for k, v in {
        "search": search, "date_from": date_from, "date_to": date_to,
        "decision": decision, "tool": tool,
    }.items() if v is not None}

    csv_content = await AuditRepository.export_csv(db, filters)
    return PlainTextResponse(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=audit_export.csv"},
    )


@router.get(
    "/audit/export/json",
    summary="Export audit logs as JSON",
    description="Export filtered audit logs to JSON format.",
)
async def export_audit_json(
    search: str | None = Query(None),
    date_from: str | None = Query(None),
    date_to: str | None = Query(None),
    decision: str | None = Query(None),
    tool: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    filters = {k: v for k, v in {
        "search": search, "date_from": date_from, "date_to": date_to,
        "decision": decision, "tool": tool,
    }.items() if v is not None}

    json_content = await AuditRepository.export_json(db, filters)
    return PlainTextResponse(
        content=json_content,
        media_type="application/json",
        headers={"Content-Disposition": "attachment; filename=audit_export.json"},
    )


@router.get(
    "/audit/filters/options",
    summary="Get audit filter options",
    description="Returns distinct lists of decisions and tools for filter dropdowns.",
)
async def get_audit_filter_options(
    db: AsyncSession = Depends(get_db),
):
    decisions = await AuditRepository.get_decisions_list(db)
    tools = await AuditRepository.get_tools_list(db)
    return {"decisions": decisions, "tools": tools}
