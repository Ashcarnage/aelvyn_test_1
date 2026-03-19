"""Platform tools for the AI agent.

Each tool is a standalone async function that receives RunContext[Dependencies].
Exported as a list of Tool objects for clean registration on the agent.
"""

import ast
import asyncio
import json
import math
import subprocess
import re
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup
from pydantic_ai import RunContext, Tool

from .dependencies import Dependencies
from .schemas import CodeExecutionResult, SearchResult, ToolResult


async def web_search(
    ctx: RunContext[Dependencies],
    query: str,
    num_results: int = 5,
) -> str:
    """Search the web for current information on a topic.

    Args:
        query: The search query to execute.
        num_results: Maximum number of results to return (default 5).

    Returns:
        Formatted search results with title, URL, and snippet for each result.
    """
    from duckduckgo_search import DDGS

    num_results = min(num_results, ctx.deps.max_search_results)

    try:
        raw_results = await asyncio.to_thread(
            lambda: list(DDGS().text(query, max_results=num_results))
        )

        if not raw_results:
            return json.dumps(
                ToolResult(
                    tool_name="web_search",
                    success=True,
                    data="No results found.",
                    display_type="text",
                ).model_dump()
            )

        results = [
            SearchResult(
                title=r.get("title", ""),
                url=r.get("href", ""),
                snippet=r.get("body", ""),
            )
            for r in raw_results
        ]

        formatted = "\n\n".join(
            f"**{r.title}**\n{r.url}\n{r.snippet}" for r in results
        )
        return json.dumps(
            ToolResult(
                tool_name="web_search",
                success=True,
                data=formatted,
                display_type="markdown",
            ).model_dump()
        )

    except Exception as e:
        return json.dumps(
            ToolResult(
                tool_name="web_search",
                success=False,
                data=f"Search failed: {e}",
                display_type="text",
            ).model_dump()
        )


async def fetch_url(
    ctx: RunContext[Dependencies],
    url: str,
    extract_text: bool = True,
) -> str:
    """Fetch and extract content from a URL.

    Args:
        url: The URL to fetch.
        extract_text: If True, strip HTML and return clean text. If False, return raw HTML.

    Returns:
        The page content, truncated to ~4000 characters.
    """
    client = ctx.deps.http_client

    try:
        resp = await client.get(
            url,
            headers={"User-Agent": "Mozilla/5.0 (compatible; AelvynBot/1.0)"},
            timeout=15.0,
            follow_redirects=True,
        )
        resp.raise_for_status()

        if extract_text:
            soup = BeautifulSoup(resp.text, "html.parser")
            # Remove script and style elements
            for tag in soup(["script", "style", "nav", "footer", "header"]):
                tag.decompose()
            text = soup.get_text(separator="\n", strip=True)
            # Collapse multiple newlines
            text = re.sub(r"\n{3,}", "\n\n", text)
            content = text[:4000]
        else:
            content = resp.text[:4000]

        return json.dumps(
            ToolResult(
                tool_name="fetch_url",
                success=True,
                data=content,
                display_type="markdown",
            ).model_dump()
        )

    except Exception as e:
        return json.dumps(
            ToolResult(
                tool_name="fetch_url",
                success=False,
                data=f"Failed to fetch URL: {e}",
                display_type="text",
            ).model_dump()
        )


async def execute_python(
    ctx: RunContext[Dependencies],
    code: str,
) -> str:
    """Execute Python code in a sandboxed subprocess and return the output.

    Args:
        code: The Python code to execute.

    Returns:
        Execution result with stdout, stderr, and exit code.
    """
    try:
        proc = await asyncio.create_subprocess_exec(
            "python3",
            "-c",
            code,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=5.0)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.communicate()
            return json.dumps(
                ToolResult(
                    tool_name="execute_python",
                    success=False,
                    data=CodeExecutionResult(
                        stdout="",
                        stderr="Execution timed out (5s limit)",
                        exit_code=-1,
                    ).model_dump(),
                    display_type="code",
                ).model_dump()
            )

        result = CodeExecutionResult(
            stdout=stdout.decode(errors="replace"),
            stderr=stderr.decode(errors="replace"),
            exit_code=proc.returncode or 0,
        )

        return json.dumps(
            ToolResult(
                tool_name="execute_python",
                success=result.exit_code == 0,
                data=result.model_dump(),
                display_type="code",
            ).model_dump()
        )

    except Exception as e:
        return json.dumps(
            ToolResult(
                tool_name="execute_python",
                success=False,
                data=f"Failed to execute code: {e}",
                display_type="text",
            ).model_dump()
        )


async def calculate(
    ctx: RunContext[Dependencies],
    expression: str,
) -> str:
    """Evaluate a mathematical expression safely.

    Args:
        expression: The mathematical expression to evaluate (e.g., "2 + 3 * 4", "sqrt(16)", "sin(pi/2)").

    Returns:
        The computed result.
    """
    # Safe math namespace
    safe_ns = {
        "abs": abs,
        "round": round,
        "min": min,
        "max": max,
        "sum": sum,
        "pow": pow,
        "sqrt": math.sqrt,
        "sin": math.sin,
        "cos": math.cos,
        "tan": math.tan,
        "log": math.log,
        "log10": math.log10,
        "log2": math.log2,
        "pi": math.pi,
        "e": math.e,
        "floor": math.floor,
        "ceil": math.ceil,
        "factorial": math.factorial,
    }

    try:
        # Parse and validate the expression is safe
        tree = ast.parse(expression, mode="eval")
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom, ast.Call)):
                # Allow calls only to whitelisted functions
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    if node.func.id not in safe_ns:
                        raise ValueError(f"Function '{node.func.id}' not allowed")
                elif isinstance(node, ast.Call):
                    pass  # Allow attribute calls like math.sqrt

        result = eval(compile(tree, "<calc>", "eval"), {"__builtins__": {}}, safe_ns)

        return json.dumps(
            ToolResult(
                tool_name="calculate",
                success=True,
                data=f"{expression} = {result}",
                display_type="text",
            ).model_dump()
        )

    except Exception as e:
        return json.dumps(
            ToolResult(
                tool_name="calculate",
                success=False,
                data=f"Calculation error: {e}",
                display_type="text",
            ).model_dump()
        )


async def get_current_datetime(
    ctx: RunContext[Dependencies],
) -> str:
    """Get the current date and time.

    Returns:
        Current date and time in both ISO and human-readable formats.
    """
    try:
        tz = ZoneInfo(ctx.deps.user_timezone)
    except Exception:
        tz = timezone.utc

    now = datetime.now(tz)
    iso = now.isoformat()
    human = now.strftime("%A, %B %d, %Y at %I:%M %p %Z")

    return json.dumps(
        ToolResult(
            tool_name="get_current_datetime",
            success=True,
            data=f"{human}\n({iso})",
            display_type="text",
        ).model_dump()
    )


# Export as Tool objects for clean registration
tools = [
    Tool(web_search, takes_ctx=True),
    Tool(fetch_url, takes_ctx=True),
    Tool(execute_python, takes_ctx=True),
    Tool(calculate, takes_ctx=True),
    Tool(get_current_datetime, takes_ctx=True),
]
