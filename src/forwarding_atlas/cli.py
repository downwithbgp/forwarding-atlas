"""Command-line interface for the Phase I research software."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from . import __version__
from .experiments import candidate_pool_document, run_demo
from .manifest import write_json
from .validation import SchemaValidationError, validate_committed_data


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="forwarding-atlas",
        description="Off-device research tools for Forwarding Atlas Phase I.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    demo = subparsers.add_parser(
        "demo",
        help="run the synthetic rule-identification and Mealy-learning demonstrations",
    )
    demo.add_argument("--out", default="analysis/results", help="output directory")
    demo.add_argument("--seed", type=int, default=0, help="scenario seed (recorded in manifests)")
    demo.add_argument(
        "--host-label",
        default="redacted",
        help="non-sensitive host label stored in manifests (do not use a hostname by default)",
    )
    demo.add_argument(
        "--root",
        default=".",
        help="repository root used for scenario and manifest paths",
    )

    validate = subparsers.add_parser(
        "validate-data",
        help="validate committed JSON/YAML artifacts against the schemas",
    )
    validate.add_argument(
        "--root",
        default=".",
        help="repository root (defaults to the current directory)",
    )

    export = subparsers.add_parser(
        "export-candidates",
        help="write the deterministic synthetic candidate pools to JSON",
    )
    export.add_argument(
        "--out",
        default="data/synthetic/candidate-pools.json",
        help="output path",
    )

    independent = subparsers.add_parser(
        "independent",
        help="run the Phase II-A held-out evaluation of independently authored synthetic DUTs",
    )
    independent.add_argument(
        "--root",
        default=".",
        help="repository root (defaults to the current directory)",
    )

    identifiability = subparsers.add_parser(
        "identifiability",
        help="search declared interfaces for interventions that separate equivalent device pairs",
    )
    identifiability.add_argument(
        "--root",
        default=".",
        help="repository root (defaults to the current directory)",
    )

    efficiency = subparsers.add_parser(
        "efficiency",
        help="compare stimulus-selection strategies over repeated paired trials",
    )
    efficiency.add_argument(
        "--root",
        default=".",
        help="repository root (defaults to the current directory)",
    )
    efficiency.add_argument(
        "--trials",
        type=int,
        default=12,
        help="number of paired trials",
    )

    measurement = subparsers.add_parser(
        "measurement-qualification",
        help="run the isolated-namespace measurement qualification with calibrated controls",
    )
    measurement.add_argument(
        "--root",
        default=".",
        help="repository root (defaults to the current directory)",
    )
    measurement.add_argument(
        "--repetitions",
        type=int,
        default=3,
        help="baseline repetitions used to establish the noise floor",
    )

    return parser


def _cmd_demo(args: argparse.Namespace) -> int:
    summary = run_demo(
        out_dir=args.out,
        seed=args.seed,
        host_label=args.host_label,
        root=args.root,
    )
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    try:
        validated = validate_committed_data(root=args.root)
    except SchemaValidationError as exc:
        print(f"validation failed: {exc}", file=sys.stderr)
        return 1
    print(f"validated {len(validated)} artifact(s)")
    for path, schema in validated:
        print(f"  {path} -> {schema}")
    return 0


def _cmd_export_candidates(args: argparse.Namespace) -> int:
    write_json(args.out, candidate_pool_document())
    print(f"wrote {args.out}")
    return 0


def _cmd_independent(args: argparse.Namespace) -> int:
    from .independent.evaluation import run_all

    summary = run_all(args.root)
    print(json.dumps(summary["outcome_metrics"], indent=2, sort_keys=True))
    return 0


def _cmd_identifiability(args: argparse.Namespace) -> int:
    from .identifiability.evaluation import run_all

    summary = run_all(args.root)
    print(json.dumps(summary["verdict_counts"], indent=2, sort_keys=True))
    return 0


def _cmd_efficiency(args: argparse.Namespace) -> int:
    from .efficiency.evaluation import run_all

    summary = run_all(args.root, trial_count=args.trials)
    print(
        json.dumps(
            {
                "trial_count": summary["trial_count"],
                "ranking_computational": summary["ranking_computational"],
                "ranking_measurement": summary["ranking_measurement"],
                "agree": summary["computational_and_measurement_agree"],
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


def _cmd_measurement_qualification(args: argparse.Namespace) -> int:
    from .measurement.qualification import run_all

    summary = run_all(args.root, repetitions=args.repetitions)
    print(
        json.dumps(
            {
                "controls_detected": summary["controls_detected"],
                "controls_total": summary["controls_total"],
                "all_controls_detected": summary["all_controls_detected"],
                "controls": {item["trial"]: item["detected"] for item in summary["controls"]},
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "demo":
        return _cmd_demo(args)
    if args.command == "validate-data":
        return _cmd_validate(args)
    if args.command == "export-candidates":
        return _cmd_export_candidates(args)
    if args.command == "independent":
        return _cmd_independent(args)
    if args.command == "identifiability":
        return _cmd_identifiability(args)
    if args.command == "efficiency":
        return _cmd_efficiency(args)
    if args.command == "measurement-qualification":
        return _cmd_measurement_qualification(args)
    parser.error(f"unknown command: {args.command}")
    return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
