# Implementation Plan: [FEATURE]

**Branch**: `[###-feature-name]` | **Date**: [DATE] | **Spec**: [link]

**Input**: Feature specification from `/specs/[###-feature-name]/spec.md`

**Note**: This template is filled in by the `/speckit.plan` command. See `.specify/templates/plan-template.md` for the execution workflow.

## Summary

[Extract from feature spec: primary requirement + technical approach from research]

## Technical Context

<!--
  ACTION REQUIRED: Replace the content in this section with the technical details
  for the project. The structure here is presented in advisory capacity to guide
  the iteration process.
-->

**Language/Version**: [e.g., Python 3.11, Swift 5.9, Rust 1.75 or NEEDS CLARIFICATION]

**Primary Dependencies**: [e.g., FastAPI, UIKit, LLVM or NEEDS CLARIFICATION]

**Storage**: [if applicable, e.g., PostgreSQL, CoreData, files or N/A]

**Testing**: [e.g., pytest, XCTest, cargo test or NEEDS CLARIFICATION]

**Target Platform**: [e.g., Linux server, iOS 15+, WASM or NEEDS CLARIFICATION]

**Project Type**: [e.g., library/cli/web-service/mobile-app/compiler/desktop-app or NEEDS CLARIFICATION]

**Performance Goals**: [domain-specific, e.g., 1000 req/s, 10k lines/sec, 60 fps or NEEDS CLARIFICATION]

**Constraints**: [domain-specific, e.g., <200ms p95, <100MB memory, offline-capable or NEEDS CLARIFICATION]

**Scale/Scope**: [domain-specific, e.g., 10k users, 1M LOC, 50 screens or NEEDS CLARIFICATION]

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Gate Criteria | Status |
|-----------|---------------|--------|
| I. Product-First Design | No DESIGN.md ban violations (purple gradients, shadows >8px, radii >16px, gradient text, glassmorphism, sketchy SVG, uppercase kickers, translateY hovers, bounce easing) | ☐ Pass / ☐ Fail |
| I. Product-First Design | All frontend colors use OKLCH tokens from `tokens.css` — no raw hex/rgb/named colors | ☐ Pass / ☐ Fail |
| I. Product-First Design | Primary action uses `--primary` only; accent (`--accent`) for links/info only | ☐ Pass / ☐ Fail |
| II. RAG Pipeline Integrity | Pipeline stages (classify → retrieve → rerank → generate) preserved; no stage removed without evaluation plan | ☐ Pass / ☐ Fail |
| II. RAG Pipeline Integrity | Per-category BM25 routing preserved | ☐ Pass / ☐ Fail |
| III. Accessibility Floor | Body text contrast ≥ 4.5:1; large text ≥ 3:1 on all surfaces | ☐ Pass / ☐ Fail |
| III. Accessibility Floor | Focus rings visible on all interactive elements (2px, 2-3px offset, never removed) | ☐ Pass / ☐ Fail |
| III. Accessibility Floor | `prefers-reduced-motion` honored — all transitions/animations reduce to 100ms crossfade or instant | ☐ Pass / ☐ Fail |
| III. Accessibility Floor | Touch targets ≥ 44×44px | ☐ Pass / ☐ Fail |
| III. Accessibility Floor | Programmatic labels on all fields; errors via `aria-describedby`; live region for form status | ☐ Pass / ☐ Fail |
| III. Accessibility Floor | Correct input types (`email`, `tel`) for mobile keyboards | ☐ Pass / ☐ Fail |
| IV. Restrained Technical Stack | No new external services without migration plan + cost/latency analysis | ☐ Pass / ☐ Fail |
| IV. Restrained Technical Stack | No new frontend runtime deps without bundle-size review | ☐ Pass / ☐ Fail |
| V. Observability & Reliability | Structured logging (request ID, latency, error class) on all backend paths | ☐ Pass / ☐ Fail |
| V. Observability & Reliability | `/health` checks DB + Pinecone reachability | ☐ Pass / ☐ Fail |
| V. Observability & Reliability | CORS locked to `localhost:3000` / `127.0.0.1:3000` — no wildcards | ☐ Pass / ☐ Fail |
| V. Observability & Reliability | No silent failures — all API errors return structured `detail` | ☐ Pass / ☐ Fail |

**Overall Constitution Check**: ☐ PASS — proceed to Phase 0 / ☐ FAIL — resolve violations first

## Project Structure

### Documentation (this feature)

```text
specs/[###-feature]/
├── plan.md              # This file (/speckit.plan command output)
├── research.md          # Phase 0 output (/speckit.plan command)
├── data-model.md        # Phase 1 output (/speckit.plan command)
├── quickstart.md        # Phase 1 output (/speckit.plan command)
├── contracts/           # Phase 1 output (/speckit.plan command)
└── tasks.md             # Phase 2 output (/speckit.tasks command - NOT created by /speckit.plan)
```

### Source Code (repository root)

<!--
  ACTION REQUIRED: Replace the placeholder tree below with the concrete layout
  for this feature. Delete unused options and expand the chosen structure with
  real paths (e.g., apps/admin, packages/something). The delivered plan must
  not include Option labels.
-->

```text
# [REMOVE IF UNUSED] Option 1: Single project (DEFAULT)
src/
├── models/
├── services/
├── cli/
└── lib/

tests/
├── contract/
├── integration/
└── unit/

# [REMOVE IF UNUSED] Option 2: Web application (when "frontend" + "backend" detected)
backend/
├── src/
│   ├── models/
│   ├── services/
│   └── api/
└── tests/

frontend/
├── src/
│   ├── components/
│   ├── pages/
│   └── services/
└── tests/

# [REMOVE IF UNUSED] Option 3: Mobile + API (when "iOS/Android" detected)
api/
└── [same as backend above]

ios/ or android/
└── [platform-specific structure: feature modules, UI flows, platform tests]
```

**Structure Decision**: [Document the selected structure and reference the real directories captured above]

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| [e.g., 4th project] | [current need] | [why 3 projects insufficient] |
| [e.g., Repository pattern] | [specific problem] | [why direct DB access insufficient] |