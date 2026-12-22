import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import require_user
from app.database.session import get_db
from app.schemas.agent import AgentChatRequest, AgentChatResponse, ProviderListResponse, ToolInfoSchema
from app.agent.tool_registry import list_tools
from app.llm.provider_factory import list_providers

logger = logging.getLogger("action-guardrails")
router = APIRouter(prefix="/agent", tags=["Agent"], dependencies=[Depends(require_user)])


def get_agent_service():
    from app.main import agent_service
    if agent_service is None:
        raise HTTPException(status_code=503, detail="Agent service not initialized")
    return agent_service


@router.post("/chat", response_model=AgentChatResponse)
async def agent_chat(
    body: AgentChatRequest,
    db: AsyncSession = Depends(get_db),
):
    service = get_agent_service()
    try:
        result = await service.process_message(
            provider_name=body.provider,
            message=body.message,
            db=db,
        )
        return AgentChatResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Agent chat failed")
        raise HTTPException(status_code=500, detail=f"Agent error: {e}")


@router.get("/providers", response_model=ProviderListResponse)
async def agent_providers():
    return ProviderListResponse(providers=list_providers())


@router.get("/tools", response_model=list[ToolInfoSchema])
async def agent_tools():
    return [ToolInfoSchema(name=t.name, description=t.description, parameters=t.parameters) for t in list_tools()]
