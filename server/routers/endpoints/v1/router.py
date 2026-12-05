from fastapi import APIRouter
from server.routers.endpoints.v1.secret_santa.router import secret_santa_router

v1_router = APIRouter()
v1_router.include_router(secret_santa_router, prefix="/secret-santa")