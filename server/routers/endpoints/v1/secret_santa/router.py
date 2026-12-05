from dtos.secret_santa.responses.event import Event
from fastapi import APIRouter, Depends
from server.routers.dependencies import get_secret_santa, no_store
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from apps.secret_santa.service import SecretSantaService

secret_santa_router = APIRouter(dependencies=[Depends(no_store)])


@secret_santa_router.get("/event", response_model=Event)
def get_event(service: "SecretSantaService" = Depends(get_secret_santa)) -> Event:
    summary = service.event_summary()
    return Event(
        budget=summary.settings.budget,
        ship_by=summary.settings.ship_by,
        signup_open=summary.signup_open,
        participant_count=summary.participant_count,
    )