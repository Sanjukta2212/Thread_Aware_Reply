import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), "../3.1-Schemas"))

from typing import TypedDict, Optional
from pydantic import BaseModel, Field as F
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from schemas import EmailThread, EmailMessage, SenderRole, ThreadIntent, ReplyOutput, ReplyAudit


class AgentState(TypedDict):
    thread: EmailThread
    thread_as_text: str
    thread_intent: Optional[ThreadIntent]
    draft_reply: str
    addressed_questions: list[str]
    final_output: Optional[ReplyOutput]
    model_name: str


def read_thread_node(state):
    thread = state["thread"]
    lines = [f"SUBJECT: {thread.subject}", ""]
    for i, msg in enumerate(thread.messages, 1):
        tag = "[YOU]" if msg.sender_role == SenderRole.USER else "[THEM]"
        lines += [f"--- {i}. {msg.sender_name} {tag} ---", msg.body, ""]
    state["thread_as_text"] = "\n".join(lines)
    return state


def extract_intent_node(state):
    model = ChatOpenAI(model=state["model_name"]).with_structured_output(ThreadIntent)
    prompt = ChatPromptTemplate([
        ("system", "Email analyst. Extract summary, unanswered questions, topics, urgency."),
        ("human", "{thread_text}")
    ])
    state["thread_intent"] = (prompt | model).invoke({"thread_text": state["thread_as_text"]})
    return state


def generate_reply_node(state):
    intent = state["thread_intent"]
    questions = "\n".join(
        f"{i+1}. {q.question_text}" for i, q in enumerate(intent.unanswered_questions)
    ) or "No specific questions."
    prompt = ChatPromptTemplate([
        ("system", "Professional reply writer. MUST answer every question. Don't invent facts."),
        ("human", "THREAD:\n{thread_text}\n\nQUESTIONS TO ANSWER:\n{questions}\n\nReply:")
    ])
    state["draft_reply"] = (
        prompt | ChatOpenAI(model=state["model_name"]) | StrOutputParser()
    ).invoke({"thread_text": state["thread_as_text"], "questions": questions})
    return state


class GroundingResult(BaseModel):
    addressed_questions: list[str] = F(description="Questions answered")
    missed_questions: list[str] = F(description="Questions missed")


def verify_grounding_node(state):
    intent = state["thread_intent"]
    model = ChatOpenAI(model=state["model_name"]).with_structured_output(GroundingResult)
    q_list = "\n".join(f"- {q.question_text}" for q in intent.unanswered_questions)
    prompt = ChatPromptTemplate([
        ("system", "Check which questions the reply clearly answers. Be strict."),
        ("human", "QUESTIONS:\n{questions}\n\nREPLY:\n{reply}")
    ])
    result = (prompt | model).invoke({"questions": q_list, "reply": state["draft_reply"]})
    state["addressed_questions"] = result.addressed_questions
    state["final_output"] = ReplyOutput(
        thread_id=state["thread"].thread_id,
        draft_reply=state["draft_reply"],
        thread_intent=intent,
        addressed_questions=result.addressed_questions,
        reply_audit=ReplyAudit(model_used=state["model_name"])
    )
    return state


builder = StateGraph(AgentState)
builder.add_node("read_thread", read_thread_node)
builder.add_node("extract_intent", extract_intent_node)
builder.add_node("generate_reply", generate_reply_node)
builder.add_node("verify_grounding", verify_grounding_node)
builder.set_entry_point("read_thread")
builder.add_edge("read_thread", "extract_intent")
builder.add_edge("extract_intent", "generate_reply")
builder.add_edge("generate_reply", "verify_grounding")
builder.add_edge("verify_grounding", END)
app = builder.compile()


def run_pipeline(thread: EmailThread, model: str = "gpt-4o-mini") -> ReplyOutput:
    return app.invoke({
        "thread": thread,
        "thread_as_text": "",
        "thread_intent": None,
        "draft_reply": "",
        "addressed_questions": [],
        "final_output": None,
        "model_name": model
    })["final_output"]
