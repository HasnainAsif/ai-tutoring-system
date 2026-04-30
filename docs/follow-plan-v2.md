# AI Tutoring System — V2 Build Checklist (async resource agent)

Refactors resource sourcing from `Send()` fan-out (N parallel graph nodes) to a single async node using `asyncio.gather`. Same concurrency, simpler graph.

All steps in `follow-plan-v1.md` remain valid. Only the files listed here change.

---

## STEP 1 — tools/tavily_search.py: add async_search

- [ ] **1.1** Add `async_search(query: str) -> list[dict]` using `asyncio.to_thread(search, query)`
  - Wraps the existing synchronous `search()` — no duplicate logic
  - Mock path (`USE_TAVILY=False`) still works — `asyncio.to_thread` handles it transparently

- [ ] **1.2** Verify: `await async_search("Logarithms")` returns list of dicts with `title` and `url`

---

## STEP 2 — agents/resource_agent.py: rewrite to async single node

- [ ] **2.1** Change signature: `async def resource_agent_node(state: TutoringState) -> dict`
  - Reads `state["sequenced_topics"]` (full list, not single topic)
  - Reads `state["ptb_class"]` and `state["subject"]`

- [ ] **2.2** For each topic run 2 async searches concurrently:
  ```python
  async def fetch(topic):
      r1, r2 = await asyncio.gather(
          async_search(f"Khan Academy {topic['topic']} class {ptb_class} free"),
          async_search(f"ilmkidunya {subject} class {ptb_class} {topic['topic']} notes"),
      )
      ...
  ```

- [ ] **2.3** Gather across all topics: `await asyncio.gather(*[fetch(t) for t in topics])`
  - Reuse existing `_classify_source` helper for URL classification
  - Cap at 3 resources per topic (same as v1)

- [ ] **2.4** Return `{"sourced_resources": all_resources, "reasoning_trace": [...]}`

- [ ] **2.5** Verify: running the node with STUDENT_1 state returns resources for all 5 topics

---

## STEP 3 — graph/state.py: remove operator.add reducer

- [ ] **3.1** Change `sourced_resources` field:
  - From: `Annotated[List[SourcedResource], operator.add]`
  - To: `list[SourcedResource]`
  - Remove `import operator` if unused elsewhere

---

## STEP 4 — graph/edges.py: remove fan_out_to_resource_agents

- [ ] **4.1** Delete `fan_out_to_resource_agents` function
  - Keep `check_curriculum_error` and `should_resequence` unchanged
  - Remove `from langgraph.types import Send` import

---

## STEP 5 — graph/graph_builder.py: replace conditional edge with simple edge

- [ ] **5.1** Remove import: `fan_out_to_resource_agents`
- [ ] **5.2** Replace:
  ```python
  # remove:
  builder.add_conditional_edges("sequencing_node", fan_out_to_resource_agents)
  # add:
  builder.add_edge("sequencing_node", "resource_agent_node")
  ```

---

## STEP 6 — tests/walkthrough.ipynb: update cells

- [ ] **6.1** Step 9 cell — update to pass full state with `sequenced_topics` list and call via `asyncio.run()`:
  ```python
  import asyncio
  result = asyncio.run(resource_agent_node({
      "sequenced_topics": seq_result["sequenced_topics"],
      "ptb_class": 9,
      "subject": "mathematics",
  }))
  ```

- [ ] **6.2** Step 10 cell — remove manual resource-agent loop, replace with:
  ```python
  import asyncio
  res = asyncio.run(resource_agent_node(plan_state))
  plan_state["sourced_resources"] = res["sourced_resources"]
  ```

- [ ] **6.3** Step 12 diagram — update Mermaid to show single async resource node

---

## STEP 7 — README.md: update pipeline diagram

- [ ] **7.1** Replace 3-parallel-agent section + merge node with single async node:
  ```
  seq -->|"asyncio.gather — concurrent"| res["ResourceAgent\nasync — all topics"]
  res --> plan[...]
  ```

---

## STEP 8 — Verification

- [ ] **8.1** Run walkthrough.ipynb Steps 9 and 10 — confirm resources returned for all topics
- [ ] **8.2** Run Step 13 full graph invocation — confirm `sourced_resources` populated
- [ ] **8.3** Run full UI flow with STUDENT_1 — plan generates end-to-end
- [ ] **8.4** Confirm graph diagram no longer shows conditional edge from `sequencing_node`
