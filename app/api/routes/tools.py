from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import require_admin, require_auditor
from app.models.user import User
from app.database.session import get_db
from app.repositories.tool_repository import ToolRepository
from app.repositories.activity_repository import ActivityRepository
from app.agent.tool_registry import ToolInfo, list_tools

router = APIRouter(prefix="/tools", tags=["Tools"])


@router.get("/")
async def list_registered_tools(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auditor),
):
    db_tools = await ToolRepository.get_all(db)
    db_tool_map = {t.name: t for t in db_tools}

    result = []
    for tool in list_tools():
        db_entry = db_tool_map.get(tool.name)
        result.append({
            "name": tool.name,
            "description": tool.description,
            "parameters": tool.parameters,
            "enabled": db_entry.enabled if db_entry else True,
        })

    return result


@router.post("/{tool_name}/toggle")
async def toggle_tool(
    tool_name: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    tool = await ToolRepository.get_by_name(db, tool_name)
    if not tool:
        raise HTTPException(status_code=404, detail=f"Tool '{tool_name}' not found")

    tool = await ToolRepository.set_enabled(db, tool_name, not tool.enabled)
    status = "enabled" if tool.enabled else "disabled"

    await ActivityRepository.create(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action=f"tool.{status}",
        resource=f"tool:{tool_name}",
    )

    return {"name": tool_name, "enabled": tool.enabled}


@router.post("/sync")
async def sync_tools(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    await ToolRepository.sync_from_registry(db)
    await ActivityRepository.create(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="tools.synced",
        resource="tools",
    )
    return {"message": "Tool registry synchronized"}
