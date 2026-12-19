"""FastAPI entry point. The client supplies a question, never its own identity."""

from fastapi import Depends, FastAPI
from pydantic import BaseModel, ConfigDict, Field

from app.authentication import get_current_user_id
from app.generation import generate_secure_answer

app = FastAPI(title="SecureRAG API")


@app.get("/")
def home():
    return {"message": "Welcome to SecureRAG"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}


class QueryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    query: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=20)


@app.post("/query/secure")
def query_endpoint(request: QueryRequest, user_id: str = Depends(get_current_user_id)):
    return generate_secure_answer(request.query, user_id, request.top_k)
