import os, sys
sys.path.append(os.path.join(os.path.dirname(__file__), "../3.1-Schemas"))
sys.path.append(os.path.join(os.path.dirname(__file__), "../3.3-Pipeline"))

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), "../.env"))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Literal

from schemas import EmailThread, EmailMessage, SenderRole
from pipeline import run_pipeline

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["POST"],
    allow_headers=["*"],
)


class MessageIn(BaseModel):
    sender_name: str
    sender_role: Literal["USER", "COUNTERPART"]
    body: str


class ThreadIn(BaseModel):
    subject: str
    messages: list[MessageIn]


@app.post("/generate-reply")
def generate_reply(data: ThreadIn):
    if not data.messages:
        raise HTTPException(status_code=400, detail="No messages provided")

    thread = EmailThread(
        subject=data.subject,
        messages=[
            EmailMessage(
                sender_name=m.sender_name,
                sender_role=SenderRole(m.sender_role),
                body=m.body,
            )
            for m in data.messages
        ],
    )

    result = run_pipeline(thread)

    return {
        "draft_reply": result.draft_reply,
        "grounding_score": result.reply_audit.grounding_score,
        "validation_status": result.reply_audit.validation_status,
        "needs_human_review": result.needs_human_review,
        "violations": result.reply_audit.rule_violations,
        "unanswered_questions": [
            q.question_text for q in result.thread_intent.unanswered_questions
        ],
    }


@app.get("/health")
def health():
    return {"status": "ok"}
