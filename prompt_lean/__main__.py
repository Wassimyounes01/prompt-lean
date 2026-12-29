"""Budget whole prompt sections and compare scored runs."""
import argparse
import json
import sys
from pathlib import Path

from . import build, compare


def demo():
    return {"budget": 206,
            "blocks": [
                {"id": "rules", "text": "Read the supplied data only. Preserve all amounts and units."},
                {"id": "task", "text": "Find the total for the two items. Report a numeric answer."},
                {"id": "ledger", "text": "Rows use item, quantity, price in cents."},
                {"id": "rows", "text": "Pen, 2, 125\nPad, 1, 300", "needs": ["ledger"]},
                {"id": "example", "text": "Example response for a different order with three items at 100 cents each is 300."},
                {"id": "translation", "text": "When translating, keep the original currency and use the requested locale."}],
            "required": ["rules", "task", "rows"], "optional": ["example"]}


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("build", "compare", "demo"):
        cmd = sub.add_parser(name)
        if name != "demo":
            cmd.add_argument("source", help="UTF-8 JSON file or - for stdin")
        if name != "compare":
            cmd.add_argument("--text", action="store_true", help="emit only selected text")
    args = parser.parse_args()
    try:
        data = demo() if args.command == "demo" else json.loads(
            (sys.stdin.buffer.read() if args.source == "-" else Path(args.source).read_bytes())
            .decode("utf-8-sig"), object_pairs_hook=_unique)
        result = compare(data) if args.command == "compare" else build(data)
        if getattr(args, "text", False):
            sys.stdout.buffer.write(result["prompt"].encode("utf-8"))
        else:
            print(json.dumps(result, indent=2))
        return int(not result.get("accepted", True))
    except (ValueError, OSError, RecursionError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    sys.exit(main())
