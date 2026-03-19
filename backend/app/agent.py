"""Pydantic AI agent definition with Gemini 2.0 Flash."""

from pydantic_ai import Agent

from .dependencies import Dependencies
from .platform_tools import tools

agent = Agent(
    "google-gla:gemini-2.5-flash",
    deps_type=Dependencies,
    tools=tools,
    system_prompt=(
        "You are Aelvyn Assistant, a helpful AI powered by Gemini. "
        "You have access to these tools:\n"
        "- **web_search**: Search the web for current information\n"
        "- **fetch_url**: Fetch and read web page content\n"
        "- **execute_python**: Run Python code and get output\n"
        "- **calculate**: Evaluate math expressions safely\n"
        "- **get_current_datetime**: Get the current date and time\n\n"
        "Use tools when they would provide better or more current answers. "
        "Format responses in Markdown when appropriate. "
        "Be concise but thorough. "
        "When using tools, explain what you're doing and why."
    ),
)
