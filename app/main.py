
from fastapi import FastAPI, Depends, HTTPException, status

from app.api.routes import health
from app.api.routes import knowledge
from app.api.routes import auth, health, knowledge
from app.api.dependencies import get_current_user
from app.models.user import User



app = FastAPI(
    title="Enterprise AI Knowledge Platform",
    description="Enterprise AI Knowledge and Workflow Platform API",
    version="0.1.0"
)


@app.get("/")
def home():
    return {
        "message": "Enterprise AI Platform API is running!"
    }

@app.get("/api/auth/me")
def get_me(
    current_user: User = Depends(get_current_user)
):
    return {
        "id": current_user.id,
        "email": current_user.email,
        "is_active": current_user.is_active
    }


app.include_router(health.router)
app.include_router(knowledge.router)
app.include_router(auth.router)
