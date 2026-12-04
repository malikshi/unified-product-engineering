> **Module:** `product/product-craft` | **Base dir:** `modules/product/product-craft/`
> **Trigger:** Turning vague UX/product feelings ('make it smoother', 'feels clunky', 'polish this', 'better UX') into verifiable behavioral acceptance criteria with numeric thresholds, running a friction log or paper-cuts pass, checking complete state coverage, motion/latency craft, microcopy, or UI-leaking system guarantees.
> **Path rule:** `<skill dir>` = `modules/product/product-craft/` (resolve local `references/...` here); `<skill-root>` = package root (`scripts/`, `agents/`, `workflows/`). Self-references to `SKILL.md` mean this `MODULE.md`.

# Product Craft — 65 Verifiable Words for Better Products

**Precision over vibes.** An agent cannot reliably verify "make it smoother" or "make it easier to use". It *can* implement and verify **perceived latency (< 100ms)**, **optimistic UI with rollback**, **CLS < 0.1**, **frequency-gated ease-out motion**, **undo over confirm (5s)**, and **complete state coverage**—because every term names an observable behavior you can test.

Adapted from [`sorrycc/product-words`](https://github.com/sorrycc/product-words) (Copyright © `sorrycc`, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) — see `LICENSES/CC-BY-4.0.txt`, `modules/product/product-craft/LICENSE`, and `THIRD_PARTY_NOTICES.md`) and blended into `unified-product-engineering`'s single-harness sub-agents. Modifications: restructured into an on-demand module with sub-agent routing, brief-rewrite discipline, and operational templates (`friction-and-papercuts.md`); provided as-is without endorsement by `sorrycc`.

## Core Discipline

1. **Pick 3–5 words before briefing or building.** Translate any vague feeling into **term + behavior + numeric threshold + acceptance proof** inside the `Task Brief` (`workflows/handoff-contract.md`).
2. **Never dump all 65 words into one prompt.** More words dilute focus. Every word included must map to something `test-verifier` or `independent-reviewer` can check.
3. **Every word needs a threshold or proof:**
   - Primary-source thresholds: **100ms** (instant perceived feedback), **400ms** (Doherty threshold), **1s / 10s** (response limits), **CLS < 0.1** (layout stability).
   - Product-tuned examples: **5s** undo window, **150ms** search debounce / hover cap, **< 60s** time to value, **32px** pro-density row height, **5 attempts / 1s–30s** capped exponential backoff with full jitter.
4. **Combine with `ui-design` for screens:** `modules/app-stack/ui-design/MODULE.md` owns visual tokens, typography, and component kits; `product-craft` owns behavioral feel, motion physics, state completeness, microcopy, product judgment, and UI-leaking system resilience.

## Top 10 Highest-Leverage Words

When polishing any product surface, check these ten first:

1. **perceived latency** — visible response within 100ms on every interaction.
2. **optimistic UI** — render expected result immediately; roll back with clear toast on error.
3. **layout shift (CLS)** — state swaps, hovers, and media loads move zero elements (`CLS < 0.1`).
4. **frequency-gated motion** — 100+/day actions (shortcuts, command palette, tab switches) get zero animation; hover ≤ 150ms.
5. **progressive disclosure** — show top frequent options first; tuck advanced controls one level down.
6. **affordance / signifier** — every interactive target signals clickability unambiguously.
7. **undo over confirm** — execute reversible deletes immediately with a 5s Undo toast; reserve confirmation dialogs for irreversible actions.
8. **complete state coverage** — design and verify all 7 states (`empty`, `loading`, `partial`, `error`, `no permission`, `offline`, `expired`).
9. **pit of success** — the zero-config default path is the right, safe path.
10. **time to value / aha moment** — count steps from first open to first real success and cut friction relentlessly.

## Group-to-Sub-Agent Routing

Open `references/vocabulary.md` for the full 65-word table (meaning, ready-to-use prompt, and primary source):

| Group | Terms | Primary Owner | Companion Module |
|---|---|---|---|
| **1. Responsiveness & Perceived Speed** (8) | perceived latency, 0.1/1/10s limits, Doherty threshold, optimistic UI, skeleton screen, stale-while-revalidate, prefetch on intent, animate the result | `app-builder`, `test-verifier` | `ui-design`, `static-audit` |
| **2. Motion** (7) | frequency-gated motion, ease-out vs ease-in, interruptible animation, spatial continuity / transform-origin, rubber-banding, reduced motion, hitstop / juice | `app-builder` | `ui-design` |
| **3. Information & Navigation** (10) | progressive disclosure, information scent, affordance / signifier, recognition over recall, Hick's law, Fitts's law, Jakob's law, mental model, empty state, keyboard-first / command palette | `app-builder`, `product-strategist` | `ui-design`, `propose` |
| **4. Error Tolerance & Trust** (8) | undo over confirm, poka-yoke, error prevention / recovery, complete state coverage, graceful degradation, idempotency, autosave / no lost work, local-first | `app-builder`, `test-verifier` | `test-harness`, `saas-authorization` |
| **5. Visual Consistency & Stability** (8) | layout shift (CLS), stable identity, visual hierarchy, design tokens, optical alignment, concentric radius, tabular numerals, information density | `app-builder` | `ui-design` |
| **6. Copy** (5) | microcopy, verb-first labels, one verb per action, let the layout explain, front-loading | `work-editor`, `app-builder` | `work-humanizer`, `ui-design` |
| **7. Product Judgment** (11) | job to be done, time to value / aha moment, pit of success, sensible defaults, escape hatch, low floor/high ceiling, paper cuts, friction log, Kano model (delighter), peak-end rule, dogfooding | `product-strategist`, `product-coordinator` | `propose`, `value-proposition`, `app-lifecycle` |
| **8. System Words That Leak Into UI** (8) | race condition / last-write-wins, debounce / throttle, tail latency (p99), cold start, backpressure, eventual consistency, backoff with jitter, feature flag | `app-builder`, `security-perf-auditor`, `test-verifier` | `code-review`, `static-audit`, `test-harness` |

## Example Brief Rewrite (Vibes → Verifiable Spec)

**Before:** *"The session list feels clunky. Make it smoother."*

**After (paste into `Task Brief` → Behavioral Acceptance Criteria):**
1. **perceived latency + stale-while-revalidate:** clicking a session highlights and switches within 100ms; cached content renders immediately while refreshing silently.
2. **stable identity + CLS < 0.1:** titles keep constant position/length across in-progress and done; status icons reserve a fixed width slot.
3. **frequency-gated motion:** zero animation on session switching; only newly inserted items fade in over 150ms with `ease-out` (`prefers-reduced-motion` respected).
4. **undo over confirm:** deleting a session executes immediately with a 5-second Undo toast.
5. **complete state coverage:** render `empty`, `loading`, `error`, and `offline` states side-by-side on a review specimen page.
6. **keyboard-first:** `↑`/`↓` select, `Enter` opens, `⌘⌫` deletes, with shortcuts discoverable on hover/palette.

## How You Can Tell It Worked

Every UI or product brief names 3–5 concrete terms with numeric thresholds instead of vague adjectives; `app-builder` implements measurable behavior; `test-verifier` proves state coverage and resilience; and friction logs or paper-cut passes turn vague complaints into closed issues.

## Files

| File | Holds | Read when |
|---|---|---|
| `references/vocabulary.md` | Full 65-word catalog (57 product words + 8 UI-leaking system words) with definitions, prompts, and primary sources | translating a request into behavioral acceptance criteria or auditing craft |
| `references/friction-and-papercuts.md` | Friction log template, 20-paper-cuts pass checklist, and 7-state specimen matrix | walking a user journey before release or running a polish pass |
