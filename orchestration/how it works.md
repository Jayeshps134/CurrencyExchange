Here's how it all fits together in practice:
     
  The Two Execution Models

  Model A: LLM-Driven (you paste SYSTEM_PROMPT.md)

  You paste orchestration/SYSTEM_PROMPT.md into an LLM's system prompt (Claude, GPT, etc.), then give it a user request like:

  ▎ "Investigate USD/INR over 500 days. COB 2026-06-14. Reported 92 stale days, longest streak 24, current streak 2. Exception type: 
  ▎ stale."

  The LLM follows SYSTEM_PROMPT.md step-by-step:

  Phase 0: Collects inputs → validates them
  Phase 1: Calls get_fx_history("USD", "INR", ...) for both sources (in parallel)
           → validates output against frankfurter_output.json schema
  Phase 2: Calls calculate_staleness(), calculate_tailness(), plot_combined(), research_currency()
           → all in parallel, validates each output
  Phase 3: Compares reported vs computed → runs verdict engine
  Phase 4: Optionally calls llm_investigate() for commentary
  Phase 5: Calls build_markdown() → saves report

  Each Python function is a tool call the LLM dispatches. The contracts are validation checkpoints — "did my tool return what I expected?"

  Pros: Flexible, the LLM can adapt to edge cases naturally.
  Cons: LLM needs tool access to all Python modules; token consumption for the planning overhead.

  ---
  Model B: Framework-Driven (any executor reads workflow.json)
  
  A lightweight Python script (or LangChain DAG, or Airflow pipeline, or Makefile) reads workflow.json and walks the DAG deterministically:

  import json

  with open("orchestration/workflow.json") as f:
      dag = json.load(f)

  for phase in dag["phases"]:
      for node_id in phase["nodes"]:
          node = next(n for n in dag["nodes"] if n["id"] == node_id)

          # 1. Check condition — does this node activate?
          if node.get("condition"):
              if not condition_met(node["condition"], context):
                  continue

          # 2. Gather inputs from upstream nodes
          inputs = gather_inputs(node["inputs"], context)

          # 3. Run the function
          try:
              result = dispatch(node["function"], inputs)
          except Exception as e:
              result = handle_error(node["error_strategy"], e)

          # 4. Validate against the contract
          validate_schema(result, node["outputs"]["schema"])

          # 5. Store in context for downstream nodes
          context[node_id] = result

  No LLM needed for execution — it's a pure deterministic pipeline. The LLM only gets involved in Phase 4 (optional commentary) or for
  interpreting results.

  Pros: Fast, deterministic, cheap. Zero LLM token cost for the pipeline.
  Cons: Less flexible — can't adapt to unexpected API responses the way an LLM can.

  ---
  Model C: Hybrid (recommended)
  
  The best of both: a lightweight executor walks workflow.json deterministically for Phases 0–3 and 5 (the mechanical parts), then hands
  off to an LLM for just Phase 4 commentary:

  Phase 0-3:   Python executor → deterministic, fast, validated
               ↓
  Phase 4:     LLM (guided by SYSTEM_PROMPT.md section 4)
               → "Here's the data, charts, and verdict — give me your interpretation."
               ↓
  Phase 5:     Python executor → assembles final report

  This way:
  - The compute-heavy parts (API calls, statistics, matrix math) run fast in Python
  - The decision logic (verdict scoring, thresholds) is deterministic and testable
  - The LLM only does what it's good at — interpreting results, explaining nuance, spotting patterns in charts

  ---
  What You Have Now
  
  The orchestration layer gives you the blueprint to implement any of these models:

  ┌────────────────────────┬───────────────────────────────────────────────────────────────┐
  │          File          │                       Role in execution                       │
  ├────────────────────────┼───────────────────────────────────────────────────────────────┤
  │ SYSTEM_PROMPT.md       │ What you give the LLM to make it understand the pipeline      │
  ├────────────────────────┼───────────────────────────────────────────────────────────────┤
  │ workflow.json          │ What a deterministic executor reads to know the DAG structure │
  ├────────────────────────┼───────────────────────────────────────────────────────────────┤
  │ workflow.md            │ What a human reads to understand what happens                 │
  ├────────────────────────┼───────────────────────────────────────────────────────────────┤
  │ contracts/*.json       │ What both LLM and executor use to validate data shapes        │
  ├────────────────────────┼───────────────────────────────────────────────────────────────┤
  │ provider_interfaces.md │ How to add new data sources, LLMs, or search backends         │
  └────────────────────────┴───────────────────────────────────────────────────────────────┘

  To use Model A: Paste SYSTEM_PROMPT.md as your system prompt → done.

  To use Model B: Write a ~100-line Python script that reads workflow.json and dispatches to the existing modules.

  To use Model C: Write the same ~100-line Python script but add an LLM call in Phase 4 using SYSTEM_PROMPT.md section 4 as that call's
  system prompt.

  Want me to build the lightweight Python executor (Model B/C) that reads workflow.json and runs the pipeline?