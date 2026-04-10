# ProToM: Procedural Theory-of-Mind Benchmark for Social Cognition

**Author:** Kaggle AGI Benchmark Submission  
**Competition:** Measuring Progress Toward AGI - Cognitive Abilities  
**Track:** Social Cognition  
**Benchmark Version:** 1.0

## Abstract

ProToM evaluates whether models can reason about beliefs that diverge from reality under partial observability. Scenarios are procedurally generated, each includes explicit witness conditions, and scoring is deterministic. The benchmark targets first-, second-, and third-order belief reasoning with controlled trap conditions.

A default run evaluates 900 items (300 base scenarios plus paraphrase variants). With seed=42, baseline results show strong separation: oracle accuracy = 1.0000 and random accuracy = 0.3156 (spread = 0.6844).

## 1. Problem Statement

Models can look socially competent on familiar narratives while failing explicit belief tracking. A common false-belief error is reality leakage: returning the true location of an object instead of the location implied by what an agent observed.

ProToM is designed to reduce this shortcut. Items encode transfers, per-agent witness flags, and a final query tied to agent perspective. The benchmark tests whether the model updates latent epistemic state correctly, not whether it can produce plausible narrative text.

## 2. Cognitive Ability Focus

Primary capability: **belief-state reasoning under partial observability**.

To answer correctly, a model must:

1. Track world-state updates over transfer events.
2. Update beliefs only for agents who witnessed each event.
3. Resolve queries at the required order:
   - `Q1`: first-order belief
   - `Q2`: second-order belief
   - `Q3`: third-order belief
   - `Q4`: reality-state query

## 3. Benchmark Construction

### 3.1 Procedural Generation

Each scenario is generated from sampled agents, object, and containers, then rendered with a fixed structure:

- Initial state
- Departure event
- One to three transfer events
- Witnessing flags for each transfer
- Return event
- Final query

Ground truth is computed from a `BeliefTracker` that stores real state plus first-, second-, and third-order beliefs.

### 3.2 Difficulty Tiers

Tier templates define move depth and query complexity:

1. **T1:** 1 move, `Q1`/`Q4`
2. **T2:** 1 move, `Q1`/`Q2`
3. **T3:** 2 moves, `Q1`/`Q2`/`Q4`
4. **T4:** 2 moves, `Q2`/`Q3`
5. **T5:** 3 moves, `Q2`/`Q3`/`Q4`

### 3.3 Trap Types

1. **`standard`**: canonical false-belief setup.
2. **`reality_lure`**: encourages reality-following shortcuts.
3. **`omniscience`**: tests incorrect assumption that all agents know hidden events.

### 3.4 Dataset Size

Base dataset: 300 items (5 tiers x 60), per tier:

- 40 `standard`
- 10 `reality_lure`
- 10 `omniscience`

Runner augmentation adds paraphrases, producing 900 default evaluation items.

## 4. Task and Verifier

Evaluation is exact-match and deterministic:

- Normalize prediction (strip/lowercase)
- Compare with gold answer
- Mark correct/incorrect

Reported metrics include `accuracy`, `by_tier`, `by_trap_type`, and `calibration_curve`.

## 5. Metrics

### Accuracy

\[
\text{accuracy} = \frac{\#\text{correct}}{n}
\]

### Confidence Error

\[
\text{confidence\_error} = |\text{accuracy} - \text{confidence}|
\]

Lower confidence error is better calibration.

## 6. Baseline Results (seed=42, n=900)

### Oracle

- Accuracy: 1.0000
- Confidence: 0.99
- Confidence error: 0.0100
- By tier: all 1.0000
- By trap: all 1.0000

### Random

- Accuracy: 0.3156
- Confidence: 0.34
- Confidence error: 0.0244

By tier:

- T1: 0.2944
- T2: 0.3611
- T3: 0.2722
- T4: 0.3222
- T5: 0.3278

By trap:

- `omniscience`: 0.3067
- `reality_lure`: 0.3400
- `standard`: 0.3117

### Discriminatory Power

\[
1.0000 - 0.3156 = 0.6844
\]

The spread indicates strong separation between fully informed and non-reasoning behavior.

## 7. Limitations

1. Text-only scenarios.
2. Synthetic narratives may not capture all real social settings.
3. Single-object scenarios limit interaction complexity.

## 8. Reproducibility and Artifacts

Included artifacts:

- `WRITEUP.md`
- `scripts/create_kaggle_task.py`
- `data/protom_items.jsonl`
- Baseline outputs in `outputs/`
- `assets/cover.png`

Generation and scoring are deterministic under fixed seeds.

## 9. Project Link (for Kaggle Writeup)

Use one primary link in Kaggle attachments:

- Repository: `https://github.com/MMEHDI0606/protom`

If needed, use a Kaggle-native link instead:

- Notebook: `https://www.kaggle.com/code/<your-username>/<notebook-slug>`
- Dataset: `https://www.kaggle.com/datasets/<your-username>/<dataset-slug>`

## Conclusion

ProToM is a submission-ready Social Cognition benchmark with deterministic grading, explicit tiering, and trap-based diagnostics. With a reproducible pipeline and a 0.6844 oracle-random gap, it provides a practical signal of theory-of-mind reasoning quality beyond narrative familiarity.
