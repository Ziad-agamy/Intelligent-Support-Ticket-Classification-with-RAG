# Customer Support Ticket System Constitution

## Core Principles

### I. Product-First Design
Every feature and code change must serve the product register: a support ticket form that converts a customer problem into a grounded answer in under 30 seconds. The interface is the answer — competent, plain, present. No marketing chrome, no apology cascades, no decorative illustration. The brand is the answer, not the wrapper. Visual tokens (OKLCH palette, Inter type, 4px spacing, 150–200ms motion) are defined in `DESIGN.md` and enforced in `frontend/src/tokens.css`. Any change violating the bans in DESIGN.md §Anti-patterns (purple gradients, drop shadows >8px blur, border-radius >16px on cards, gradient text, glassmorphism, sketchy SVG, uppercase kickers, translateY hover bumps, bounce easing) is a constitution violation.

### II. RAG Pipeline Integrity
The classification → retrieval → generation pipeline (`backend/app/core/pipeline.py`) is the product's core. Changes to the SVM classifier, hybrid retriever (Pinecone 0.7 + BM25 0.3 per-category), Cohere rerank, or Groq LLM must preserve:
- Deterministic category routing via per-category BM25 indices
- Context assembly from verified knowledge base only
- Language detection and response in the user's language
- No hallucination guardrails removed or weakened
Pipeline modifications require a regression evaluation against `backend/evaluation/test_queries.json` (when populated) before merge.

### III. Accessibility Floor (WCAG 2.2 AA)
Every interactive element must meet WCAG 2.2 AA without exception:
- Body text contrast ≥ 4.5:1 on its background; large text (≥18px or bold ≥14px) ≥ 3:1
- Placeholder text meets the same 4.5:1 threshold (not muted gray)
- Focus rings visible on every interactive element — 2px outer ring, 2–3px offset, never removed without replacement
- `prefers-reduced-motion` honored globally (transitions → 100ms crossfade or instant)
- Touch targets ≥ 44×44px
- Programmatic labels on all fields; errors associated via `aria-describedby`; form-level status announced via polite live region
- Correct input types (`email`, `tel`) for mobile keyboards
A PR that regresses any of these fails the constitution check.

### IV. Restrained Technical Stack
The stack is deliberately constrained and changes require justification:
- **Backend**: FastAPI, SQLAlchemy async, PostgreSQL, Pinecone, Groq, Cohere, Ollama (qwen3-embedding:0.6b)
- **Frontend**: Vite, React 18, React Router, Lucide React, React Markdown
- **No test framework, no linter, no formatter, no typechecker** — this is a known gap (AGENTS.md §Important gotchas). Adding tooling is a MINOR constitution amendment.
- **No new external services** without a migration plan and cost/latency analysis.
- **No new runtime dependencies** in frontend without bundle-size impact review.

### V. Observability & Reliability
- Structured logging on all backend request paths (request ID, latency, error classification)
- Health endpoint (`GET /health`) returns `{"status": "healthy"}` only when DB and Pinecone are reachable
- CORS locked to `localhost:3000` and `127.0.0.1:3000` — no wildcards in production
- Database migrations via SQLAlchemy `create_all` on startup (current); future migrations require Alembic
- No silent failures: every API error returns a structured `detail` the frontend can surface verbatim

## Design System Constraints

### Color & Token Discipline
All colors expressed in OKLCH via CSS custom properties in `frontend/src/tokens.css`. No hex, no rgb, no named colors in component CSS. Tokens are the single source of truth. Component CSS consumes tokens only — no raw values.

### Component Contracts
Each component (Button, Input, Textarea, FormGroup, Card, Link, StatusMessage) defines: default, hover, focus-visible, active, disabled, loading (where applicable), error (where applicable). Transitions: 120ms/150ms/250ms with ease-out-quart / ease-in-quart. Reduced motion: 100ms crossfade or instant via global media query.

## Governance

Constitution supersedes all other practices. Amendments require:
1. Documentation of the change and rationale
2. Migration plan for existing code
3. Version bump per semantic versioning:
   - MAJOR: Backward-incompatible governance/principle removals or redefinitions
   - MINOR: New principle/section added or materially expanded guidance
   - PATCH: Clarifications, wording fixes, non-semantic refinements
4. Compliance review expectations: all PRs/reviews must verify constitution compliance; complexity must be justified; use AGENTS.md for runtime development guidance.

**Version**: 1.0.0 | **Ratified**: 2026-07-10 | **Last Amended**: 2026-07-10

<!--
Sync Impact Report:
- Version change: (template) → 1.0.0 (initial ratification)
- Principles defined: 5 (Product-First Design, RAG Pipeline Integrity, Accessibility Floor, Restrained Technical Stack, Observability & Reliability)
- Sections added: Design System Constraints (Color & Token Discipline, Component Contracts)
- Templates requiring updates:
  - ✅ .specify/templates/spec-template.md — added Constitution Check gates, accessibility requirements, design token discipline
  - ✅ .specify/templates/plan-template.md — added Constitution Check gates with specific verifiable criteria, design system constraints
  - ✅ .specify/templates/tasks-template.md — added accessibility verification tasks, token-only styling enforcement, DESIGN.md ban checks
- Follow-up TODOs: 
  - Test framework configuration (deferred per AGENTS.md) — tracked as MINOR amendment when addressed
  - Linter/formatter/typechecker setup (deferred per AGENTS.md) — tracked as MINOR amendment when addressed
  - Evaluation dataset population (backend/evaluation/test_queries.json) — tracked as MINOR amendment when addressed
  - Alembic migration setup (deferred per AGENTS.md) — tracked as MINOR amendment when addressed
-->