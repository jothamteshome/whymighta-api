from fastapi import Request, Response
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from apps.secret_santa.service import SecretSantaService

def get_secret_santa(request: Request) -> "SecretSantaService":
    return request.app.state.secret_santa


def no_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"