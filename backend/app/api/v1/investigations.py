from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import rate_limit
from app.db.repository import InvestigationRepository
from app.db.session import get_session
from app.models import (
    DomainInvestigationRequest,
    EmailInvestigationRequest,
    IPInvestigationRequest,
    InvestigationResult,
    InvestigationSummary,
    UsernameInvestigationRequest,
)
from app.services.investigations import InvestigationService

router = APIRouter(prefix="/investigations", tags=["investigations"], dependencies=[Depends(rate_limit)])


async def get_db_session():
    session_generator = get_session()
    session = next(session_generator)
    try:
        yield session
    finally:
        session_generator.close()


async def get_investigation_service(
    session: Annotated[Session, Depends(get_db_session)],
) -> InvestigationService:
    return InvestigationService(
        settings=get_settings(),
        repository=InvestigationRepository(session),
    )


@router.post("/username", response_model=InvestigationResult)
async def investigate_username(
    request: Request,
    payload: UsernameInvestigationRequest,
    service: InvestigationService = Depends(get_investigation_service),
) -> InvestigationResult:
    return await service.investigate_username(payload.username)


@router.post("/domain", response_model=InvestigationResult)
async def investigate_domain(
    request: Request,
    payload: DomainInvestigationRequest,
    service: InvestigationService = Depends(get_investigation_service),
) -> InvestigationResult:
    return await service.investigate_domain(payload.domain)


@router.post("/email", response_model=InvestigationResult)
async def investigate_email(
    request: Request,
    payload: EmailInvestigationRequest,
    service: InvestigationService = Depends(get_investigation_service),
) -> InvestigationResult:
    return await service.investigate_email(payload.email)


@router.post("/ip", response_model=InvestigationResult)
async def investigate_ip(
    request: Request,
    payload: IPInvestigationRequest,
    service: InvestigationService = Depends(get_investigation_service),
) -> InvestigationResult:
    return await service.investigate_ip(payload.ip)


@router.get("", response_model=list[InvestigationSummary])
async def list_investigations(
    request: Request,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    service: InvestigationService = Depends(get_investigation_service),
) -> list[InvestigationSummary]:
    return service.list_investigations(limit=limit, offset=offset)


@router.get("/{investigation_id}", response_model=InvestigationResult)
async def get_investigation(
    request: Request,
    investigation_id: UUID,
    service: InvestigationService = Depends(get_investigation_service),
) -> InvestigationResult:
    result = service.get_investigation(investigation_id)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="investigation not found",
        )
    return result
