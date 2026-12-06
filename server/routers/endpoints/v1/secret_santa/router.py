from apps.secret_santa import errors, models
from dtos.secret_santa import (
    requests,
    responses
)
from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from server.routers.dependencies import (
    get_server_config, 
    no_store,
)
from server.routers.endpoints.v1.secret_santa.dependencies import (
    current_participant,
    get_secret_santa,
    require_admin
)
from typing import Annotated, TYPE_CHECKING

if TYPE_CHECKING:
    from apps.secret_santa.service import SecretSantaService
    from server.config import ServerConfig

secret_santa_router = APIRouter(dependencies=[Depends(no_store)])
secret_santa_admin_router = APIRouter(dependencies=[Depends(require_admin)])
secret_santa_router.include_router(secret_santa_admin_router, prefix="/admin")


SESSION_COOKIE = "ss_session"
COOKIE_PATH = "/v1/secret-santa"

def set_session_cookie(response: Response, *, token: str, secure: bool) -> None:
    response.set_cookie(
        SESSION_COOKIE, 
        token, 
        max_age=7 * 24 * 60 * 60, 
        path=COOKIE_PATH,
        httponly=True, 
        samesite="strict", 
        secure=secure
    )


@secret_santa_router.get("/event", response_model=responses.EventResponse)
def get_event(service: "SecretSantaService" = Depends(get_secret_santa)) -> responses.EventResponse:
    summary = service.event_summary()
    return responses.EventResponse(
        budget=summary.settings.budget,
        ship_by=summary.settings.ship_by,
        signup_open=summary.signup_open,
        participant_count=summary.participant_count,
    )


@secret_santa_router.post("/signup", status_code=204)
def signup(
    body: requests.SignupRequest,
    response: Response,
    server_config: "ServerConfig" = Depends(get_server_config),
    service: "SecretSantaService" = Depends(get_secret_santa),
) -> None:

    try:
        token = service.signup(
            join_code=body.join_code,
            name=body.name,
            password=body.password,
            address=body.address,
        )

        set_session_cookie(response=response, token=token, secure=server_config.is_production)
    except errors.InvalidJoinCodeError:
        raise HTTPException(status_code=403, detail="Invalid join code")
    except errors.SignupClosedError:
        raise HTTPException(status_code=409, detail="Signup is closed")
    except errors.NameTakenError:
        raise HTTPException(status_code=409, detail="That name is taken")


@secret_santa_router.post("/login", status_code=204)
def login(
    body: requests.LoginRequest,
    response: Response,
    server_config: "ServerConfig" = Depends(get_server_config),
    service: "SecretSantaService" = Depends(get_secret_santa),
) -> None:
    try:
        token = service.login(
            name=body.name,
            password=body.password,
        )

        set_session_cookie(response=response, token=token, secure=server_config.is_production)
    except errors.InvalidCredentialError:
        raise HTTPException(status_code=401, detail="Wrong name or password")
    except errors.LockedOutError:
        raise HTTPException(status_code=429, detail="Too many attempts. Try again in 15 minutes.")


@secret_santa_router.post("/logout", status_code=204)
def logout(
    response: Response,
    ss_session: Annotated[str | None, Cookie()] = None,
    server_config: "ServerConfig" = Depends(get_server_config),
    service: "SecretSantaService" = Depends(get_secret_santa),
) -> None:

    if ss_session is not None:
        service.logout(token=ss_session)

    response.delete_cookie(
        SESSION_COOKIE,
        path=COOKIE_PATH,
        httponly=True,
        samesite="strict",
        secure=server_config.is_production
    )


@secret_santa_router.get("/me", response_model=responses.MeResponse)
def me(
    participant_id: str = Depends(current_participant),
    service: "SecretSantaService" = Depends(get_secret_santa),
) -> models.ParticipantInfo:
    participant_info = service.me(participant_id=participant_id)

    if participant_info is None:
        raise HTTPException(status_code=401)

    return participant_info


@secret_santa_router.put("/me/address", response_model=responses.MeResponse)
def update_address(
    body: requests.UpdateAddressRequest,
    participant_id: str = Depends(current_participant),
    service: "SecretSantaService" = Depends(get_secret_santa),
) -> models.ParticipantInfo:
    try:
        return service.update_address(participant_id=participant_id, address=body.address)
    except errors.ParticipantNotFoundError:
        raise HTTPException(status_code=401, detail="Not logged in")


@secret_santa_admin_router.get("/participants", response_model=list[responses.ParticipantSummaryResponse])
def list_participants(
    service: "SecretSantaService" = Depends(get_secret_santa),
) -> list[models.ParticipantSummary]:
    return service.list_participants()


@secret_santa_admin_router.delete("/participants/{participant_id}", status_code=204)
def remove_participant(
    participant_id: str,
    service: "SecretSantaService" = Depends(get_secret_santa),
) -> None:
    try:
        service.remove_participant(participant_id=participant_id)
    except errors.ParticipantNotFoundError:
        raise HTTPException(status_code=404, detail="Participant not found")
    except errors.AlreadyDrawnError:
        raise HTTPException(status_code=409, detail="The drawing has already occurred")


@secret_santa_admin_router.post("/participants/{participant_id}/reset-password", response_model=responses.TemporaryPasswordResponse)
def reset_participant_password(
    participant_id: str,
    service: "SecretSantaService" = Depends(get_secret_santa),
) -> responses.TemporaryPasswordResponse:
    try:
        temporary_password = service.reset_password(participant_id=participant_id)
        return responses.TemporaryPasswordResponse(
            temporary_password=temporary_password
        )
    except errors.ParticipantNotFoundError:
        raise HTTPException(status_code=404, detail="Participant not found")


@secret_santa_admin_router.put("/event", status_code=204)
def update_event(
    body: requests.UpdateEventRequest,
    service: "SecretSantaService" = Depends(get_secret_santa),
) -> None:
    service.set_event(budget=body.budget, ship_by=body.ship_by)


@secret_santa_admin_router.post("/draw", status_code=204)
def drawing(
    service: "SecretSantaService" = Depends(get_secret_santa),
) -> None:
    try:
        service.draw()
    except errors.AlreadyDrawnError:
        raise HTTPException(status_code=409, detail="The drawing has already occurred")
    except errors.NotEnoughParticipantsError:
        raise HTTPException(status_code=409, detail="A drawing requires at least 3 participants.")


@secret_santa_admin_router.delete("/draw", status_code=204)
def reset_drawing(
    service: "SecretSantaService" = Depends(get_secret_santa),
) -> None:
    service.reset_draw()