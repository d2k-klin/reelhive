from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ValidationError
from strands.types.event_loop import Usage

from reelhive.core.context import RunContext
from reelhive.core.events import EventBus
from reelhive.nodes.base import AgentNode, FunctionNode, _no_usage, load_prompt
from reelhive.providers.factory import ProviderError, model_id


def deny_permission(request: Any, invocation: Any) -> Any:
    from copilot.generated.rpc import PermissionDecisionUserNotAvailable

    return PermissionDecisionUserNotAvailable()


class CopilotAgentNode(FunctionNode):
    """Same graph contract, with Copilot's runtime in place of a Strands model."""

    name = "copilot"

    def __init__(self, node: AgentNode) -> None:
        self.node = node
        super().__init__()

    async def execute(self, ctx: RunContext) -> Usage:
        prompt = self.node.build_prompt(ctx)
        if not isinstance(prompt, str):
            raise ProviderError(f"Copilot can't run {self.node.name}: it sends images")
        submitted, usage = await structured(
            name=self.node.name,
            model=model_id(ctx.config, "copilot", self.node.tier),
            system=load_prompt(self.node.prompt),
            prompt=prompt,
            output=self.node.output,
            directory=ctx.run_dir,
            events=ctx.events,
        )
        await asyncio.to_thread(self.node.apply, ctx, submitted)
        return usage


async def structured(
    *,
    name: str,
    model: str,
    system: str,
    prompt: str,
    output: type[BaseModel],
    directory: Path,
    events: EventBus,
) -> tuple[BaseModel, Usage]:
    """Run a text-only request with the single validated submit tool."""
    try:
        from copilot import CopilotClient
        from copilot.tools import Tool, ToolResult
    except ImportError as e:
        raise ProviderError("Install the Copilot extra: uv sync --extra copilot") from e

    submitted = None
    errors = []
    usage = _no_usage()
    tool_name = f"submit_{name}"

    def submit(invocation: Any) -> Any:
        nonlocal submitted
        try:
            submitted = output.model_validate(invocation.arguments)
        except ValidationError as e:
            errors.append(str(e))
            return ToolResult(text_result_for_llm=str(e), result_type="failure")
        return ToolResult(text_result_for_llm="Accepted")

    def stream(event: Any) -> None:
        kind = getattr(event.type, "value", event.type)
        if kind == "assistant.message_delta":
            events.emit("agent.text", node=name, text=event.data.delta_content or "")
        elif kind == "assistant.usage":
            usage["inputTokens"] += int(event.data.input_tokens or 0)
            usage["outputTokens"] += int(event.data.output_tokens or 0)
            usage["totalTokens"] = usage["inputTokens"] + usage["outputTokens"]

    # Only our side-effect-free submit tool bypasses the deny-all permission handler.
    tool = Tool(
        name=tool_name,
        description="Submit the validated result",
        handler=submit,
        parameters=output.model_json_schema(),
        skip_permission=True,
        is_terminal=True,
    )
    client = CopilotClient()
    try:
        await client.start()
        session = await client.create_session(
            model=model,
            tools=[tool],
            available_tools=[tool_name],
            on_permission_request=deny_permission,
            system_message={"mode": "replace", "content": system},
            streaming=True,
            on_event=stream,
            working_directory=str(directory.resolve()),
            enable_config_discovery=False,
            skip_custom_instructions=True,
            enable_file_hooks=False,
            enable_host_git_operations=False,
            enable_skills=False,
            enable_session_store=False,
            mcp_servers={},
        )
        try:
            await session.send_and_wait(prompt + f"\nCall {tool_name} to finish.", timeout=180)
            if submitted is None:
                events.emit("node.task", node=name, task="Repairing invalid structured output")
                await session.send_and_wait(
                    load_prompt("fixer") + f"\nRepair output for {tool_name}. Errors: {errors}", timeout=180
                )
            if submitted is None:
                raise ProviderError(f"Copilot {name} did not submit valid output: {errors}")
            return submitted, usage
        finally:
            await session.disconnect()
    finally:
        await client.stop()


async def list_models() -> list[str]:
    from copilot import CopilotClient

    client = CopilotClient()
    try:
        await client.start()
        return [model.id for model in await client.list_models()]
    finally:
        await client.stop()


async def auth_status() -> bool:
    from copilot import CopilotClient

    client = CopilotClient()
    try:
        await client.start()
        return bool((await client.get_auth_status()).isAuthenticated)
    finally:
        await client.stop()
