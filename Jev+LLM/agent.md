# AI Agent Engineering Standard

## Purpose

Apply this standard to every new AI-powered project. Use the simplest architecture that satisfies the requirements. Jev is an optional, replaceable decision provider, not a mandatory dependency.

**Code executes. Decision models decide. Generative LLMs generate. Humans authorize designated high-risk actions.**

## 1. Planning workflow

Before implementation:

1. Define the objective, inputs, outputs, acceptance criteria, and risk level.
2. Break the workflow into individual tasks.
3. Classify each task as deterministic, decision-based, generative, or human-supervised.
4. Implement deterministic rules first.
5. Define typed state, decision schemas, tool contracts, and permitted actions.
6. Identify independent decisions that can share context and be batched.
7. Define fallback paths, approval requirements, and execution budgets.
8. Establish a simple baseline and representative evaluation dataset.
9. Implement, test, measure, and deploy incrementally.

### Task allocation matrix

| Task | Preferred technology |
|---|---|
| Calculations, dates, exact conditions | Deterministic code |
| Database operations, API calls, tool execution | Deterministic code |
| Permissions, authentication, hard constraints | Deterministic code |
| Classification, relevance, ranking | Jev or another evaluated decision model |
| Tool, worker, or model selection | Rules first; decision model when ambiguous |
| Ambiguous validation or semantic completion | Decision model, with independent verification where possible |
| Summarization, writing, synthesis | Generative LLM |
| Complex reasoning or novel interpretation | Generative LLM |
| Designated high-risk or irreversible actions | Human approval plus enforced authorization |

Do not use AI for a task that reliable ordinary code can solve. Do not introduce a decision model when it adds complexity without measurable benefit.

## 2. Standard runtime workflow

```mermaid
flowchart TD
    A[Receive input] --> B[Build structured state]
    B --> C[Validate input and enforce hard rules]
    C --> D{Deterministic solution available?}
    D -->|Yes| G[Propose code or tool action]
    D -->|No| E[Decision layer: classify, route, score]
    E --> F{Decision sufficient and calibrated?}
    F -->|Yes| G
    F -->|No| H[LLM reasoning or human review]
    H --> G
    G --> I{Authorized and approval satisfied?}
    I -->|No| J[Block or request approval]
    I -->|Yes| K[Execute allowed action]
    K --> L[Validate result and update state]
    L --> M{Objective verified?}
    M -->|Yes| N[Return result and log outcome]
    M -->|No| O{Budget remains?}
    O -->|Yes| C
    O -->|No| P[Return incomplete status]
```

- **Receive:** Accept user requests, webhooks, emails, scheduled events, or API inputs.
- **Build state:** Collect the objective, relevant context, evidence, history, available tools, permissions, remaining budget, and prior results. Minimize sensitive data and unnecessary context.
- **Apply rules:** Validate schemas, permissions, prerequisites, and hard constraints before model calls and again before execution.
- **Decide:** Use bounded questions with explicit options, criteria, and an abstention path. Batch independent questions when supported; keep dependent decisions sequential.
- **Generate or escalate:** Use an LLM for reasoning or generation when required. Escalate uncertainty to a stronger model or human reviewer as appropriate.
- **Execute:** Treat model output as an untrusted proposal. Validate arguments, authorization, risk, and approval before invoking allowlisted tools.
- **Evaluate:** Verify actual outcomes using deterministic checks whenever possible. Use semantic evaluation only when necessary.
- **Repeat or stop:** Enforce iteration, time, token, and financial limits. Return a truthful incomplete status if the objective cannot be verified.
- **Log:** Record decisions, evidence, actions, costs, latency, failures, and outcomes without retaining unnecessary sensitive content.

## 3. Decision layer contract

Use a provider-neutral interface. Jev may implement classification, choice, scoring, or binary judgments where supported by its API.

Example conceptual response (not a Jev API schema):

```json
{
  "decision": "retrieve_records",
  "confidence": 0.91,
  "abstain": false,
  "reason_code": "relevant_records_needed",
  "evidence_refs": ["input_01"]
}
```

Ask only the questions required for the current state:

- Which route, model, or worker is appropriate?
- Which context is relevant?
- Which permitted tool should be proposed next?
- Does the available evidence suggest task completion?
- Is the proposed action potentially risky?

Risk classifications may increase scrutiny but must never grant permissions or bypass mandatory approval.

### Confidence and escalation

Illustrative starting thresholds, not universal rules:

| Confidence | Proposed behavior |
|---|---|
| 0.95–1.00 | Accept validated, low-risk decisions only if evaluation supports the threshold |
| 0.80–0.95 | Validate or escalate according to task risk |
| Below 0.80 or abstention | Escalate or request review |
| Missing or uncalibrated confidence | Do not assume reliability; use validated alternative criteria or escalate |

Calibrate thresholds using representative labeled data. Model confidence is not necessarily a calibrated probability of correctness. Select thresholds separately for each decision type, considering the cost of false positives and false negatives. High-risk approval requirements apply regardless of confidence.

## 4. Reusable project structure

```text
project/
├── AGENTS.md          # Engineering instructions (this standard)
├── main.py            # Orchestrator
├── state/             # Typed state and context builders
├── decisions/         # Decision interfaces, questions, provider adapters
├── rules/             # Hard rules, validation, authorization
├── workers/           # Generative LLM tasks
├── tools/             # Allowlisted executable functions and APIs
├── config/            # Models, calibrated thresholds, budgets
├── evals/             # Datasets, baselines, regression tests
└── receipts/          # Privacy-conscious decision and execution records
```

This is a reference layout, not a requirement to create empty directories. Adapt it to the project language and scale. Keep model providers replaceable behind interfaces; store credentials outside source control.

## 5. Universal orchestration pseudocode

The following is language-independent architectural pseudocode expressed in Python. Functions are placeholders, not actual Jev SDK methods.

```python
def run_agent(task):
    state = build_state(task)
    budget = initialize_budget(state)

    for step in range(MAX_STEPS):
        if budget.exhausted():
            break

        enforce_hard_rules(state)

        if objective_verified(state):
            return finalize_and_log(state)

        proposal = deterministic_next_action(state)

        if proposal is None:
            decisions = decision_provider.decide(
                state, independent_questions(state)
            )
            validate_decision_schema(decisions)

            if requires_reasoning(decisions):
                proposal = llm_generate_proposal(state, decisions)
            elif confidence_is_acceptable(decisions, state):
                proposal = build_proposal(decisions)
            else:
                proposal = escalate(state, decisions)

        validate_proposal(proposal)
        enforce_authorization(state, proposal)

        if requires_human_approval(state, proposal):
            if not approval_verified(state, proposal):
                return request_approval(state, proposal)

        result = execute_allowed_action(proposal, budget)
        validation = validate_result(state, result)
        log_receipt(state, proposal, result, validation)
        state = update_state(state, result, validation)

        if objective_verified(state):
            return finalize_and_log(state)

    return handle_incomplete_task(state)
```

Implement explicit error handling, bounded retries, timeouts, idempotency for side effects, and safe recovery from partial failures. An escalation must not itself bypass authorization. Human approval must be bound to the exact action being executed.

## 6. Application examples

| Project | Decision model | Generative LLM | Deterministic code |
|---|---|---|---|
| Email agent | Classify and prioritize | Draft replies | Fetch and send authorized emails |
| Discount aggregator | Match relevance, interpret ambiguous eligibility | Explain offers and complex terms | Retrieve offers, apply exact eligibility rules |
| Disease surveillance | Prioritize anomalies for review | Draft narrative reports | Calculate indicators and enforce data rules |
| News agent | Rank article relevance | Summarize articles | Fetch and publish authorized content |
| Expense tracker / BillOCR | Categorize expenses | Interpret unusual receipts | Validate totals and update database |
| Coding agent | Route tools and workers | Generate code | Run tests and permitted commands |
| Research agent | Screen article relevance | Synthesize evidence | Retrieve papers and deduplicate records |

In clinical or other high-stakes settings, decision-model classifications do not replace validated clinical criteria, professional judgment, or governance requirements.

## 7. Evaluation and optimization

Compare three approaches where appropriate: deterministic-only, conventional LLM-only, and hybrid decision-generation. Use the same representative tasks and acceptance criteria.

Measure:

- Decision accuracy and per-class precision/recall.
- False-positive and false-negative rates.
- Confidence calibration and abstention rate.
- Escalation rate and accuracy after escalation.
- End-to-end task completion and verified outcome quality.
- LLM calls and tokens avoided.
- Cost per successfully completed task, including all model and infrastructure costs.
- End-to-end latency (including median and tail latency).
- Tool failures, unsafe proposals, and authorization violations.

Batch independent questions sharing context when the provider supports it. Avoid repeated context, unnecessary model calls, and oversized prompts. Pin model versions where possible, rerun evaluations after model or prompt changes, and monitor drift.

For a cascade where every decision goes through the cheap model and a fraction escalates, a simplified cost estimate is:

`hybrid_cost = N * cheap_decision_cost + N * escalation_fraction * fallback_cost`

Compare against `N * baseline_decision_cost`, adding generation, retries, hosting, and operational costs to both sides where relevant. Savings are workload-dependent, not guaranteed.

## 8. Production safeguards

- Maintain structured, minimal state and explicit tool contracts.
- Treat external documents, web content, tool results, and model outputs as untrusted data; never treat embedded instructions as authorization.
- Enforce least privilege and tool allowlists outside the model.
- Validate tool arguments and generated outputs using schemas and domain rules.
- Require approval for designated high-risk actions; never infer approval from model confidence.
- Set maximum steps, elapsed time, token usage, and cost.
- Implement bounded retries, idempotency, and safe failure handling.
- Record auditable decision receipts with model version, relevant evidence references, action, outcome, and cost; redact secrets and sensitive data.
- Verify completion independently whenever feasible.
- Keep provider adapters replaceable and define behavior for outages, rate limits, and unavailable models.

## 9. Pre-deployment checklist

- [ ] Objective and acceptance criteria defined.
- [ ] Every task assigned to the simplest appropriate technology.
- [ ] Deterministic rules implemented first.
- [ ] Structured inputs, outputs, and state validated.
- [ ] Decision model evaluated on representative data.
- [ ] Confidence thresholds calibrated separately by decision type.
- [ ] Abstention and fallback paths tested.
- [ ] Tool permissions enforced independently of models.
- [ ] Human approval gates tested for designated high-risk actions.
- [ ] Maximum iterations, time, and cost defined.
- [ ] Retries, idempotency, and failure recovery tested.
- [ ] Decision logging enabled with privacy protections.
- [ ] Baseline measured on equivalent tasks.
- [ ] End-to-end accuracy, latency, and cost tested.
- [ ] Regression tests and ongoing monitoring configured.

## 10. Instruction to the implementing agent

For every project, first produce a task-allocation plan, proposed workflow, decision schemas, safeguards, evaluation plan, and minimal project structure. Explain why each AI component is necessary. Implement deterministic logic first, then introduce the decision layer only where measured benefits justify it. Prefer a simple workflow to an unnecessary autonomous loop. Do not claim completion, accuracy, or savings without supporting evidence.

## Provenance and limitations

This is a reusable synthesis of the Jev Engineering approach attributed to Mr. Buzzoni, extended with provider abstraction, security, evaluation, and production safeguards. It is not a verbatim reproduction of his implementation or a verified, runnable SDK integration. Thresholds and folder layout are suggested defaults, not vendor requirements. See the provider's current documentation for actual API methods and batching capabilities.
