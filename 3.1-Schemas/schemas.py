import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Literal
from pydantic import BaseModel, Field, field_validator, model_validator

class SenderRole(str, Enum):
    USER        = "USER"
    COUNTERPART = "COUNTERPART"


class Urgency(str, Enum):
    HIGH   = "HIGH"
    MEDIUM = "MEDIUM"
    LOW    = "LOW"


class EmailMessage(BaseModel):
    message_id:  str = Field(default_factory=lambda: str(uuid.uuid4()))
    sender_role: SenderRole
    sender_name: str
    body:        str
    timestamp:   str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    @field_validator("body")
    @classmethod
    def strip_body(cls, v):
        return v.strip()


class EmailThread(BaseModel):
    thread_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    subject:   str
    messages:  list[EmailMessage]


class UnansweredQuestion(BaseModel):
    question_text: str
    asked_by:      str
    priority:      Literal["HIGH", "MEDIUM", "LOW"] = "MEDIUM"

    @field_validator("question_text")
    @classmethod
    def add_question_mark(cls, v):
        v = v.strip()
        return v if v.endswith("?") else v + "?"


class ThreadIntent(BaseModel):
    summary:              str
    unanswered_questions: list[UnansweredQuestion] = []
    key_topics:           list[str] = []
    urgency:              Urgency = Urgency.MEDIUM
    context_for_reply:    str = ""


class ReplyAudit(BaseModel):
    model_used:        str
    validation_status: Literal["PASSED", "FAILED", "PENDING"] = "PENDING"
    grounding_check:   Literal["PASSED", "PARTIAL", "FAILED", "NOT_CHECKED"] = "NOT_CHECKED"
    rule_violations:   list[str] = []
    validated_at:      str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    grounding_score:   float = Field(default=0.0, ge=0.0, le=1.0)


class ReplyOutput(BaseModel):
    reply_id:            str = Field(default_factory=lambda: str(uuid.uuid4()))
    thread_id:           str
    draft_reply:         str
    thread_intent:       ThreadIntent
    addressed_questions: list[str] = []
    needs_human_review:  bool = False
    reply_audit:         ReplyAudit

    @model_validator(mode="after")
    def check_grounding(self):
        violations = []
        total = len(self.thread_intent.unanswered_questions)
        score = round(len(self.addressed_questions) / total, 4) if total > 0 else 1.0
        self.reply_audit.grounding_score = score

        if len(self.draft_reply.strip()) < 20:
            violations.append("reply too short")
            self.needs_human_review = True

        if total > 0 and score < 0.70:
            missed = [q.question_text for q in self.thread_intent.unanswered_questions
                      if q.question_text not in self.addressed_questions]
            violations.append(f"grounding={score}, missed: {missed}")
            self.reply_audit.grounding_check = "PARTIAL" if score > 0 else "FAILED"
            self.needs_human_review = True
        elif total > 0:
            self.reply_audit.grounding_check = "PASSED"

        if self.thread_intent.urgency == Urgency.HIGH and not self.needs_human_review:
            violations.append("urgency=HIGH, flagged for review")
            self.needs_human_review = True

        self.reply_audit.rule_violations = violations
        self.reply_audit.validation_status = "FAILED" if violations else "PASSED"
        return self
