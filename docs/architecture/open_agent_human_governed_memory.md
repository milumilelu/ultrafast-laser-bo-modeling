# Open Agent and human-governed process memory

## Product boundary

The product is an open-ended intelligent machining assistant. The Main LLM owns semantic interpretation, clarification and next-action selection. Skills are optional guidance. Tools provide facts and enforce only action-specific schemas, equipment limits, authorization and persistence invariants.

There is no universal `TaskReadinessGate` and no mandatory RAG → BO pipeline. A request may be answered directly, clarified, researched, planned, recommended, recorded or iterated according to the current context. BO is used only when suitable reviewed samples and an optimizable parameter space exist.

## Authority model

| Information | Canonical authority | Agent use before review | Promotion |
|---|---|---|---|
| User task facts | Working Context plus conversation trace | Task reasoning | User correction |
| Experiment result | Process result/experiment record | Result analysis with stated completeness | Human validation |
| BO candidate | `bo_training_sample_candidate` | Review only | Explicit approval materializes `bo_training_sample` |
| Experience statement | `knowledge_candidate` plus review task | Review only | Explicit knowledge-review action |
| RAG document/chunk | Search projection with source metadata | Evidence according to its reviewed level | Never authoritative merely because it was indexed |
| Formal rule | `validated_rule` | Recommendation constraint when active and applicable | Separate expert-governed rule process |

The LLM may recommend a decision, but cannot approve its own knowledge or silently raise evidence authority. Every promoted object retains the source result, recommendation/run linkage, reviewer and time.

## Runtime capability flow

```mermaid
flowchart LR
  U["User / expert"] <--> A["Main LLM"]
  A --> M["retrieve_process_memory"]
  A --> R["search_knowledge"]
  A --> P["recommend_process_parameters"]
  A --> E["record_process_result"]
  M --> C["Canonical structured memory"]
  R --> X["RAG projection"]
  P --> V["Versioned trial recommendation"]
  E --> F["Canonical result record"]
  F --> B["BO sample candidate"]
  F --> K["Knowledge candidate"]
  B --> H["Human review"]
  K --> H
  H -->|approve BO| D["BO training sample"]
  H -->|approved knowledge level| X
  H -->|separate expert process| Q["Validated rule"]
```

This diagram is a capability map, not a required order. The LLM can revisit any relevant capability after user feedback.

## Action-specific invariants

- Retrieval is read-only and returns each memory class separately with source references.
- Parameter recommendation accepts an Agent-selected evidence strategy (`auto`, single-source or ordered fallback); failure of one optional source does not erase a usable result from another source.
- Numerical recommendation requires an evidence-bearing BO or reviewed-RAG result and is stored as `ready_for_trial`, never as a formal process by implication.
- Result recording preserves raw values and separately stores normalized numeric values; missing fields remain missing.
- BO eligibility requires traceable run/execution/recommendation links, measurements, parameters, quality/validation evidence and equipment-bound checks.
- Passing eligibility creates only `eligible_pending_approval`. A named human approval is required before a BO training row exists.
- Operator notes and defects create pending knowledge candidates and review tasks. They are not automatically indexed or converted to formal rules.

## Interfaces

- Agent tools: `retrieve_process_memory`, `search_knowledge`, `recommend_process_parameters`, `record_process_result`.
- BO review queue: `GET /api/v1/process-recommendations/bo-candidates/review-queue`.
- BO approval: `POST /api/v1/process-recommendations/bo-candidates/{candidate_id}/approve` with `approved_by`.
- Knowledge review uses the existing `/knowledge/review/tasks` endpoints and explicit actions.

## Current limitations

- The repository does not control a machine and cannot verify that a user-submitted result came from physical execution; provenance fields and human validation are therefore mandatory for trusted reuse.
- Approval adds a governed sample to the BO dataset. Model retraining, evaluation and activation remain separate lifecycle steps.
- Result-derived knowledge can enter the review queue, but automatic promotion to `validated_rule` is intentionally not implemented.
- Current governance is single-user/expert identity recording, not multi-user RBAC or cryptographic identity verification.
