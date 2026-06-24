from fastapi import APIRouter, Depends, Request

from app.core.config import get_settings
from app.core.security import rate_limit
from app.models import InvestigationResult, UsernameInvestigationRequest
from app.services.investigations import InvestigationService

router = APIRouter(prefix="/investigations", tags=["investigations"], dependencies=[Depends(rate_limit)])


async def get_investigation_service() -> InvestigationService:
    return InvestigationService(settings=get_settings())


@router.post("/username", response_model=InvestigationResult)
async def investigate_username(
    request: Request,
    payload: UsernameInvestigationRequest,
    service: InvestigationService = Depends(get_investigation_service),
) -> InvestigationResult:
    return await service.investigate_username(payload.username)
