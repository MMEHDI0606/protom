# Current Plan

## Active Context
- Project: Kaggle - Measuring Progress Toward AGI (Cognitive Abilities)
- Goal: Build and submit one high-quality benchmark + writeup before 2026-04-16 (23:59 UTC)
- Owner: hkals
- Updated: 2026-03-20

## In Progress
- [ ] Select primary track and narrow to one target capability in one domain
  - Outcome: One-sentence capability claim + measurable failure modes
  - Command/Action: Review competition brief and commit scope in .planning/competition-context.md
  - Status: In progress
- [ ] Design benchmark dataset and task schema
  - Outcome: Dataset columns, answer key format, and verifier criteria documented
  - Command/Action: Draft schema and QC checklist before code
  - Status: Not started
- [ ] Draft writeup skeleton aligned to judging rubric
  - Outcome: Pre-filled sections matching required template and 1,500-word cap
  - Command/Action: Create structured outline tied to benchmark implementation evidence
  - Status: Not started

## Blockers
- `ccpm` command is not available on PATH in this environment; fallback clone exists at .vendor/ccpm.
- `ccpm status` attempted on 2026-03-20 and failed with CommandNotFoundException.

## Next 3 Moves
1. Pick one track (Learning, Metacognition, Attention, Executive Functions, or Social Cognition) and freeze scope.
2. Define dataset provenance and build a no-ambiguity answer verification strategy.
3. Implement first minimal Kaggle task prototype and run a small discriminatory power smoke test.

## Done Today
- Synced and bootstrapped AI agent foundation into this repository.
- Parsed competition requirements and captured persistent project context.
- Attempted required ccpm status sync; documented blocker due missing executable.
- Implemented VelticBench package (`veltic/`) with generator, prompts, runner, scorer, and report modules.
- Added benchmark CLI (`run_benchmark.py`), package config (`pyproject.toml`), dataset/report docs (`README.md`), and baseline stub (`data/human_baselines.json`).
- Added and passed generator test coverage plus full suite validation (`17 passed`).
- Implemented ProToM package (`protom/`) with generator, paraphrase, prompts, runner, scorer, report, and exports.
- Repaired the root CLI after cross-benchmark merge drift and unified support for `veltic`, `confab`, and `protom` in `run_benchmark.py`.
- Updated packaging metadata and consolidated README coverage for all benchmark packages.
- Added ProToM tests plus a root CLI smoke test and re-ran the full suite successfully (`18 passed`).
- Installed matplotlib in the active environment for artifact generation.
- Created submission cover image at `assets/cover.png`.
- Created Kaggle submission notebook at `tasks.ipynb` with VelticBench and ProtomBench task definitions.
- Updated `writeup.md` to a Learning-track writeup aligned to VelticBench + ProtomBench.
- Created ConfabDetect task pack at `kaggle_tasks.py` with 9 Kaggle Benchmark tasks (math/code/causal x easy/medium/hard).
- Created ConfabDetect Kaggle writeup at `WRITEUP.md` (metacognition-focused, rubric-aligned).
- Created ConfabDetect cover artifact at `cover.png`.
- Created ConfabDetect demo notebook at `confabdetect_benchmark.ipynb` and executed notebook validation cells.

## Status Sync Note
- `ccpm` remains unavailable on PATH in this environment, and no runnable fallback executable was found under `.vendor/ccpm`; progress was synced in this planning file as the explicit fallback.
