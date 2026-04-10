# Claude Project DNA

## Mission Context
This workspace is focused on one initiative:
1. **Kaggle AGI Cognitive Abilities Hackathon**: build a high-quality Kaggle Benchmark that isolates one cognitive faculty and reveals model behavior beyond memorization.

Primary objective:
- Produce one submission-ready benchmark + writeup for the competition "Measuring Progress Toward AGI - Cognitive Abilities".

Competition anchors:
- Start Date: 2026-03-17
- Final Submission Deadline: 2026-04-16 23:59 UTC
- Must include: Kaggle Writeup + attached Kaggle Benchmark link
- Recommended writeup cap: 1,500 words

## Architecture Directives
- Keep benchmark development spec-first: capability definition -> dataset design -> task implementation -> benchmark assembly -> evaluation.
- Isolate one primary domain and one primary cognitive capability per submission to maximize signal quality.
- Ensure every task has unambiguous, verifiable outputs and robust answer checking.
- Design for discriminatory power (avoid all-0% or all-100% outcomes).

## Core Runtime Layers
- `capability_spec`: precise definition of the isolated cognitive faculty and failure modes.
- `dataset`: source data curation or synthesis with provenance and schema.
- `task_impl`: Kaggle Benchmarks task code, prompt design, and verifier logic.
- `benchmark_pack`: composition of tasks into benchmark with metadata and scoring.
- `analysis_writeup`: result interpretation, insights, and final Kaggle writeup assets.

## Execution Discipline
- Read active plans from `.planning/` before implementation.
- Sync task progression with `ccpm` commands during execution (or record explicit blocker if `ccpm` is unavailable on PATH).
- Reference `skills.md` before writing ad-hoc scripts.

## Submission Quality Gates
- Dataset quality (50%): defensible ground truth, low ambiguity, enough sample size.
- Writeup quality (20%): clear problem, construction details, technical details, and insights.
- Discriminatory power (15%): meaningful gradient between models.
- Community upvotes (15%): benchmark clarity and usefulness.
- Keep all authored tasks original and maintain citation hygiene in writeup.

## Decision Record
- Any architectural change must be appended to this file under a timestamped heading.

### 2026-03-20
- Re-scoped repository mission from prior retail CV initiatives to Kaggle AGI benchmark development.
- Added benchmark-specific runtime layers and competition-aligned quality gates.
