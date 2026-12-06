import hmac
from fastapi import Cookie, Depends, Header, HTTPException, Request
from typing import Annotated, TYPE_CHECKING

if TYPE_CHECKING:
    from apps.secret_santa.service import SecretSantaService


def get_secret_santa(request: Request) -> "SecretSantaService":
    return request.app.state.secret_santa


def current_participant(
    ss_session: Annotated[str | None, Cookie()] = None,
    service: "SecretSantaService" = Depends(get_secret_santa)
) -> str:
    participant_id = service.participant_for_token(token=ss_session) if ss_session else None

    if participant_id is None:
        raise HTTPException(status_code=401, detail="Not logged in")

    return participant_id


def require_admin(
    x_admin_key: Annotated[str | None, Header()] = None,
    service: "SecretSantaService" = Depends(get_secret_santa)
) -> None:
    expected = service.config.ADMIN_KEY.get_secret_value()

    if x_admin_key is None or not hmac.compare_digest(x_admin_key.encode(), expected.encode()):
        raise HTTPException(401, detail="Admin key required")