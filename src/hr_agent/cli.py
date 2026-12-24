"""Command line: ask, eval, serve."""

import argparse
import os
from pathlib import Path

from .agent import HRAgent
from .answerers import AnswererError, ClaudeAnswerer, ExtractiveAnswerer
from .evaluate import evaluate, load_cases, save_answers
from .policies import load_sections


def build_agent(engine: str, policies: Path, log: Path | None = None) -> HRAgent:
    try:
        answerer = ClaudeAnswerer() if engine == "claude" else ExtractiveAnswerer()
    except AnswererError as error:
        raise SystemExit(f"hr-agent: {error}") from error
    return HRAgent(load_sections(policies), answerer, log)


def main() -> None:
    parser = argparse.ArgumentParser(prog="hr-agent", description=__doc__)
    parser.add_argument("--policies", type=Path, default=Path("policies"))
    parser.add_argument(
        "--engine",
        choices=["extractive", "claude"],
        default=os.getenv("HR_AGENT_ENGINE", "extractive"),
        help="extractive runs offline; claude needs ANTHROPIC_API_KEY",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("ask").add_argument("question")
    evaluation = commands.add_parser("eval")
    evaluation.add_argument("--split", choices=["dev", "test", "fresh"])
    evaluation.add_argument("--cases", type=Path, default=Path("evals/questions.jsonl"))
    evaluation.add_argument("--save", type=Path, help="write every answer to this CSV file for review")
    serve = commands.add_parser("serve")
    serve.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    if args.command == "ask":
        reply = build_agent(args.engine, args.policies).ask(args.question)
        print(reply.text)
        for source in reply.sources:
            print(f"  Fonte: {source.citation}")
    elif args.command == "eval":
        agent = build_agent(args.engine, args.policies)
        result = evaluate(agent, load_cases(args.cases, args.split))
        for metric in ("right_source", "correct_refusal"):
            hits, total = result[metric]
            print(f"{metric:16} {hits}/{total}")
        print(f"{'cost_usd':16} {'unknown' if result['cost_usd'] is None else result['cost_usd']}")
        for failure in result["failures"]:
            print(f"  MISS {failure}")
        if args.save:
            save_answers(result["rows"], args.save)
            print(f"answers saved to {args.save}")
    else:
        import uvicorn

        from .web import create_app

        agent = build_agent(args.engine, args.policies, Path("logs/audit.jsonl"))
        uvicorn.run(create_app(agent), host="127.0.0.1", port=args.port)


if __name__ == "__main__":
    main()
