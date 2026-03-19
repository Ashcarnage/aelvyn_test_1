"""AG-UI middleware: translates pydantic_ai streaming into AG-UI protocol events.

Uses agent.iter() to access graph nodes for precise custom event injection
at thinking, tool call, and text generation boundaries.
"""

import json
import uuid
from datetime import datetime, timezone

from fastapi import Request
from fastapi.responses import StreamingResponse
from httpx import AsyncClient
from pydantic_ai import Agent
from pydantic_ai.messages import (
    ModelRequest,
    ModelResponse,
    ModelMessagesTypeAdapter,
    TextPart,
    ToolCallPart,
    ToolReturnPart,
    UserPromptPart,
    PartStartEvent,
    PartDeltaEvent,
    TextPartDelta,
    ToolCallPartDelta,
    FunctionToolCallEvent,
    FunctionToolResultEvent,
)

from .agent import agent
from .dependencies import Dependencies
from .events import (
    STATUS_UPDATE,
    THINKING_END,
    THINKING_START,
    TOOL_PROGRESS,
)

# ---- In-memory session store (thread_id → serialized messages) ----
_sessions: dict[str, bytes] = {}


def _ts() -> str:
    """ISO timestamp."""
    return datetime.now(timezone.utc).isoformat()


def _sse(event_data: dict) -> str:
    """Encode a dict as an SSE data line."""
    return f"data: {json.dumps(event_data)}\n\n"


def _extract_user_message(messages: list[dict]) -> str:
    """Extract the last user message content from AG-UI messages."""
    for msg in reversed(messages):
        if msg.get("role") == "user":
            content = msg.get("content", "")
            if isinstance(content, str):
                return content
            if isinstance(content, list):
                # Handle content parts
                return " ".join(
                    p.get("text", "") for p in content if isinstance(p, dict)
                )
    return ""


def _build_message_history(messages: list[dict]) -> list[ModelRequest | ModelResponse]:
    """Convert AG-UI messages to pydantic_ai message history (excluding last user msg)."""
    history: list[ModelRequest | ModelResponse] = []
    # Skip the last user message (it will be the prompt)
    msgs = messages[:-1] if messages else []

    for msg in msgs:
        role = msg.get("role", "")
        content = msg.get("content", "")
        if isinstance(content, list):
            content = " ".join(
                p.get("text", "") for p in content if isinstance(p, dict)
            )

        if role == "user":
            history.append(
                ModelRequest(parts=[UserPromptPart(content=content)])
            )
        elif role == "assistant":
            history.append(
                ModelResponse(parts=[TextPart(content=content)])
            )

    return history


async def handle_chat(request: Request):
    """Main AG-UI chat handler.

    Accepts a RunAgentInput-like JSON body, runs the pydantic_ai agent with
    agent.iter() for full tool execution support, and emits AG-UI protocol
    events over SSE. Maintains session memory per thread_id.
    """
    body = await request.json()
    messages = body.get("messages", [])
    thread_id = body.get("thread_id", str(uuid.uuid4()))
    run_id = body.get("run_id", str(uuid.uuid4()))

    # Load session history if it exists, otherwise build from AG-UI messages
    if thread_id in _sessions:
        message_history = ModelMessagesTypeAdapter.validate_json(_sessions[thread_id])
    else:
        message_history = _build_message_history(messages)

    user_prompt = _extract_user_message(messages)

    async def event_generator():
        deps = Dependencies(http_client=AsyncClient())
        msg_id = str(uuid.uuid4())
        text_started = False
        thinking_ended = False

        try:
            # --- RUN_STARTED ---
            yield _sse({
                "type": "RUN_STARTED",
                "timestamp": _ts(),
                "threadId": thread_id,
                "runId": run_id,
            })

            # --- CUSTOM: thinking_start ---
            yield _sse({
                "type": "CUSTOM",
                "timestamp": _ts(),
                "name": THINKING_START,
                "value": {"thinking_type": "reasoning"},
            })

            yield _sse({
                "type": "CUSTOM",
                "timestamp": _ts(),
                "name": STATUS_UPDATE,
                "value": {"status": "Thinking...", "icon": "brain"},
            })

            # Use agent.iter() for full tool execution support
            async with agent.iter(
                user_prompt,
                deps=deps,
                message_history=message_history or None,
            ) as run:
                async for node in run:

                    if Agent.is_model_request_node(node):
                        # Stream text and tool call parts from the model
                        async with node.stream(run.ctx) as stream:
                            async for event in stream:

                                if isinstance(event, PartStartEvent):
                                    if isinstance(event.part, TextPart):
                                        # First text → end thinking, start text message
                                        if not thinking_ended:
                                            yield _sse({
                                                "type": "CUSTOM",
                                                "timestamp": _ts(),
                                                "name": THINKING_END,
                                                "value": {},
                                            })
                                            thinking_ended = True

                                        if not text_started:
                                            yield _sse({
                                                "type": "TEXT_MESSAGE_START",
                                                "timestamp": _ts(),
                                                "messageId": msg_id,
                                                "role": "assistant",
                                            })
                                            text_started = True

                                        # Emit initial text content if any
                                        if event.part.content:
                                            yield _sse({
                                                "type": "TEXT_MESSAGE_CONTENT",
                                                "timestamp": _ts(),
                                                "messageId": msg_id,
                                                "delta": event.part.content,
                                            })

                                    elif isinstance(event.part, ToolCallPart):
                                        # Tool call starting from model
                                        tc_id = event.part.tool_call_id or str(uuid.uuid4())
                                        yield _sse({
                                            "type": "TOOL_CALL_START",
                                            "timestamp": _ts(),
                                            "toolCallId": tc_id,
                                            "toolCallName": event.part.tool_name,
                                            "parentMessageId": msg_id,
                                        })
                                        yield _sse({
                                            "type": "CUSTOM",
                                            "timestamp": _ts(),
                                            "name": TOOL_PROGRESS,
                                            "value": {
                                                "tool_name": event.part.tool_name,
                                                "stage": "preparing",
                                                "progress": 10,
                                            },
                                        })
                                        # Emit initial args if present
                                        try:
                                            args_str = event.part.args_as_json_str()
                                            if args_str:
                                                yield _sse({
                                                    "type": "TOOL_CALL_ARGS",
                                                    "timestamp": _ts(),
                                                    "toolCallId": tc_id,
                                                    "delta": args_str,
                                                })
                                        except Exception:
                                            pass

                                elif isinstance(event, PartDeltaEvent):
                                    if isinstance(event.delta, TextPartDelta):
                                        if not text_started:
                                            if not thinking_ended:
                                                yield _sse({
                                                    "type": "CUSTOM",
                                                    "timestamp": _ts(),
                                                    "name": THINKING_END,
                                                    "value": {},
                                                })
                                                thinking_ended = True
                                            yield _sse({
                                                "type": "TEXT_MESSAGE_START",
                                                "timestamp": _ts(),
                                                "messageId": msg_id,
                                                "role": "assistant",
                                            })
                                            text_started = True

                                        yield _sse({
                                            "type": "TEXT_MESSAGE_CONTENT",
                                            "timestamp": _ts(),
                                            "messageId": msg_id,
                                            "delta": event.delta.content_delta,
                                        })

                                    elif isinstance(event.delta, ToolCallPartDelta):
                                        if event.delta.args_delta:
                                            yield _sse({
                                                "type": "TOOL_CALL_ARGS",
                                                "timestamp": _ts(),
                                                "toolCallId": event.delta.tool_call_id or "",
                                                "delta": event.delta.args_delta,
                                            })

                    elif Agent.is_call_tools_node(node):
                        # Tools are about to be executed — emit events for each
                        tool_call_parts = [
                            p for p in node.model_response.parts
                            if isinstance(p, ToolCallPart)
                        ]
                        for tc_part in tool_call_parts:
                            tc_id = tc_part.tool_call_id or str(uuid.uuid4())

                            yield _sse({
                                "type": "TOOL_CALL_END",
                                "timestamp": _ts(),
                                "toolCallId": tc_id,
                            })
                            yield _sse({
                                "type": "CUSTOM",
                                "timestamp": _ts(),
                                "name": TOOL_PROGRESS,
                                "value": {
                                    "tool_name": tc_part.tool_name,
                                    "stage": "executing",
                                    "progress": 50,
                                },
                            })
                            yield _sse({
                                "type": "CUSTOM",
                                "timestamp": _ts(),
                                "name": STATUS_UPDATE,
                                "value": {
                                    "status": f"Running {tc_part.tool_name}...",
                                    "icon": "tool",
                                },
                            })

                        # Actually execute the tools
                        async with node.stream(run.ctx) as tool_stream:
                            async for event in tool_stream:
                                if isinstance(event, FunctionToolResultEvent):
                                    tc_id = event.result.tool_call_id if hasattr(event.result, 'tool_call_id') else ""
                                    tool_name = event.result.tool_name if hasattr(event.result, 'tool_name') else ""

                                    yield _sse({
                                        "type": "TOOL_CALL_RESULT",
                                        "timestamp": _ts(),
                                        "toolCallId": tc_id,
                                        "messageId": str(uuid.uuid4()),
                                        "role": "tool",
                                        "content": str(event.result.content),
                                    })
                                    yield _sse({
                                        "type": "CUSTOM",
                                        "timestamp": _ts(),
                                        "name": TOOL_PROGRESS,
                                        "value": {
                                            "tool_name": tool_name,
                                            "stage": "completed",
                                            "progress": 100,
                                        },
                                    })

                    elif Agent.is_end_node(node):
                        break

            # Save session history
            if run.result:
                from pydantic_core import to_json
                _sessions[thread_id] = to_json(run.result.all_messages())

            # --- TEXT_MESSAGE_END ---
            if text_started:
                yield _sse({
                    "type": "TEXT_MESSAGE_END",
                    "timestamp": _ts(),
                    "messageId": msg_id,
                })

            # --- RUN_FINISHED ---
            yield _sse({
                "type": "RUN_FINISHED",
                "timestamp": _ts(),
                "threadId": thread_id,
                "runId": run_id,
            })

        except Exception as e:
            if not thinking_ended:
                yield _sse({
                    "type": "CUSTOM",
                    "timestamp": _ts(),
                    "name": THINKING_END,
                    "value": {},
                })

            yield _sse({
                "type": "RUN_ERROR",
                "timestamp": _ts(),
                "message": str(e),
                "code": "AGENT_ERROR",
            })

        finally:
            await deps.http_client.aclose()

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
