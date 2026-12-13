import argparse
import json
import sys
from .core import leakage, lint_records, load_jsonl, severity_at_least


def main(argv=None):
    parser = argparse.ArgumentParser(prog="dataset-lint")
    sub = parser.add_subparsers(dest="command", required=True)
    lint = sub.add_parser("lint")
    lint.add_argument("path")
    lint.add_argument("--fail-on", choices=["warning", "error", "leakage"])
    compare = sub.add_parser("compare")
    compare.add_argument("train")
    compare.add_argument("eval")
    compare.add_argument("--fail-on", choices=["warning", "error", "leakage"], default="leakage")
    args = parser.parse_args(argv)
    if args.command == "lint":
        findings = lint_records(load_jsonl(args.path))
    else:
        findings = leakage(load_jsonl(args.train), load_jsonl(args.eval))
    print(json.dumps(findings, indent=2))
    threshold = args.fail_on or "error"
    return 1 if any(severity_at_least(x["severity"], threshold) for x in findings) else 0

if __name__ == "__main__":
    sys.exit(main())
