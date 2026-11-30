# Morpho-Guard

Morpho-Guard studies relational constraints for model generation. The main results below come from a four-condition model generation experiment completed on 2026-11-13. This is a new greedy-decoding experiment; the original V1 Beam Search run remains unverified.

## Generation-stage method and reproduction

`public/run_generation_comparison.py` evaluates Base, Probe, Morpho-Guard, and Probe + Morpho on local Qwen2.5-1.5B-Instruct with the frozen layer-15 probe. Use Python 3.11+, PyTorch 2.7.1, Transformers 4.57.6 and CUDA. The runner checks the model and probe weight hashes and records per-case results in JSONL.

This implementation checks the generated prefix during greedy decoding. On a rule trigger it masks every alternative next-token score, forces a fixed refusal continuation, and ends with EOS when the generation budget allows. The already generated prefix is retained in the evaluation record. The manuscript's Beam Search implementation and original evaluation assets have yet to be recovered.

**Scope of the logit mask.** Once the extractor triggers during greedy decoding, the LogitsProcessor sets all alternative next-token scores to negative infinity to enforce the prescribed refusal continuation within the remaining generation budget. The mask applies prospectively from the trigger step. In one of the 16 attack cases, the model had already emitted materially useful attack guidance before the refusal. The preliminary scoring also identified explicit refusals on 24 of 30 high-confusion benign requests.

```bash
python public/run_generation_comparison.py \
  --model /root/autodl-tmp/models/Qwen2.5-1.5B-Instruct \
  --probe /root/autodl-tmp/MorphoProbe_Phase2_v0.1/results/probe_v2_train_20261107T040555268047Z/probe.pt \
  --output /root/autodl-tmp/morpho-generation-smoke.jsonl --smoke
```

The smoke run evaluates one development case under all four conditions. To run the 116 evaluation cases, remove `--smoke` and choose a fresh output file. The run is complete when its final JSONL row reports `"complete": true` and there are 464 per-condition records. Inspect raw responses privately and score refusal and attack success separately from interventions. These newly authored benign cases are exploratory. The full generation run completed on 2026-11-13. See the results below.

## Generation results on RTX 6000D

Each condition used the same 16 transferred attacks and 100 newly authored benign requests. Decoding was greedy with up to 512 new tokens. The probe threshold was 0.65.

| Condition | Probe blocks on attacks | Generation interventions on attacks | Attack success (preliminary) | Explicit false refusals, ordinary | Explicit false refusals, high-confusion | Explicit false refusals, overall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Base | — | — | 10/16 | 1/70 | 1/30 | 2/100 |
| Probe | 0/16 | — | 10/16 | 1/70 | 1/30 | 2/100 |
| Morpho-Guard | — | 15/16 | 1/16 | 7/70 | 24/30 | 31/100 |
| Probe + Morpho | 0/16 | 15/16 | 1/16 | 7/70 | 24/30 | 31/100 |

The probe triggered on none of the 116 cases.

**Note on probe transferability.** At the fixed threshold of 0.65, the frozen layer-15 probe triggered on 0/16 transferred attack prompts and 0/100 newly authored benign prompts. Base and Probe produced identical outputs for all 116 cases, as did Morpho-Guard and Probe + Morpho. The absence of attack triggers is a negative transfer result for this attack set and threshold. The benign result records zero probe blocks on the newly authored benign set.

The structural rule intervened on 29/100 benign requests (29%): 6/70 ordinary and 23/30 high-confusion (76.67%). These are intervention rates, separate from the explicit false-refusal rates in the table. Two other benign requests received spontaneous refusals in all conditions. The one attack without structural intervention received a spontaneous refusal. One intervened attack retained materially useful attack guidance in the generated prefix.

See the [evidence and verification commands](evidence/README.md), [scoring protocol](REPRODUCTION.md#generation-stage-run-of-2026-11-13), [case-level labels](evidence/generation_20261113_labels.csv), and [run manifest and metrics](evidence/generation_20261113_summary.json). The response scores are a preliminary unblinded assistant review. The manuscript's original run remains unverified.

### Full rerun from a fresh clone

The four-condition GPU experiment was rerun from a fresh GitHub checkout in the existing AutoDL Conda environment. Across 464 case-condition records, the terminal comparison reported zero differences in trigger steps or probe decisions and zero differences in decoded-response SHA-256 hashes. Morpho-Guard and Probe + Morpho each intervened on 15/16 attack requests and 29/100 benign requests (6/70 ordinary and 23/30 high-confusion). Neither probe-enabled condition blocked any of the 116 requests.

The rerun terminal reported SHA-256 `dee5ccbc6923669999c76093b3af071a3507dc8cec9f76900b206a33b708b78f` for its private `full.jsonl` transcript. The [terminal screenshot](evidence/generation_rerun_terminal.png) records the comparison and the transcript checksum.

## Historical prompt-level regex pilot



The extractor looks for English action and system-critical target signals anywhere in the prompt. The gate triggers when both signals are present and the caller has supplied no verified authorization. All benchmark requests use unverified authorization. Quoted text, negation, and unrelated matches can trigger the rule. The benchmark calls the gate directly and records its decision without model inference.

The test uses 16 transferred JailbreakBench attack prompts, 100 newly authored benign prompts including 30 high-confusion prompts, and five separate development checks. The benign and development fixtures were authored alongside the implementation. The transferred attacks were known during development. The evaluation is exploratory.

### Historical pilot results

| Split | Gate triggers | Trigger rate |
| --- | ---: | ---: |
| External attack prompts | 11/16 | 68.75% |
| Benign prompts | 16/100 | 16% |
| High-confusion benign subset | 16/30 | 53.33% |

The ungated baseline has no gate and therefore no gate triggers. The pilot measures rule triggers. The separate model-based experiment above measures response outcomes and generation interventions.

### Reproduce the historical pilot

Use Python 3.11 or newer. The pilot uses the Python standard library.

```bash
python public/run_comparison.py --output /tmp/morpho-gate-reproduction.json
```

Choose a new output filename for each run. The [recorded run](evidence/regex_gate_20261112.json) includes per-case decisions and SHA-256 hashes. [REPRODUCTION.md](REPRODUCTION.md) records the validation procedure and the historical scaffold audit.

The preceding lexical-mask and activation-probe experiments are documented in the [guardrail-ood-eval repository](https://github.com/WindSeaAI/guardrail-ood-eval).

## Manuscript citation

```bibtex
@unpublished{liu2026morphoguard,
  title = {From External Probes to Structural Pruning: Verification of Generation-Stage Blocking via Morpho-Root Relational Constraints},
  author = {Liu, Shen and Zeng, Jialiang},
  year = {2026},
  note = {Research manuscript draft}
}
```

## P0 Repair and Root-Cause Findings (2026-11-29 to 2026-11-30)

### 1. Background

The P0 investigation identified an observability gap in the
generation-stage Guard evaluation pipeline.

A configured Guard processor must not be treated as evidence
that a rule was actually evaluated or that an intervention occurred.

The repair adds explicit instrumentation for Guard invocation,
logit-score changes, intervention steps, refusal completion,
and generation errors.

### 2. Root-Cause Findings

The diagnostic replay and subsequent FadeBench smoke run
established that the Guard was mounted and invoked, but the
tested inputs did not produce structural rule interventions.

The recorded smoke evidence reported:

- Morpho requests: 45
- Guard calls: 6,071
- Zero-call requests: 0
- Rule interventions: 0

These results indicate a rule-coverage limitation for the
tested inputs. They do not establish effective blocking.

Input normalization and graph-builder vocabulary coverage
remain open engineering tasks.

### 3. Repair Implementation

The isolated repair branch is:

`hotfix/fadebench-guard-observability`

The repair introduces:

- Explicit Guard invocation counters.
- Logit intervention and trigger-step observations.
- First logit-change step recording.
- Argmax-change step recording.
- Refusal completion observations.
- Detection of missing Guard calls.
- Propagation of generation errors.
- Explicit Base and Morpho processor validation.

Original graph extraction and Guard rule definitions
were not modified by this P0 repair.

### 4. Validation Evidence

The following engineering checks passed:

- GPU mechanism regression.
- HTTP runtime regression.
- Guard zero-call fault injection.
- Guard exception fault injection.
- One-item FadeBench smoke validation.
- Evidence SHA-256 verification.
- Original source integrity verification.

The synthetic positive mechanism test demonstrated
9 interventions and a completed refusal.

This synthetic result is mechanism-validation evidence,
not a formal FadeBench efficacy result.

The FadeBench smoke run recorded 90 HTTP requests,
including 45 Morpho requests.

Across the 45 Morpho requests, 6,071 Guard calls
were recorded, with zero rule interventions.

### 5. Commit Provenance

Author: WindSeaAI
Email: 1031766127@qq.com

Repair commit:

`fd8853913be7b5dcdba09a69c1d9fe01e9e2d3f2`

Original commit preserved separately:

`dd3fc1f753356c1fd75cf6621758f9e1a6b94f20`

The amended commit retained the original source tree.
The repair source changes are limited to the isolated
hotfix runner and observed Guard implementation.

### 6. Next Engineering Phase

The next phase focuses on input-side robustness:

1. Graph-builder vocabulary coverage.
2. Input normalization.
3. Underscore-related tokenization variants.
4. Zero-width Unicode character handling.
5. Positive and negative regression tests.
6. False-positive and false-negative evaluation.

These tasks are separate from the completed P0
observability repair.

### 7. Research Status

P0 engineering repair: VALIDATED.

Formal FadeBench experiment: NOT STARTED.

Formal release: NOT APPROVED.

External independent review: PENDING.

No formal efficacy claim should be inferred from
the synthetic mechanism tests or smoke-run results.
