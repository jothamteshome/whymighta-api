from apps.secret_santa import errors
from dtos.secret_santa import (
    requests,
    responses
)
from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from server.routers.dependencies import (
    current_participant,
    get_secret_santa, 
    get_server_config, 
    no_store
)
from typing import Annotated, TYPE_CHECKING

if TYPE_CHECKING:
    from apps.secret_santa.service import SecretSantaService
    from server.config import ServerConfig

secret_santa_router = APIRouter(dependencies=[Depends(no_store)])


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
) -> responses.MeResponse:
    participant_info = service.me(participant_id=participant_id)

    if participant_info is None:
        raise HTTPException(status_code=401)

    return responses.MeResponse(
        name=participant_info.name,
        address=participant_info.address
    )


@secret_santa_router.put("/me/address", response_model=responses.MeResponse)
def update_address(
    body: requests.UpdateAddressRequest,
    participant_id: str = Depends(current_participant),
    service: "SecretSantaService" = Depends(get_secret_santa),
) -> responses.MeResponse:
    try:
        participant_info = service.update_address(participant_id=participant_id, address=body.address)

        return responses.MeResponse(
            name=participant_info.name,
            address=participant_info.address
        )
    except errors.ParticipantNotFoundError:
        raise HTTPException(status_code=401, detail="Not logged in")