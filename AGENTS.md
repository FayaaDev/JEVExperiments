# JEV Experiments

Run commands from the relevant experiment directory. There is no root build or test runner. `RightPlan/` is a Jev API pilot design (`jev-pilot-plan.md`), not a runnable app or a workflow for the local Jev-AR classifier.

## JevTickets

- `uv run --locked tickets --help` checks the installed entry point without loading the model. `uv run --locked tickets` uses the local `raw.xlsx`, the exact active-sheet header `نص الرسالة`, and `ticket-routing.json`; it picks the next unused output name. Actual inference needs `/Volumes/WD/LLMs/jevar` or `--model /path/to/jevar`.
- Change the classification question or labels in the workflow JSON. Runtime dependencies are declared in both `pyproject.toml` (the `tickets` entry point) and the inline script header (direct invocation).
- Run `uv run --no-project --with openpyxl python -m unittest test_classify_with_jevar.py -v` for fast verification. To run one case, use `test_classify_with_jevar.ClassifierTests.<method>` in place of the filename. Tests use a fake router and temporary workbooks; they do not verify model inference.
- For workbook output, use the implementation and `JevTickets/JEVAR-WORKFLOWS.md` over older notes in `JevTickets/AGENTS.md`: results use two workbook columns, and review flags appear in terminal progress and summary counts.

## GroupStudy

- `uv run classify_interactions.py` runs local Jev-AR on `interaction-raw.xlsx`. `uv run apply_usefulness_review.py` then consumes its output plus three `usefulness-review-*.json` files tied to the original Excel row numbers.
- `GroupStudy.py` is a separate CSV workflow that sends message text to the configured provider. Its `.env` values can override existing environment variables.

Workbooks, message exports, and review data are local inputs, not repository fixtures. Use synthetic examples for verification; `.gitignore` matches filenames and cannot detect private content in other files.
