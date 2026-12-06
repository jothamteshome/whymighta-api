from fastapi import Request, Response
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from server.config import ServerConfig


def get_server_config(request: Request) -> "ServerConfig":
    return request.app.state.server_config


def no_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"