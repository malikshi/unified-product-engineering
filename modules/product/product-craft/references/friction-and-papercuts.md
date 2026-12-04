# Friction Log, Paper-Cuts Pass, & Complete State Matrix

Use these three templates during `Pipeline A` (pre-launch walkthrough), `Pipeline B` (feature polish), or `Pipeline D` (`ship-check` craft pass).

---

## 1. New-User Friction Log (`friction log` + `time to value` + `dogfooding`)

Walk the primary journey from cold start as a first-time user. Measure elapsed seconds and step count to the first aha moment.

| Step # | Action / Screen | Expected | Actual | Friction (Low / Med / High) | Product Word & Fix |
|---:|---|---|---|---|---|
| 1 | Cold open / landing | Instant paint (< 1s), 1 primary CTA | | | `cold start` / `Hick's law` |
| 2 | Sign-up / onboarding | Zero-config sensible default | | | `sensible defaults` / `pit of success` |
| 3 | First core action | Visible feedback < 100ms, result < 400ms | | | `perceived latency` / `Doherty threshold` |
| 4 | Error / undo path | Reversible with 5s Undo, clear recovery | | | `undo over confirm` / `error recovery` |
| 5 | First success (aha) | Reached in < 60s; memorable completion | | | `time to value` / `peak-end rule` |

---

## 2. Complete State Coverage Specimen Matrix (`complete state coverage`)

Before shipping any new view or data-backed component, render all 7 states (via fixture route, Storybook/specimen page, or automated visual assertions) and verify zero layout shift (`CLS < 0.1`) across state transitions:

| State | Required Behavior | Verified? |
|---|---|---|
| `empty` | Explains what belongs here + offers a concrete verb-first primary CTA (`empty state`) | [ ] |
| `loading` | Content-shaped `skeleton screen` matching exact final geometry (no jump on swap) | [ ] |
| `partial` | Streaming/paginated/incomplete items render cleanly with `backpressure` & `tabular numerals` | [ ] |
| `error` | Front-loaded outcome (`Failed to...`), plain-language cause, next action, retry (`error recovery`) | [ ] |
| `no permission` | Explains who can access or how to request access without leaking tenant data (`saas-authorization`) | [ ] |
| `offline` | `graceful degradation` — read/drafts survive, unavailable actions disabled with clear reason | [ ] |
| `expired` | Preserves unsaved input (`autosave / no lost work`) across session re-auth | [ ] |

---

## 3. Paper-Cuts Polish Pass (`paper cuts`)

When a product works functionally but feels rough, list **10–20 tiny flaws**, each fixable in under an hour, group by surface, and fix them in one focused `app-builder` batch followed by a single fresh `independent-reviewer` round:

- **Visual stability:** `CLS < 0.1`, fixed icon slots (`stable identity`), `concentric radius` (`outer = inner + padding`), `optical alignment` on icon buttons, `tabular-nums` on counters/tables/timers, zero hardcoded non-token values (`design tokens`).
- **Motion hygiene:** ban `ease-in` globally (use `cubic-bezier(0.23, 1, 0.32, 1)`), remove animations from 100+/day actions (`frequency-gated motion`), ensure `interruptible animation`, verify `prefers-reduced-motion`.
- **Copy hygiene:** `verb-first labels` (no vague `OK`/`Yes`), `one verb per action` glossary (`Remove` vs `Delete` vs `Archive`), cut redundant helper text (`let the layout explain`), `front-loading` on all toasts/errors.
- **System-leak hygiene:** discard stale async responses (`race condition / last-write-wins`), `debounce` search (150ms), `throttle` scroll to rAF, `idempotency` on double-click submit/pay, capped exponential `backoff with jitter` on transient retries.
