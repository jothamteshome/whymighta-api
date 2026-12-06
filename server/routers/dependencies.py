from fastapi import Cookie, Depends, HTTPException, Request, Response
from typing import Annotated, TYPE_CHECKING

if TYPE_CHECKING:
    from apps.secret_santa.service import SecretSantaService
    from server.config import ServerConfig


def get_server_config(request: Request) -> "ServerConfig":
    return request.app.state.server_config


def get_secret_santa(request: Request) -> "SecretSantaService":
    return request.app.state.secret_santa


def no_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"


def current_participant(
    ss_session: Annotated[str | None, Cookie()] = None,
    service: "SecretSantaService" = Depends(get_secret_santa)
) -> str:
    participant_id = service.participant_for_token(token=ss_session) if ss_session else None

    if participant_id is None:
        raise HTTPException(status_code=401, detail="Not logged in")

    return participant_id