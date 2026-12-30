# VSL motion events and draft SignWriting Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give each local take a traceable draft SignWriting sequence, use motion events to narrow recognition, and explain both directions in the offline report.

**Architecture:** Derive contiguous events from shoulder-normalised hands. Export approximate Formal SignWriting (FSW) and timing separately from numeric event envelopes. Use an optimistic alignment on those envelopes to eliminate impossible matches; retain detailed pose for the final decision, including directional verbs.

**Tech Stack:** Python/NumPy, FastAPI, Angular, Chromium and the fork's pinned Sutton fonts.

**Spec:** [Local transcription constraints](../../research/vsl-webcam-signwriting.md) and the agreed hybrid flow above. User chose inline implementation and delegated technical choices and validation.

## Global Constraints

Keep the existing checkout, local data and unpublished branch. No network runtime or new video downloads. Preserve 44-point input, one word / sentence, confidence masks, drop-out rejection, multiple readings, protected references, and D0140 holdout. A motion event is not a gloss; FSW is an unreviewed 2D approximation. Never store camera input. Keep the user's slide deletions.

## Review Focus

- Missing and lowered hands must not become invented signs or movements across gaps.
- Excluded or changed recordings and sentence-only examples must not leak into word search.
- Pruning must preserve close alternatives, repeats, partial tracking and rejection.
- Camera teardown and late results must clear the worker and draft together.
- The offline report and notes must distinguish demonstrations from linguistic validation and omit exact benchmarks.

### Task 1: Event encoder and recording inventory

**Files:** `vsl/events.py`, `vsl/motion.py`, `vsl/__main__.py`, `tests/test_events.py`.

**Interfaces:** `events.split(vector)` returns ordered start indices. `events.draft(vector, times)` returns `fsw` and `times` (seconds, one per emitted box). `motion.prepare(root)` atomically refreshes `signwriting.jsonl` as well as the existing word cache.

- [ ] Test `test_turn_and_occlusion` (opposite arrows, no arrow across a gap), stationary hand shape, scale and translation; test a real temporary store, exclusions and pose digest binding.
- [ ] Run `.venv/bin/python -m unittest tests.test_events` expecting missing encoder.
- [ ] Implement event splitting, two-hand projection, FSW and timestamped sidecar for every checked take including non-word samples. Record explicit exceptions.
- [ ] Run `.venv/bin/python -m vsl prepare-motion`, compare the set of ids/digests, parse all boxes with Sutton core. Expect every valid local recording accounted for.
- [ ] Verify `.venv/bin/python -m unittest tests.test_events tests.test_motion` passes; graph check and commit locally.

### Task 2: Hybrid recognition and replay

**Files:** `vsl/events.py`, `vsl/motion.py`, `vsl/sentence.py`, `vsl/api.py`, `local-ui/src/camera.{ts,html}`, `local-ui/src/translate.scss`, `local-ui/angular.json`, `tests/test_events.py`, `tests/check_sentence.py`, `tests/reverse.cjs`.

**Interfaces:** Use the same `events.split` on search grids. `events.draft` supplies `signwriting` on both API responses. Build search envelopes from digest-checked references at startup.

- [ ] Test admissible pruning vs dense costs, retained ambiguous sequences, `response.json()['signwriting']['fsw']` even without a match, and browser replay/cleanup.
- [ ] Run the event tests and `node tests/reverse.cjs` with Playwright, expecting the new fields to be absent.
- [ ] Implement compact wrist and finger envelopes, ordered event alignment, and exact residual scoring. Show a collapsible, local draft in the result pane.
- [ ] Measure against the baseline using identical local streams. Run `.venv/bin/python -m tests.check_sentence` expecting all concatenations, no isolated splits, correct directional controls. Rebuild Docker and run `node tests/reverse.cjs` including MP4 and simulated camera.
- [ ] Run `.venv/bin/python -m unittest discover -b` expecting green; graph check and commit locally.

### Task 3: Project report and reproducibility

**Files:** `docs/vsl-slides.html`, `tests/slides.cjs`, `README.md`, `DOCKER.md`, `docs/research/vsl-events.md`.

**Interfaces:** Describe the real inventory, API, event projection and measured limits from tasks 1–2.

- [ ] Test for the SignWriting flow, absence of benchmark details including notes, and offline layout. Run `node tests/slides.cjs` expecting missing content.
- [ ] Update both directions, diagrams, example, limits and sources. Put precise measurements and reproduction steps in research notes.
- [ ] Run `node tests/slides.cjs` with PDF output; verify six sizes and one page per slide. Graph check and commit locally.
- [ ] Independent review of the change; address findings with regression tests and archive local evidence by commit.
