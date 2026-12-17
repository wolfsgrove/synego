# Synego

A local-first personal AI assistant designed to run on personal hardware (mobile/edge and desktop GPUs) with optional escalation to higher-tier or cloud compute.

> **Status:** Early development. The gated Gemma 4 E4B retrofit notebook is included in this repository; runtime components and additional tooling are being added via pull requests.

## Overview

Synego centers on an on-device companion core (**Syne**, the default alter) that keeps everyday assistance fast, private, and under user control while knowing when to hand off heavier tasks to a stronger tier.

### Core Concepts

- **Spheres:** Privacy and trust boundaries (`personal`, `work`, `health`, `guest`) that isolate context and prevent cross-sphere data leakage. Restricted Sphere facts are never exposed outside their boundary or sent during external escalation.
- **Facets:** Domain- or topic-scoped slices of knowledge within a Sphere (such as `daily_ops`, `preferences`, `engineering`, or `comms`) used to keep memory lookups and updates focused.
- **Compute Budgeting ("Bet") & Tiered Escalation:** Adaptive on-device reasoning that matches effort to task difficulty:
  - **Short solve (`short_solve`):** Brief reasoning (`<80` thought tokens) for quick everyday requests.
  - **Hero call (`hero_call`):** Deeper local reasoning (`<400` thought tokens) for hard-but-solvable multi-constraint problems.
  - **Nice fold & escalate (`nice_fold_escalate`):** Early exit (`<60` thought tokens) with a privacy-sanitized handoff via `Escalate_to_tier2` when a task exceeds mobile capacity.
- **Structured Local Memory Tools:** Native tool calling for bitemporal local memory (`Retrieve_memory`, `Add_memory`, `Update_memory`) scoped by Sphere and Facet, alongside `Escalate_to_tier2` for advisory or delegated Tier 2 handoffs.

## On-Device Retrofit Pipeline (Gemma 4 E4B)

The initial model pipeline ([`notebooks/synego_gemma4_retrofit_gated.ipynb`](notebooks/synego_gemma4_retrofit_gated.ipynb)) retrofits **`gemma-4-E4B-it`** into the on-device **Syne** core using Unsloth, Hugging Face `transformers`, and TRL, with paired statistical gating and automatic rollback:

1. **Synthetic Data & Public OOD Canaries:** Generates checkpointed SFT (1,200), RL (480), and core evaluation (80) datasets using a local `gemma-4-26B-A4B-it` teacher (or optionally `gemma-4-31b-it` via the Gemini API), paired with a 50-item public anti-forgetting canary set (25 `openai/gsm8k` + 25 pure-Python-verifiable `google/IFEval`).
2. **Stage 1 — Behavioral SFT LoRA + Gate 1:** Trains a LoRA adapter (`r=16`, `lora_alpha=32`) on Gemma 4 thought-channel and tool-call formatting, then evaluates against the untouched baseline.
3. **Stage 2 — GRPO RL + Gate 2 (Anti-Laziness Gate):** Runs Group Relative Policy Optimization with rewards for tool/format accuracy, Bet compute budgeting, and strict Spheres privacy (automatically skipped if Stage 1 fails Gate 1).
4. **Paired Evaluation & Automatic Rollback:** Every checkpoint is evaluated deterministically (`temperature=0`) on the same 130-item suite using exact McNemar's tests, 4-cell flip matrices, and 2,000-resample paired bootstrap 95% confidence intervals. Only the highest-ranking checkpoint that clears all privacy, anti-forgetting, and anti-laziness gates is exported (`stage2_grpo` → fallback to `stage1_sft` → fallback to untouched base `gemma-4-E4B-it`).
5. **Deployment Artifacts:** Exports standalone LoRA weights, a merged `Q4_0` GGUF build (targeting local runtimes such as `llama.cpp` with `--spec-type draft-mtp -c 8192`), and a `synego_manifest.json` deployment manifest.

## Development Workflow & AI Tooling

I develop and maintain Synego using **Google Gemini** and **Google Antigravity**:

- **Google Gemini** is used for architecture exploration, design iteration, research synthesis, and optionally synthetic dataset generation.
- **Google Antigravity** is used as an agentic development environment for writing code, documentation, and managing repository workflows.

All changes to `main` are reviewed and squash-merged via pull requests using [Conventional Commits](https://www.conventionalcommits.org/), with automated semantic versioning and changelogs managed by [Release Please](https://github.com/googleapis/release-please).

To enable local commit message validation after cloning:

```bash
git config core.hooksPath .githooks
```

## License

This project is licensed under the [Universal Permissive License v1.0 (UPL-1.0)](LICENSE).
