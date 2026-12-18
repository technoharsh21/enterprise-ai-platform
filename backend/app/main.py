
import logging

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from rich.logging import RichHandler

from app.api.dependencies import get_current_user
from app.models.user import User
from app.api.routes import (
    auth,
    documents,
    health,
    knowledge,
    rag,
    search,
    tenants,
    tenant_members,
    invoices,
    payments,
)


logging.basicConfig(
    level=logging.DEBUG,
    format="%(message)s",
    datefmt="[%X]",
    handlers=[
        RichHandler(
            rich_tracebacks=True,
            show_time=True,
            show_level=True,
            show_path=True,
        )
    ],
    force=True,
)


app = FastAPI(
    title="Enterprise AI Knowledge Platform",
    description="Enterprise AI Knowledge and Workflow Platform API",
    version="0.1.0",
    swagger_ui_parameters={
        "persistAuthorization": True
    },
)


# CORS configuration for the React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {
        "message": "Enterprise AI Platform API is running!"
    }


@app.get("/api/auth/me")
def get_me(
    current_user: User = Depends(get_current_user),
):
    return {
        "id": current_user.id,
        "email": current_user.email,
        "is_active": current_user.is_active,
    }


app.include_router(health.router)
app.include_router(knowledge.router)
app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(search.router)
app.include_router(rag.router)
app.include_router(tenants.router)
app.include_router(tenant_members.router)
app.include_router(invoices.router)
app.include_router(payments.router)
