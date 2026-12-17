import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from app.database import DatabaseError, get_faqs, initialize_database, save_enquiry
from app.nlp import find_best_match

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent


@asynccontextmanager
async def lifespan(_: FastAPI):
    await run_in_threadpool(initialize_database)
    yield


app = FastAPI(
    title="College Enquiry Chatbot",
    description="College FAQ matching and enquiry API",
    version="1.0.0",
    lifespan=lifespan,
)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


class ChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=500)


class ChatResponse(BaseModel):
    answer: str
    matched: bool
    category: str | None = None
    similarity: float


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/api/health")
def health() -> dict[str, str]:
    try:
        get_faqs()
    except DatabaseError as exc:
        logger.exception("Database health check failed")
        raise HTTPException(status_code=503, detail="College information database is unavailable") from exc
    return {"status": "ok"}


@app.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    question = request.question.strip()
    if len(question) < 2:
        raise HTTPException(status_code=422, detail="Please enter a question with at least 2 characters.")

    try:
        faqs = get_faqs()
        match = find_best_match(question, faqs)
        if match is None:
            answer = (
                "I couldn't find a reliable answer in the college FAQ yet. "
                "Please try asking about admissions, fees, examinations, departments, or facilities, "
                "or contact the college office for help."
            )
            response = ChatResponse(answer=answer, matched=False, similarity=0.0)
            matched_faq_id = None
        else:
            response = ChatResponse(
                answer=match["answer"],
                matched=True,
                category=match["category"],
                similarity=round(match["similarity"], 3),
            )
            matched_faq_id = match["id"]
        save_enquiry(question, response.answer, matched_faq_id, response.similarity)
    except DatabaseError as exc:
        logger.exception("Chat request could not access the college information database")
        raise HTTPException(status_code=503, detail="College information is temporarily unavailable.") from exc

    return response
