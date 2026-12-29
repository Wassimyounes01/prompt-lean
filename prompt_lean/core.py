"""Pure functions. No file access or remote tokenizer downloads."""
import re


def _name(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}", value):
        raise ValueError("expected a short identifier")
    return value


def _names(values):
    if not isinstance(values, list):
        raise ValueError("expected a list of identifiers")
    ids = [_name(value) for value in values]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate identifier")
    return set(ids)


def _integer(value):
    if type(value) is not int or value < 0:
        raise ValueError("expected a nonnegative integer")
    return value


def _bytes(text):
    return len(text.encode("utf-8"))


def build(spec, *, count=None):
    """Keep the required closure and choose whole optional blocks in priority order.

    The counter runs on the entire candidate text including delimiters.
    """
    if not isinstance(spec, dict) or set(spec) != {"budget", "blocks", "required", "optional"}:
        raise ValueError("expected budget, blocks, required and optional")
    limit = _integer(spec["budget"])
    if not limit or not isinstance(spec["blocks"], list) or len(spec["blocks"]) > 512:
        raise ValueError("provide a positive budget and at most 512 blocks")
    if count is not None and not callable(count):
        raise ValueError("count must be callable")
    size = _bytes if count is None else count
    blocks = {}
    parents = {}
    for block in spec["blocks"]:
        if not isinstance(block, dict) or set(block) - {"id", "text", "needs"}:
            raise ValueError("invalid block")
        key = _name(block.get("id"))
        text = block.get("text")
        if key in blocks or not isinstance(text, str) or not text.strip():
            raise ValueError("duplicate block or missing text")
        text.encode("utf-8")
        blocks[key] = text
        parents[key] = _names(block.get("needs", []))
    required, optional = _names(spec["required"]), _names(spec["optional"])
    if not required or required & optional or (required | optional) - blocks.keys():
        raise ValueError("need known, disjoint optional and required IDs with at least one required")
    # Requiring an older block keeps assembly order stable and excludes cycles.
    prior = set()
    closure = {}
    for key in blocks:
        if parents[key] - prior:
            raise ValueError(f"{key} needs an unknown or later block")
        closure[key] = {key}.union(*(closure[p] for p in parents[key]))
        prior.add(key)

    def render(keys):
        text = "\n\n".join(value for k, value in blocks.items() if k in keys)
        return text, _integer(size(text))

    keep = set().union(*(closure[k] for k in required))
    result, used = render(keep)
    if used > limit:
        raise ValueError(f"required content costs {used}, budget is {limit}")
    for key in spec["optional"]:
        if key in keep:
            continue
        trial = keep | closure[key]
        proposed, cost = render(trial)
        if cost <= limit:
            keep, result, used = trial, proposed, cost
    _, full = render(blocks)
    return {"prompt": result, "units": "utf8_bytes" if count is None else "custom",
            "full": full, "used": used, "saved": full - used, "budget": limit,
            "included": [key for key in blocks if key in keep],
            "omitted": {key: "budget" if key in optional else "not requested"
                        for key in blocks if key not in keep}}


def compare(pairs):
    """A savings claim needs fewer input tokens and no missing or regressed cases."""
    if not isinstance(pairs, list) or not pairs:
        raise ValueError("provide at least one scored pair")
    totals = [0, 0]
    passes = [0, 0]
    lost, gained, seen = [], [], set()
    for row in pairs:
        if not isinstance(row, dict) or set(row) != {"id", "before", "after"}:
            raise ValueError("each pair needs id, before and after")
        key = _name(row["id"])
        if key in seen:
            raise ValueError("duplicate case")
        seen.add(key)
        outcome = []
        for i, field in enumerate(("before", "after")):
            arm = row[field]
            if not isinstance(arm, dict) or set(arm) != {"passed", "tokens"}:
                raise ValueError("each result needs passed and tokens")
            if type(arm["passed"]) is not bool or _integer(arm["tokens"]) == 0:
                raise ValueError("supply a boolean and positive input token count")
            totals[i] += arm["tokens"]
            passes[i] += int(arm["passed"])
            outcome.append(arm["passed"])
        if outcome == [True, False]:
            lost.append(key)
        elif outcome == [False, True]:
            gained.append(key)
    return {"cases": len(seen), "tokens_before": totals[0], "tokens_after": totals[1],
            "tokens_saved": totals[0] - totals[1], "passed_before": passes[0],
            "passed_after": passes[1], "lost": lost, "gained": gained,
            "accepted": not lost and passes[1] > 0 and totals[1] < totals[0]}
