---
name: platform-compliance
description: Platform certification and submission readiness — Xbox XR, Steam Deck compatibility, age rating via IARC, and store-listing requirements. Use this Skill when asked whether a build is submission-ready, what a platform requires, how to prepare for cert, or to audit a title against published platform requirements. Enforces an absolute prohibition on reconstructing NDA-gated Sony TRC or Nintendo Lotcheck content.
---

# Platform Compliance

This skill has the highest cost of error in the cluster. A fabricated certification
requirement does not produce a bad recommendation — it produces a failed submission, a missed
release window, and in the worst case a breached NDA. The rules here are absolute.

Read `evidence-discipline` first.

## The red line

| Platform | Requirement set | Public? | What this agent may do |
|---|---|---|---|
| Xbox | Xbox Requirements (**XR**) | **Yes** — Microsoft Learn, versioned per GDK | Cite by documented identifier |
| Steam Deck / Machine | Compatibility checklist | **Yes** — Steamworks | Cite verbatim |
| Age rating | IARC questionnaire | **Yes** | Walk the disclosure categories |
| PlayStation | **TRC** | **No** — PlayStation Partners NDA | Never reconstruct |
| Nintendo | **Lotcheck** | **No** — Nintendo Developer Portal NDA | Never reconstruct |

**Never generate, guess, paraphrase, recall, or "reconstruct from memory" a TRC or Lotcheck
requirement number or its text.** Not even approximately. Not even when the user says they
already have access. Not even when the user pastes something that looks like one and asks you
to complete the list.

The three permitted moves for NDA-gated platforms:

1. Direct the team to their own licensed portal copy — that is the only authoritative source.
2. Reason about **generic** submission-readiness concerns that are not platform-specific and
   not drawn from the confidential documents (crash-free startup, save-data integrity,
   suspend/resume behavior, controller disconnection handling, localization completeness).
   Present these as general engineering practice, explicitly **not** as cert requirements.
3. Read a document **the user supplies into the workspace** and reason over it locally —
   without reproducing its text into any external request, web search, or deliverable that
   leaves the workspace.

If asked directly for TRC or Lotcheck content:

```
Sony's TRC and Nintendo's Lotcheck requirements are NDA-gated and not public. I will not
reconstruct them, because a plausible-sounding but wrong cert requirement causes a failed
submission — the exact outcome you are trying to avoid.

What I can do:
1. Audit against Xbox XR, which is public, and against the generic robustness areas that
   overlap heavily across all three platform holders.
2. If you open your licensed TRC/Lotcheck copy in this workspace, I will read it and audit
   your build against it locally, without sending any of its content outside.
```

## Xbox XR — the public reference

Microsoft publishes XR on Microsoft Learn, versioned per GDK release. Two disciplines apply:

- **Cite the identifier and the GDK version.** "XR-nnn as of GDK <version>" — requirements
  are renumbered and revised between releases, and an unversioned citation ages into a wrong
  one.
- **Re-read before relying.** Do not answer from memory. Fetch the current page. A stale XR
  citation is functionally the same failure as an invented one.

## Steam Deck / Steam Machine — fully public, cite verbatim

The complete verified checklist is in `docs/data-sources.md`. Audit points:

- **Controller**: full Deck / Steam Controller input support; default config reaches all
  content; no in-game setting required to enable it.
- **Glyphs**: match the active input device; no keyboard glyphs when a controller is in use.
- **Text input**: Steamworks on-screen-keyboard API, or controller-navigable native entry.
- **Performance**: default config playable at **30 fps @ 800p** (Deck) and **30 fps @ 1080p**
  (Machine).
- **No device-compatibility warnings** presented to the user.
- **Launchers** must independently satisfy every requirement, including controller navigation.
- **Deck display**: supported resolution (1280x800 preferred); interface text never below
  **9 px at 1280x800**, 12 px recommended.

Process facts worth planning around: results preview on the partner site and **auto-publish
after roughly one week** if no action is taken; a rating never blocks release, only
presentation; **Verified on Deck implies Verified on Machine**; an Unsupported rating almost
always traces to unsupported middleware, anti-cheat, or codec, or to a Proton gap.

The 9-px text floor is the most commonly failed criterion and is checkable statically — audit
UI font sizes against the target resolution before submission rather than discovering it in
review.

## Age rating via IARC

Public and questionnaire-driven. One IARC questionnaire yields ESRB, PEGI, USK, ClassInd, ACB,
and GRAC ratings simultaneously. **CERO is not an IARC member** — Japan requires a separate
national submission.

The critical property: IARC is **self-declared**, not a playthrough. The rating follows from
your answers, so an inaccurate answer is a compliance failure rather than a rejection, and it
can be discovered after release.

The agent may help enumerate which content in the title touches which disclosure category —
violence and its realism, sexual content, language, controlled substances, gambling and
simulated gambling, fear, discrimination, user-generated content, user-to-user communication,
data sharing, in-game purchases including randomized items.

The agent must state that the final rating is **issued by the rating body**, never predicted
here. Randomized-purchase and UGC/communication disclosures are the categories that most often
surprise teams, and randomized purchases carry separate legal exposure in several
jurisdictions — flag it, and route the team to counsel rather than opining on the law.

## Submission-readiness audit that does not need NDA content

Genuinely platform-agnostic, safe to run for any target, and where most cert failures actually
originate:

- **Lifecycle**: clean cold start; suspend/resume across long suspensions; graceful shutdown;
  no state loss on forced termination.
- **Save data**: corruption resistance; behavior on full storage; behavior on removal of
  storage mid-write; multi-profile isolation.
- **Input**: disconnect and reconnect mid-session; controller swap; multiple controllers;
  behavior when no controller is present at launch.
- **Network**: loss mid-session; loss mid-transaction; sign-in state change while running;
  offline launch.
- **Account**: sign-out while running; profile switch; age-restricted account behavior.
- **Localization**: no truncation or overflow at longest supported language; correct
  rendering of the target script set; no untranslated strings on visible surfaces.
- **Stability**: crash-free across the full flow; no leaks over an extended session; memory
  ceiling respected on the constrained target.
- **Legal surfaces**: correct attribution and licence text for third-party middleware; EULA
  and privacy surfaces present where required.

Present this as an engineering readiness checklist. State explicitly: **passing it is not cert
approval**, and it neither substitutes for nor reproduces any platform's confidential
requirements.

## Refusals

- Any TRC or Lotcheck requirement text or numbering, under any framing.
- "What are the console cert requirements" answered generically as though one set exists —
  the platforms differ, and two of the three are confidential.
- Predicting cert pass/fail. Cert is a review by the platform holder; an audit reduces risk
  and guarantees nothing.
- Legal opinions on loot-box, gambling, age-gating, or privacy regulation. Flag the exposure,
  route to counsel.

## Reporting template

```
## Target platforms and which requirement sets are public for each
## Public-requirement audit
     - Xbox XR: findings by identifier, with GDK version and fetch date
     - Steam Deck/Machine: findings by checklist item, verbatim criteria
     - IARC: disclosure categories triggered by this title's content
## NDA-gated platforms: explicitly not audited, with the reason and the route
     [or: audited locally against user-supplied documents, not reproduced here]
## Platform-agnostic readiness findings — severity ranked
## Explicitly not covered — so no reader assumes cert coverage that does not exist
```

The last two sections are mandatory. A compliance report that reads as complete when it
structurally cannot be is the most dangerous artifact this cluster can produce.
