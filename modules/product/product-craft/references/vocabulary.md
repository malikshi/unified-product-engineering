# Complete 65-Word Product Craft Vocabulary

> **Source:** [sorrycc/product-words](https://github.com/sorrycc/product-words) (commit `7d3944ae8c2fc717a07ec90779525fc0fddb47ef`) — Copyright © `sorrycc`, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (full text: `LICENSES/CC-BY-4.0.txt`). **Modifications:** extracted Sections 1–8 and source notes for single-harness module use; provided as-is without endorsement by `sorrycc`.
> Use alongside `MODULE.md`: pick 3–5 terms per brief and attach explicit thresholds and proof.

## 1. Responsiveness and perceived speed

| Term | Meaning | Ask the agent for | Source |
| --- | --- | --- | --- |
| perceived latency | How fast it feels, which is not the same as measured time | "Optimize perceived latency first: every click must produce a visible change within 100ms." | [MDN: Perceived performance](https://developer.mozilla.org/en-US/docs/Learn_web_development/Extensions/Performance/Perceived_performance) |
| response time limits (0.1 / 1 / 10s) | 0.1s feels instant; 1s keeps the flow of thought; 10s loses attention | "Assign feedback to every action by the 0.1/1/10s limits: instant, loading state, progress bar + cancel." | [NN/g](https://www.nngroup.com/articles/response-times-3-important-limits/) |
| Doherty threshold | Below 400ms, the rhythm of interaction is not broken | "Every step on the main path must take <400ms; if slower, show a result placeholder first." | [Laws of UX](https://lawsofux.com/doherty-threshold/) |
| optimistic UI | Show the expected result before the server confirms; roll back on failure | "Use optimistic updates for likes, renames and drag-and-drop; on failure, roll back and show the reason in a toast." | [Apollo](https://www.apollographql.com/docs/react/performance/optimistic-ui/) |
| skeleton screen | A placeholder shaped like the content, instead of a spinner | "Use a skeleton screen for the list's first paint, sized exactly like the real content so nothing jumps on swap." | [NN/g](https://www.nngroup.com/articles/skeleton-screens/) |
| stale-while-revalidate | Show cached data first, refresh in the background | "Show the last data immediately on open, refresh in the background, and swap in changes without flicker." | [RFC 5861](https://www.rfc-editor.org/rfc/rfc5861) |
| prefetch on intent | Prefetch on hover, focus or when in the viewport | "Prefetch the target page's data after a link has been hovered for 100ms." | Common practice (Next.js Link prefetch, instant.page) |
| animate the result, not the wait | Spend animation on the result, not on waiting | "Remove waiting animations; spend the motion budget on the moment the result appears." | [@Dingo0x](https://x.com/Dingo0x/status/2118739479032959122) (community term) |

## 2. Motion

| Term | Meaning | Ask the agent for | Source |
| --- | --- | --- | --- |
| frequency-gated motion | Animation intensity drops with frequency of use; anything used 100+ times a day gets none | "No animation on shortcuts or the command palette; hover transitions ≤150ms, opacity only." | [Emil Kowalski](https://github.com/emilkowalski/skills) |
| ease-out vs ease-in | Use ease-out (fast then slow) for enter and exit; ease-in feels sluggish | "Ban ease-in globally; use cubic-bezier(0.23,1,0.32,1) for enter and exit." | [Emil Kowalski](https://github.com/emilkowalski/skills) |
| interruptible animation | New input can interrupt an animation midway and redirect it smoothly | "Use transitions/springs for interactive states, not keyframes; rapid clicks must not queue up." | [Emil Kowalski](https://github.com/emilkowalski/skills) |
| spatial continuity / transform-origin | Where an element comes from and where it goes back to | "Popovers expand from their trigger button and shrink back into it on close." | [Emil Kowalski](https://github.com/emilkowalski/skills) |
| rubber-banding | Increasing resistance past a boundary, then a spring back | "Add rubber-band resistance when a list scrolls past its end or a drawer is dragged too far." | Apple HIG; Emil Kowalski's animation vocabulary |
| reduced motion | Respect the system "reduce motion" setting | "Under prefers-reduced-motion, replace translate/scale with fades." | [MDN](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion) |
| hitstop / juice | A brief freeze and amplified feedback at the moment of impact (borrowed from games) | "On task completion, add an 80ms micro-pause plus a checkmark animation; reserve it for rare celebrations." | [Sakurai's Famitsu column](http://www.sourcegaming.info/2015/11/11/thoughts-on-hitstop-sakurais-famitsu-column-vol-490-1/); "juice" is a community term |

## 3. Information and navigation

| Term | Meaning | Ask the agent for | Source |
| --- | --- | --- | --- |
| progressive disclosure | Show frequent options first; put advanced ones a level down | "Show only the 5 most-used settings; move the rest under Advanced." | [NN/g](https://www.nngroup.com/articles/progressive-disclosure/) |
| information scent | Labels let users predict what they will find | "Every nav label must predict what's behind it; no More / Misc." | [NN/g](https://www.nngroup.com/articles/information-scent/) |
| affordance / signifier | What an object can do / the cue that tells you so | "Every clickable element needs a signifier (cursor, hover, styling); users should never have to guess." | Don Norman, *The Design of Everyday Things* |
| recognition over recall | Let people recognize, don't make them remember | "The command palette shows recent items and shortcuts; never require remembering command names." | [NN/g](https://www.nngroup.com/articles/recognition-and-recall/) |
| Hick's law | More choices, slower decisions | "One primary action on the first screen, at most 3 secondary ones." | [Laws of UX](https://lawsofux.com/hicks-law/) |
| Fitts's law | Smaller, farther targets are harder to hit | "Make frequent buttons larger and closer to the pointer; keep destructive buttons away from the primary one." | [NN/g](https://www.nngroup.com/articles/fitts-law/) |
| Jakob's law | Users bring habits from other products | "Follow Linear / macOS conventions for shortcuts and table behavior; don't invent new ones." | [Laws of UX](https://lawsofux.com/jakobs-law/) |
| mental model | How users believe the system works | "List the mental models users are likely to hold, make the UI behave accordingly, and flag any mismatch." | [NN/g](https://www.nngroup.com/articles/mental-models/) |
| empty state | The screen when there is no data | "Every list's empty state explains what it is and offers a first-step button." | [NN/g](https://www.nngroup.com/articles/empty-state-interface-design/) |
| keyboard-first / command palette | Every action can be done from the keyboard | "Every action is reachable from ⌘K and shows its shortcut." | Common convention (Superhuman, Linear, Raycast) |

## 4. Error tolerance and trust

| Term | Meaning | Ask the agent for | Source |
| --- | --- | --- | --- |
| undo over confirm | Offer undo instead of "Are you sure?" | "Delete immediately with a 5-second Undo toast; only irreversible actions get a confirmation dialog." | [Aza Raskin, A List Apart](https://alistapart.com/article/neveruseawarning/) |
| poka-yoke | Mistake-proofing: make the error impossible | "Make invalid input impossible to select in the UI, instead of erroring after submit." | [Wikipedia](https://en.wikipedia.org/wiki/Poka-yoke) |
| error prevention / recovery | Two of Nielsen's 10 heuristics | "Error messages state the cause, the next step and a way to report it; never show error codes to regular users." | [NN/g](https://www.nngroup.com/articles/ten-usability-heuristics/) |
| complete state coverage | Every state of every component has been designed | "Render every state of the component (empty/loading/partial/error/no permission/offline/expired) side by side on one page." | [Jakub Krehel: `/state-machine`, `/break`](https://jakub.kr/skills) |
| graceful degradation | Core features keep working when a dependency fails | "When the AI service is down, editing and saving still work; only the AI button is disabled, with an explanation." | [MDN](https://developer.mozilla.org/en-US/docs/Glossary/Graceful_degradation) |
| idempotency | Doing the same operation twice gives the same result | "Repeated clicks on pay/submit and network retries never create duplicate records." | [Stripe](https://docs.stripe.com/api/idempotent_requests) |
| autosave / no lost work | User input is never lost | "Debounce-save drafts after every edit; restore them after a refresh or crash." | Common convention |
| local-first | Data lives locally first, works offline, syncs later | "Read and write work offline; sync and resolve conflicts once back online." | [Ink & Switch](https://www.inkandswitch.com/local-first/) |

## 5. Visual consistency and stability

| Term | Meaning | Ask the agent for | Source |
| --- | --- | --- | --- |
| layout shift (CLS) | Elements move when content loads or state changes | "State changes, hover and image loads must never move elements; CLS < 0.1." | [web.dev](https://web.dev/articles/cls) |
| stable identity | The same object looks the same across states | "Session titles keep the same length and position whether in progress or done; status icons occupy a fixed slot." | [Theo's T3 Code example](https://x.com/theo/status/2119695061550043291) (community term) |
| visual hierarchy | Size, weight and color set the reading order | "One visual focal point per screen; at most 4 font sizes." | [NN/g](https://www.nngroup.com/articles/visual-hierarchy-ux-definition/) |
| design tokens | Colors, spacing and radii as named variables | "All colors, spacing and radii go through tokens; any hardcoded value is a bug." | [W3C Design Tokens CG](https://www.designtokens.org/) |
| optical alignment | Center by eye, not by geometry | "Optically align icon buttons; shift the play triangle toward its tip." | [Jakub Krehel](https://jakub.kr/writing/details-that-make-interfaces-feel-better) |
| concentric radius | Outer radius = inner radius + padding | "Compute nested corner radii with the concentric formula (outer = inner + padding)." | [Jakub Krehel](https://jakub.kr/writing/details-that-make-interfaces-feel-better) |
| tabular numerals | Fixed-width digits that don't jump when numbers change | "Use tabular-nums for counters, tables and timers." | [MDN: font-variant-numeric](https://developer.mozilla.org/en-US/docs/Web/CSS/font-variant-numeric) |
| information density | Amount of information per unit of space | "Raise density for pro users: 32px row height, no cards nested in cards." | Community term |

## 6. Copy

| Term | Meaning | Ask the agent for | Source |
| --- | --- | --- | --- |
| microcopy | Short text in buttons, labels, errors and empty states | "Review all microcopy and cut redundant explanations." | Common term |
| verb-first labels | Buttons name the action, not "OK" | "Buttons use specific verbs: Delete project, not OK / Yes." | Apple HIG; NN/g |
| one verb per action | One name per action across the whole product | "Keep a glossary of what Remove / Delete / Archive each mean, and use exactly one term per action." | [Tw93](https://x.com/HiTw93/status/2118624034334326902) |
| let the layout explain | If the layout can say it, don't write it | "Remove taglines and helper text; if the page can't work without them, fix the layout, but keep aria-labels." | [@luinlee](https://x.com/luinlee/status/2113085361836744764) |
| front-loading | Put the key information first | "The first word of every notification and error is the outcome: Saved / Failed to…" | [NN/g](https://www.nngroup.com/articles/first-2-words-a-signal-for-scanning/) |

## 7. Product judgment

| Term | Meaning | Ask the agent for | Source |
| --- | --- | --- | --- |
| job to be done | The job users "hire" the product to do | "Write the feature's JTBD in one sentence first; cut any feature that doesn't have one." | Clayton Christensen, *Competing Against Luck* |
| time to value / aha moment | How fast a new user first gets value | "New users go from install to first success in < 60 seconds; count the steps." | Common growth term |
| pit of success | The default path is the right path | "Defaults are the recommended config; doing it wrong takes extra steps, doing it right takes none." | [Jeff Atwood](https://blog.codinghorror.com/falling-into-the-pit-of-success/) |
| sensible defaults | Works well without configuration | "Works with zero config; every setting must justify why the default isn't enough." | Common term |
| escape hatch | A way out of the abstraction for power users | "Power users can edit the raw JSON or do the same thing from the CLI." | Common term |
| low floor, high ceiling | Easy to start, no limit on what experts can do | "Beginners see a single input box; experts can do everything through shortcuts and config." | Seymour Papert; Mitchel Resnick |
| paper cuts | Flaws that are tiny alone and painful together | "List 20 paper cuts, each fixable in under an hour, and fix them all in one pass." | Ubuntu One Hundred Paper Cuts project |
| friction log | Walk through it yourself and record every point of friction | "Walk the main path as a new user and produce a friction log: step / expected / actual / friction level." | Attributed to Stripe's engineering culture |
| Kano model (delighter) | Must-be, performance and delighter requirements | "First make sure every must-have is met, then add one delighter." | [Wikipedia](https://en.wikipedia.org/wiki/Kano_model) |
| peak-end rule | An experience is judged by its peak and its end | "Spend the polish budget on the first-success moment and the task-complete screen." | [Laws of UX](https://lawsofux.com/peak-end-rule/) |
| dogfooding | The team uses the product every day | "Use every change in your own daily workflow for a day before merging it." | Common term |

## 8. System words that leak into the UI

Users can't see the architecture, but they see its consequences.

| Term | What users see | Ask the agent for |
| --- | --- | --- |
| race condition / last-write-wins | Rapid clicks end on a stale result | "Search only renders the response to the latest request; discard stale responses." |
| debounce / throttle | Laggy input or a storm of requests | "Debounce search by 150ms; throttle scroll listeners to once per frame." |
| tail latency (p99) | "Sometimes very slow" hurts more than "slow on average" | "Look at p99, not the average; list every endpoint whose p99 exceeds 1s." |
| cold start | The first launch is especially slow | "Cold start to interactive in < 1s; lazy-load anything not on the first screen." |
| backpressure | The UI floods when production outpaces consumption | "Throttle rendering while streaming; long output must not freeze scrolling." |
| eventual consistency | An edit reverts after refresh | "Guarantee read-your-writes after a write; local state wins over remote until synced." |
| backoff with jitter | After an outage, every client retries at once and knocks the service over again | "Retry only transient failures (network error, 429, 503) on idempotent requests, with capped exponential backoff and full jitter (base 1s, cap 30s); allow at most 5 attempts in total, counting the first. Show 'Reconnecting in Ns' with a Retry now button that skips the current wait but uses one of the 5 attempts; after the 5th failure, stop retrying, hide Retry now and show the error." |
| feature flag | A broken new feature stays broken for everyone until the next release | "Ship the new editor behind a flag that defaults off; switching it off at runtime restores the old behavior for every user without a deploy, and both paths have tests." |

## Example rewrite

**Before** (only a feeling):

> The session list feels clunky. Can you make it smoother?

**After** (rewritten with these words):

> Improve the session list:
>
> 1. **perceived latency**: clicking a session highlights and switches within 100ms; content uses stale-while-revalidate to show the cache first.
> 2. **stable identity + no layout shift**: titles don't truncate or move between in-progress and done; status icons have a fixed width.
> 3. **frequency-gated motion**: no animation when switching; only newly inserted sessions fade in over 150ms with ease-out.
> 4. **undo over confirm**: deleting a session happens immediately and can be undone for 5 seconds.
> 5. **complete state coverage**: render empty, loading, error and offline states on one page for review.
> 6. **keyboard-first**: ↑↓ to select, Enter to open, ⌘⌫ to delete, with shortcuts shown on hover.
>
> Acceptance: a before/after screenshot for each item.

```mermaid
flowchart LR
  A[A feeling<br/>smoother] --> B[Pick 3-5 words]
  B --> C[Each word = one behavior]
  C --> D[Add thresholds<br/>100ms / 400ms / CLS 0.1]
  D --> E[Add acceptance<br/>screenshots / state page / friction log]
```

## Notes on sources

- Definitions follow primary sources where they exist (NN/g, web.dev, MDN, the original authors' writing and books).
- Words marked "community term" (animate the result, stable identity, juice, information density) have no formal definition and are used in their common sense.
- "Friction log" is often attributed to Stripe's engineering culture, but there is no official Stripe write-up of it.
- The 100ms, 400ms and CLS 0.1 thresholds have primary sources. The other numbers (60-second time to value, 5-second undo, 32px row height) are example values; tune them for your product.
- Backoff with jitter and feature flag come from [Vineer's collection of engineering words](https://x.com/vineerpasam/status/2128536866387636702). Definitions follow the [AWS Builders' Library](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/) and [Pete Hodgson on martinfowler.com](https://martinfowler.com/articles/feature-toggles.html).

Further reading: [Emil Kowalski's skills](https://github.com/emilkowalski/skills), [Jakub Krehel on interface details](https://jakub.kr/writing/details-that-make-interfaces-feel-better), [Laws of UX](https://lawsofux.com/), [NN/g's 10 Usability Heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/), and pstack's [`/reframe`](https://github.com/cursor/plugins/blob/main/pstack/skills/reframe/SKILL.md), which suggests words for your own request.

## Attribution & License

Adapted from [`sorrycc/product-words`](https://github.com/sorrycc/product-words) (commit `7d3944ae8c2fc717a07ec90779525fc0fddb47ef`), Copyright © `sorrycc`, licensed under **[Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/)**. Full license text: `LICENSES/CC-BY-4.0.txt`. Summary of modifications and warranty/no-endorsement notices: `THIRD_PARTY_NOTICES.md` and `modules/product/product-craft/LICENSE`.
