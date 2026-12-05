import logging
from apps.secret_santa.service import SecretSantaService
from fastapi import FastAPI, Response
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.cors import CORSMiddleware
from server.config import ServerConfig
from utils.logging import HealthCheckFilter
from server.routers.endpoints.v1.router import v1_router


def create_app() -> FastAPI:
    server_config = ServerConfig()
    app = FastAPI(
        title="Whymighta API", 
        max_body_size=16_384,
        docs_url=None if server_config.is_production else "/docs",
        redoc_url=None if server_config.is_production else "/redoc",
        openapi_url=None if server_config.is_production else "/openapi.json"
    )
    app.state.server_config = server_config

    # Add secret santa service
    app.state.secret_santa = SecretSantaService(data_dir=server_config.DATA_DIR)

    # Add middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=server_config.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Content-Type", "X-Admin-Key"],
    )
    app.add_middleware(GZipMiddleware, minimum_size=1024)

    # Configure logging
    logging.basicConfig(
        level=logging.INFO, 
        format="[%(asctime)s] [%(name)s] [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    logging.getLogger("asyncio").setLevel(logging.CRITICAL)
    logging.getLogger("uvicorn.access").addFilter(HealthCheckFilter())

    @app.get("/health")
    def healthcheck():
        return Response(content="ok", status_code=200)
    
    app.include_router(v1_router, prefix="/v1")
    return app
