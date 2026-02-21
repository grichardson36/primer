"""
Attractor CLI entry point.
Commands: run, lint, agent, models
"""
from __future__ import annotations

import argparse
import json
import sys


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="attractor",
        description="Attractor: DOT-based AI pipeline runner with unified LLM client",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  attractor run pipeline.dot --context '{"name": "Alice"}'
  attractor lint pipeline.dot
  attractor agent "Fix the login bug" --model claude-opus-4-6
  attractor models --provider anthropic
""",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # run command
    run_p = subparsers.add_parser("run", help="Execute a DOT pipeline")
    run_p.add_argument("pipeline", help="Path to .dot pipeline file")
    run_p.add_argument(
        "--context",
        help="JSON string of initial context variables",
        default="{}",
    )
    run_p.add_argument(
        "--model",
        help="Default LLM model for LLM nodes",
        default="claude-sonnet-4-6",
    )
    run_p.add_argument(
        "--provider",
        help="Default LLM provider (anthropic/openai/gemini)",
    )
    run_p.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate the pipeline without executing it",
    )

    # lint command
    lint_p = subparsers.add_parser("lint", help="Validate a DOT pipeline file")
    lint_p.add_argument("pipeline", help="Path to .dot pipeline file")

    # agent command
    agent_p = subparsers.add_parser("agent", help="Run an interactive coding agent session")
    agent_p.add_argument(
        "task",
        nargs="?",
        help="Task to execute (runs non-interactively if provided)",
    )
    agent_p.add_argument(
        "--model",
        help="Model to use",
        default="claude-sonnet-4-6",
    )
    agent_p.add_argument(
        "--provider",
        help="Provider (anthropic/openai/gemini)",
        default="anthropic",
    )
    agent_p.add_argument(
        "--working-dir",
        help="Working directory for the agent",
        default=".",
    )
    agent_p.add_argument(
        "--max-turns",
        type=int,
        default=0,
        help="Maximum total LLM turns (0 = unlimited)",
    )

    # models command
    models_p = subparsers.add_parser("models", help="List known models in the catalog")
    models_p.add_argument(
        "--provider",
        help="Filter by provider (anthropic/openai/gemini)",
    )

    args = parser.parse_args()

    if args.command == "run":
        _cmd_run(args)
    elif args.command == "lint":
        _cmd_lint(args)
    elif args.command == "agent":
        _cmd_agent(args)
    elif args.command == "models":
        _cmd_models(args)


def _cmd_run(args: argparse.Namespace) -> None:
    """Execute a DOT pipeline."""
    from attractor.pipeline.dot_parser import DOTParser
    from attractor.pipeline.lint import lint
    from attractor.pipeline.engine import PipelineEngine

    try:
        pipeline = DOTParser.parse_file(args.pipeline)
    except FileNotFoundError:
        print(f"Error: Pipeline file not found: {args.pipeline}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error parsing pipeline: {e}", file=sys.stderr)
        sys.exit(1)

    issues = lint(pipeline)
    for issue in issues:
        print(f"[lint] {issue}", file=sys.stderr)

    if any(i.startswith("ERROR") for i in issues):
        print(
            "Pipeline has errors. Fix them before running.",
            file=sys.stderr,
        )
        sys.exit(1)

    if args.dry_run:
        print(
            f"Pipeline '{pipeline.name}' validated OK. "
            f"{len(pipeline.nodes)} nodes, {len(pipeline.edges)} edges."
        )
        return

    try:
        context = json.loads(args.context)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid --context JSON: {e}", file=sys.stderr)
        sys.exit(1)

    engine = PipelineEngine(
        default_model=args.model,
        default_provider=getattr(args, "provider", None),
    )

    print(f"Running pipeline '{pipeline.name}'...")
    result = engine.run(pipeline, initial_context=context)

    print(f"\n{'=' * 60}")
    print(f"Pipeline:        {result.pipeline_name}")
    print(f"Status:          {result.status}")
    print(f"Duration:        {result.duration_ms}ms")
    print(f"Nodes executed:  {len(result.executions)}")

    if result.error:
        print(f"\nError: {result.error}", file=sys.stderr)
        sys.exit(1)

    if result.context.get("last_output"):
        print(f"\nFinal output:\n{result.context['last_output']}")


def _cmd_lint(args: argparse.Namespace) -> None:
    """Lint a DOT pipeline file and report issues."""
    from attractor.pipeline.dot_parser import DOTParser
    from attractor.pipeline.lint import lint

    try:
        pipeline = DOTParser.parse_file(args.pipeline)
    except FileNotFoundError:
        print(f"Error: File not found: {args.pipeline}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error parsing pipeline: {e}", file=sys.stderr)
        sys.exit(1)

    issues = lint(pipeline)

    if not issues:
        print(
            f"Pipeline '{pipeline.name}' is valid. "
            f"{len(pipeline.nodes)} nodes, {len(pipeline.edges)} edges."
        )
    else:
        for issue in issues:
            print(issue)

    errors = [i for i in issues if i.startswith("ERROR")]
    sys.exit(1 if errors else 0)


def _cmd_agent(args: argparse.Namespace) -> None:
    """Run an interactive or non-interactive coding agent session."""
    import asyncio
    from attractor.llm.client import Client
    from attractor.agent.session import Session, SessionConfig
    from attractor.agent.environment import LocalExecutionEnvironment
    from attractor.agent.profiles.anthropic import AnthropicProfile
    from attractor.agent.profiles.openai import OpenAIProfile
    from attractor.agent.profiles.gemini import GeminiProfile
    from attractor.agent.events import EventKind

    working_dir = getattr(args, "working_dir", ".")
    env = LocalExecutionEnvironment(working_dir=working_dir)
    client = Client.from_env()

    profile_map = {
        "anthropic": AnthropicProfile,
        "openai": OpenAIProfile,
        "gemini": GeminiProfile,
    }
    ProfileClass = profile_map.get(args.provider, AnthropicProfile)
    profile = ProfileClass(model=args.model)

    config = SessionConfig(max_turns=getattr(args, "max_turns", 0))
    session = Session(profile, env, client, config)

    async def run_task(task: str) -> None:
        print(f"[agent] Task: {task}")
        print(f"[agent] Model: {args.model} ({args.provider})")
        print("-" * 60)
        async for event in session.submit(task):
            if event.kind == EventKind.ASSISTANT_TEXT_END:
                text = event.data.get("text", "")
                if text:
                    print(text)
            elif event.kind == EventKind.TOOL_CALL_START:
                tool_name = event.data.get("tool_name", "?")
                print(f"\n[tool: {tool_name}]", end="", flush=True)
            elif event.kind == EventKind.TOOL_CALL_END:
                print(" done", flush=True)
            elif event.kind == EventKind.LOOP_DETECTION:
                print(
                    f"\n[warning] {event.data.get('message', 'Loop detected')}",
                    file=sys.stderr,
                )
            elif event.kind == EventKind.TURN_LIMIT:
                print(
                    f"\n[info] Turn limit reached: {event.data.get('reason')}",
                    file=sys.stderr,
                )
            elif event.kind == EventKind.ERROR:
                print(
                    f"\n[error] {event.data.get('error', 'Unknown error')}",
                    file=sys.stderr,
                )
            elif event.kind == EventKind.SESSION_END:
                pass

    if args.task:
        asyncio.run(run_task(args.task))
    else:
        # Interactive REPL mode
        print(f"[agent] Interactive mode. Model: {args.model} ({args.provider})")
        print(f"[agent] Working dir: {working_dir}")
        print("Type your task and press Enter. Ctrl+C or Ctrl+D to quit.\n")
        while True:
            try:
                task = input("> ").strip()
                if task:
                    asyncio.run(run_task(task))
                    # Reset session for next input
                    session = Session(profile, env, client, config)
            except (KeyboardInterrupt, EOFError):
                print("\nGoodbye.")
                break


def _cmd_models(args: argparse.Namespace) -> None:
    """List known models in the catalog."""
    from attractor.llm.catalog import list_models

    provider = getattr(args, "provider", None)
    models = list_models(provider=provider)

    if not models:
        if provider:
            print(f"No models found for provider '{provider}'.")
        else:
            print("No models in catalog.")
        return

    header = f"{'Model ID':<42} {'Provider':<12} {'Context':>10} {'Tools':<6} {'Vision':<7} Reasoning"
    print(header)
    print("-" * 90)
    for m in models:
        ctx = f"{m.context_window:,}"
        tools = "yes" if m.supports_tools else ""
        vision = "yes" if m.supports_vision else ""
        reasoning = "yes" if m.supports_reasoning else ""
        print(f"{m.id:<42} {m.provider:<12} {ctx:>10} {tools:<6} {vision:<7} {reasoning}")


if __name__ == "__main__":
    main()
