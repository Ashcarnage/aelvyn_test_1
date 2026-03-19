"""FastAPI application entry point."""

import os

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from .middleware import handle_chat

app = FastAPI(
    title="Aelvyn Test 1 — AI Chat",
    version="0.1.0",
    description="ChatGPT-like chat app with pydantic_ai + AG-UI protocol",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3005",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/api/chat")
async def chat_endpoint(request: Request):
    """AG-UI compatible chat endpoint. Streams SSE events."""
    return await handle_chat(request)


@app.get("/health")
async def health():
    return {"status": "ok", "model": "gemini-2.5-flash"}
