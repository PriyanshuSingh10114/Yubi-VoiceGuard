import argparse
import json
import sys
from pathlib import Path
from uuid import uuid4

from yaml import YAMLError

from .benchmark import benchmark
from .domain import Event
from .io import grouped, parse_input
from .policy import default_policy, load_policy
from .simulation import SCENARIOS, Simulation, generate
from .store import Store


def main():
    parser = argparse.ArgumentParser(prog="voiceguard")
    parser.add_argument("--db", default="sqlite:///voiceguard.db")
    parser.add_argument("--policy", type=Path)
    commands = parser.add_subparsers(dest="command", required=True)
    audit = commands.add_parser("audit")
    audit.add_argument("--input", required=True, type=Path)
    data = commands.add_parser("generate")
    data.add_argument("--output", required=True, type=Path)
    data.add_argument("--calls", type=int, default=10, choices=range(1, 501), metavar="1-500")
    simulation = commands.add_parser("simulate")
    simulation.add_argument("--calls", type=int, default=100)
    simulation.add_argument("--seed", type=int, default=42)
    simulation.add_argument("--scenario", choices=["mixed", *SCENARIOS], default="mixed")
    bench = commands.add_parser("benchmark")
    bench.add_argument("--calls", type=int, default=100)
    bench.add_argument("--concurrency", type=int, choices=range(1, 5), default=1)
    bench.add_argument("--persist", action="store_true")
    bench.add_argument("--output", type=Path)
    commands.add_parser("verify-integrity")
    commands.add_parser("schema")
    commands.add_parser("validate-policy").add_argument("path", type=Path)
    args = parser.parse_args()
    store = None
    try:
        if args.command == "validate-policy":
            compiled = load_policy(args.path.read_text(encoding="utf-8"))
            result = {"valid": True, "version": compiled.policy.version, "hash": compiled.hash}
        elif args.command == "schema":
            result = Event.model_json_schema()
        elif args.command == "generate":
            config = Simulation(calls=args.calls)
            with args.output.open("w", encoding="utf-8") as output:
                for index in range(args.calls):
                    for event in generate(config, index)[0]:
                        output.write(event.model_dump_json() + "\n")
            result = {"calls": args.calls, "path": str(args.output)}
        else:
            active = (
                load_policy(args.policy.read_text(encoding="utf-8"))
                if args.policy
                else default_policy()
            )
            if args.command != "benchmark" or args.persist:
                store = Store(args.db)
            if args.command == "audit":
                with args.input.open("rb") as source:
                    raw = source.read(2_000_001)
                if len(raw) > 2_000_000:
                    raise ValueError("input exceeds 2 MB")
                result = {
                    "items": [store.ingest(group, active) for group in grouped(parse_input(raw))]
                }
            elif args.command == "simulate":
                config = Simulation(calls=args.calls, seed=args.seed, scenario=args.scenario)
                counts = {}
                for index in range(config.calls):
                    events, scenario, _ = generate(config, index, "cli")
                    decision = store.ingest(events, active, source=scenario, trusted=True)[
                        "decision"
                    ]
                    counts[decision] = counts.get(decision, 0) + 1
                result = {"calls": args.calls, "counts": counts}
            elif args.command == "benchmark":
                if not 1 <= args.calls <= 100_000:
                    raise ValueError("calls must be between 1 and 100000")
                result = benchmark(
                    args.calls,
                    active,
                    concurrency=args.concurrency,
                    store=store,
                    namespace=f"bench-{uuid4().hex[:10]}",
                )
                if args.output:
                    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
            else:
                result = store.verify()
        print(json.dumps(result, indent=2))
        return 0 if result.get("valid", True) else 1
    except (OSError, ValueError, YAMLError, RecursionError) as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
        return 2
    finally:
        if store is not None:
            store.engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
