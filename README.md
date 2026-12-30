# Prompt Lean

**Fit a prompt to a budget without cutting required instructions.** Choose whole sections, see why each omission happened, then check measured token savings against the same scored tasks.

[Quick start](#quick-start) · [Build a prompt](#build-a-prompt) · [Custom counters](#custom-counters) · [Compare runs](#compare-runs)

## Can you shorten the prompt without losing a rule?

An assistant reads prices stored as cents. Remove the sentence that explains the units and `400` could mean 400 dollars instead of 4. Mark the unit rule and price rows as required, then let an optional style note drop when space runs out. The sample fits in **168 bytes**.

- **Fit a small input window** — Keep the task and required facts together. Read the omitted-section list before offering more space to optional examples.
- **Check a cost-saving change** — Compare recorded token counts and test results case by case. A new success cannot hide a previously correct answer that now fails.

> [!TIP]
> Try `python -m prompt_lean build examples/prompt.json` with [the sample order](examples/prompt.json). Lower the budget and see which sections remain.

The default budget is in bytes. Use a suitable token counter or recorded usage to estimate model costs.

## Keep the subtitle limit when trimming a translation request

A chat rewrite might shorten a translation brief by dropping the line-length rule. The result reads well but overflows the video frame.

**Worked example** — Use two required text blocks, `Translate to French.` and `Max 32 characters per line.` Give the prompt a 49-byte budget and make an example sentence optional. With a blank line between the required blocks they occupy exactly **49 bytes**. The optional example should drop. Lower the budget to 48 and the build should fail.

**What you gain** — Check the omitted list and count the characters in an actual translated subtitle. This separates prompt selection from whether the model followed it.

**When to keep it simple** — Keep a short fixed template when everything fits. UTF-8 bytes and model tokens are different measurements.

[Compare related tools](../../../genesis-suite/blob/codex/initial-release/TOOLS.md) · [Test against your current workflow](../../../genesis-suite/blob/codex/initial-release/WORKFLOWS.md)

## Quick start

Use **Python 3.10+** from the checkout. The package runs offline with the standard library.

```sh
python -m prompt_lean build examples/prompt.json
```

The [sample order](examples/prompt.json) has a **175-byte budget**. The request needs the price rows and the line explaining that values are in cents. The introductory note is optional.

| Full prompt | Selected prompt | Omitted | Preserved |
| --- | --- | --- | --- |
| 231 bytes | **168 bytes** | Style note, 63 bytes | Currency rule, task, units and prices |

Use `--text` to get only the prompt, ready for the next step in your workflow.

```sh
python -m prompt_lean build examples/prompt.json --text
```

```text
Do not infer missing quantities. Preserve the original currency.

Return the total including fees and list any missing fields.

Values are in cents.

Price 400. Fee 15.
```

For another example, run `python -m prompt_lean demo`. Install the `prompt-lean` command with `python -m pip install .` in a virtual environment.

## Build a prompt

Start with [the example plan](examples/prompt.json). Use a file path or pass `-` to read UTF-8 JSON from standard input.

| Field | How selection works |
| --- | --- |
| `blocks` | Give each section a unique `id` and literal `text`. Use `needs` to reference earlier sections. Shared dependencies appear once. |
| `required` | Include every instruction that must survive. The build fails if the required blocks and their dependencies exceed the budget. |
| `optional` | List IDs in priority order. If a block and its dependencies do not fit, the builder still tries the next block. |
| `budget` | Set the maximum cost of the assembled text, including the blank lines between sections. |

Selection is **greedy**. The final prompt follows the original block order. The JSON report lists included blocks and marks omitted ones as `budget` or `not requested`. It compares the selection with all declared blocks.

**Make important rules explicit.** The builder trusts the plan, preserves the supplied text and never contacts a model. It cannot infer which constraints matter or whether the remaining text still answers the task.

## Custom counters

The default counter measures **UTF-8 bytes**. A model can split the same text into a different number of tokens. To enforce a token budget in Python, pass a local tokenizer’s count function. The callback receives the entire candidate, including separators.

This working example uses a simple word counter.

```python
import json
from pathlib import Path
from prompt_lean import build

spec = json.loads(Path("examples/prompt.json").read_text(encoding="utf-8"))
spec["budget"] = 32
result = build(spec, count=lambda text: len(text.split()))
print(result["used"], result["included"])
```

Reserve space separately for message framing, tool definitions and output.

## Compare runs

**Did a smaller prompt lose a correct answer?** Give `compare` one unique ID per case and paired `before` and `after` results. Each needs a positive input token count and a boolean pass value.

```sh
python -m prompt_lean compare examples/scores.json
```

The [invented score fixture](examples/scores.json) goes from **320 to 202 input tokens** and from one passing case to two. The report names the gained case, `refund`. These counts come from the supplied records.

A comparison passes only if total input tokens fall, at least one case passes afterward and **no previously passing case fails**. A new success cannot cancel a regression. Hold the model, tokenizer, tasks and grading rules constant. Verify coverage against your own test manifest because the comparison cannot detect a case missing from both runs.

The CLI returns `0` for success, `1` for a rejected comparison and `2` for invalid input. Run `python -m unittest discover -s tests` for the offline tests.
