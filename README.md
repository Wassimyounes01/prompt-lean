# Prompt Lean

Build a prompt from reusable sections and keep a record of every omission. A second command checks measured input tokens against the same scored tasks before and after a prompt change.

## Try a small order

Python 3.10 or later is enough. Run from the checkout or install with `python -m pip install .` for the `prompt-lean` command.

```sh
python -m prompt_lean demo
python -m prompt_lean build examples/prompt.json
python -m prompt_lean build examples/prompt.json --text
python -m prompt_lean compare examples/scores.json
```

The [order example](examples/prompt.json) has a 175-byte budget. Its five sections would take 231 bytes. The selected prompt takes 168 bytes. It keeps the currency rule and the units that the price rows depend on. The optional style note does not fit.

## Define the contract

- Declare each block once with an `id` and literal `text`. Use `needs` to point to earlier blocks. Shared dependencies appear only once.
- Put every instruction that must survive in `required`. The build fails if these blocks and their dependencies exceed the budget.
- List `optional` IDs in priority order. The builder tries each whole group with its dependencies. If one is too large, the next one still gets a chance. The result follows the original block order, with a blank line between blocks.
- The JSON report compares the selection with all declared blocks. Use `--text` for the exact prompt bytes. Use `-` as the input path for JSON on standard input.

The default budget counts UTF-8 bytes. Byte savings and model token savings can differ. To use a local tokenizer, pass a callable that counts the entire string, including separators.

```python
import json
from pathlib import Path
from prompt_lean import build

spec = json.loads(Path("examples/prompt.json").read_text(encoding="utf-8"))
# Word-count demonstration. Replace the counter with your tokenizer for token limits.
spec["budget"] = 32
result = build(spec, count=lambda text: len(text.split()))
print(result["used"], result["included"])
```

Reserve space separately for model-specific message framing, tool definitions and output. Selection is greedy. The package does not rewrite instructions, inspect their meaning or contact a model. Treat the plan as trusted input and keep required constraints explicit.

## Check the answers too

[The score fixture](examples/scores.json) contains invented cases. Supply one unique ID per test and two results, each with a positive input token count and a boolean pass. Use the same tokenizer, tasks, grading rules and model for both runs. A saved token count comes from the supplied observations.

The comparison accepts a lower total only when the new run has a passing case and no previously passing case fails. The report names both gained and lost cases. Verify coverage against your own test manifest. The tool cannot detect a case omitted from both runs.

Exit codes are 0 for success, 1 for a rejected comparison and 2 for invalid input. Run `python -m unittest discover -s tests` for the offline tests.
