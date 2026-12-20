"""Agent console API: login, ticket intake, human review queue, metrics, user admin.

Security model: identity comes from a verified token (never from the request); the tenant comes from the user's DB record,
so a client cannot read or write another tenant's tickets; the role is re-read from the DB on every request.
"""
from __future__ import annotations
import re, uuid
from collections import Counter
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from app.agents.nodes import PII
from app.auth import DUMMY_HASH, hash_password, make_token, read_token, verify_password

IDENT = r"^[A-Za-z0-9_-]+$"
STATUS_FOR = {"auto_send": "auto_sent", "needs_review": "pending_review", "escalated": "escalated", "dropped": "dropped"}
OPEN, TICKET_ID = ("pending_review", "escalated"), re.compile(r"^[0-9a-f]{12}$")


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class TicketCreate(BaseModel):
    ticket: str = Field(min_length=1, max_length=4000)
    customer_id: str | None = Field(default=None, max_length=64, pattern=IDENT)


class ReviewRequest(BaseModel):
    action: Literal["approve", "edit", "reject", "resolve"]
    reply: str | None = Field(default=None, max_length=4000)
    note: str | None = Field(default=None, max_length=500)


class UserCreate(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)
    name: str = Field(default="", max_length=80)
    password: str = Field(min_length=8, max_length=128)
    role: Literal["agent", "admin"] = "agent"


def mask(text: str) -> str:
    for rx, tag in PII:
        text = rx.sub(tag, text)
    return text


def public(u) -> dict:
    return {"id": u["id"], "email": u["email"], "name": u["name"], "role": u["role"], "tenant": u["tenant"]}


def pct(vals, p):
    if not vals:
        return None
    v = sorted(vals)
    return round(v[int(round(p * (len(v) - 1)))], 3)


def build_router(*, db, state, secret, ttl_minutes, login_limiter, user_limiter) -> APIRouter:
    r = APIRouter()

    def current_user(request: Request):
        auth = request.headers.get("authorization", "")
        scheme, _, token = auth.partition(" ")
        uid = read_token(token, secret) if scheme.lower() == "bearer" and token else None
        user = db.user_by_id(uid) if uid else None
        if not user:
            raise HTTPException(401, "not signed in")
        return user

    def admin_only(user=Depends(current_user)):
        if user["role"] != "admin":
            raise HTTPException(403, "admin only")
        return user

    @r.post("/auth/login")
    def login(req: LoginRequest, request: Request):
        ip = request.client.host if request.client else "unknown"
        if not login_limiter.allow(ip):
            raise HTTPException(429, "too many login attempts, try again in a minute")
        user = db.user_by_email(req.email)
        ok = verify_password(req.password, user["password_hash"] if user else DUMMY_HASH)
        if not user or not ok:
            raise HTTPException(401, "invalid email or password")
        return {"token": make_token(user["id"], secret, ttl_minutes), "user": public(user)}

    @r.get("/auth/me")
    def me(user=Depends(current_user)):
        return public(user)

    @r.post("/console/tickets")
    def create_ticket(req: TicketCreate, user=Depends(current_user)):
        if not user_limiter.allow(f"u{user['id']}"):
            raise HTTPException(429, "rate limit exceeded, try again in a minute")
        svc = state["svc"]
        if svc is None:
            raise HTTPException(503, "service is starting up")
        try:
            res = svc.resolve(req.ticket, req.customer_id, user["tenant"])      # tenant from the account, not from the client
        except Exception as e:
            raise HTTPException(503, f"upstream model error: {type(e).__name__}") from e
        tid = uuid.uuid4().hex[:12]
        db.insert_ticket(dict(id=tid, tenant=user["tenant"], created_by=user["email"], customer_id=req.customer_id, ticket=req.ticket,
                              run_id=res["run_id"], outcome=res["outcome"], intent=res["intent"], status=STATUS_FOR.get(res["outcome"], "escalated"),
                              draft_reply=res["reply"], final_reply=res["reply"] if res["outcome"] == "auto_send" else "",
                              reasons=res["reasons"], citations=res["citations"], metrics=res["metrics"], spans=res["trace"]))
        return db.get_ticket(tid, user["tenant"])

    @r.get("/console/tickets")
    def list_tickets(status: str | None = None, limit: int = 50, user=Depends(current_user)):
        return db.list_tickets(user["tenant"], status, max(1, min(limit, 200)))

    @r.get("/console/tickets/{tid}")
    def get_ticket(tid: str, user=Depends(current_user)):
        t = db.get_ticket(tid, user["tenant"]) if TICKET_ID.match(tid) else None
        if not t:
            raise HTTPException(404, "ticket not found")
        return t

    @r.post("/console/tickets/{tid}/review")
    def review(tid: str, req: ReviewRequest, user=Depends(current_user)):
        t = db.get_ticket(tid, user["tenant"]) if TICKET_ID.match(tid) else None
        if not t:
            raise HTTPException(404, "ticket not found")
        a = req.action
        if a in ("edit", "resolve") and not (req.reply and req.reply.strip()):
            raise HTTPException(422, "a reply is required for this action")
        plan = {"approve": (("pending_review",), "approved", t["draft_reply"]),
                "edit": (("pending_review",), "approved_edited", mask(req.reply or "")),
                "reject": (OPEN, "rejected", ""),
                "resolve": (("escalated",), "resolved", mask(req.reply or ""))}[a]
        if not db.review_ticket(tid, user["tenant"], plan[0], plan[1], plan[2], user["email"], a, mask(req.note) if req.note else req.note):
            raise HTTPException(409, f"ticket is '{t['status']}' and cannot take action '{a}'")
        return db.get_ticket(tid, user["tenant"])

    @r.get("/console/metrics")
    def metrics(user=Depends(current_user)):
        rows = db.recent_for_metrics(user["tenant"])
        import json
        ms = [json.loads(x["metrics"]) for x in rows]
        outcomes, status = Counter(x["outcome"] for x in rows), Counter(x["status"] for x in rows)
        n = len(rows)
        drafts = status["approved"] + status["approved_edited"] + status["rejected"]
        rate = lambda k: round(outcomes[k] / n, 3) if n else None
        lat = [m.get("total_latency_s") for m in ms if m.get("total_latency_s") is not None]
        costs = [m.get("cost_usd", 0) for m in ms]
        return {"tickets": n, "outcomes": dict(outcomes), "status": dict(status), "auto_send_rate": rate("auto_send"), "escalation_rate": rate("escalated"),
                "human_edit_rate": round(status["approved_edited"] / drafts, 3) if drafts else None, "reviewed_drafts": drafts,
                "avg_cost_usd": round(sum(costs) / n, 6) if n else None, "p50_latency_s": pct(lat, 0.5), "p95_latency_s": pct(lat, 0.95),
                "pending_review": status["pending_review"], "open_escalations": status["escalated"]}

    @r.get("/console/users")
    def users(admin=Depends(admin_only)):
        return [dict(u) for u in db.list_users(admin["tenant"])]

    @r.post("/console/users", status_code=201)
    def add_user(req: UserCreate, admin=Depends(admin_only)):
        try:
            uid = db.create_user(req.email, hash_password(req.password), req.role, admin["tenant"], req.name)   # always the admin's own tenant
        except Exception as e:
            if "UNIQUE" in str(e):
                raise HTTPException(409, "an account with this email already exists") from e
            raise
        return public(db.user_by_id(uid))

    return r
