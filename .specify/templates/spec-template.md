# Feature Specification: [FEATURE NAME]

**Feature Branch**: `[###-feature-name]`

**Created**: [DATE]

**Status**: Draft

**Input**: User description: "$ARGUMENTS"

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.

  Assign priorities (P1, P2, P3, etc.) to each story, where P1 is the most critical.
  Think of each story as a standalone slice of functionality that can be:
  - Developed independently
  - Tested independently
  - Deployed independently
  - Demonstrated to users independently
-->

### User Story 1 - [Brief Title] (Priority: P1)

[Describe this user journey in plain language]

**Why this priority**: [Explain the value and why it has this priority level]

**Independent Test**: [Describe how this can be tested independently - e.g., "Can be fully tested by [specific action] and delivers [specific value]"]

**Acceptance Scenarios**:

1. **Given** [initial state], **When** [action], **Then** [expected outcome]
2. **Given** [initial state], **When** [action], **Then** [expected outcome]

---

### User Story 2 - [Brief Title] (Priority: P2)

[Describe this user journey in plain language]

**Why this priority**: [Explain the value and why it has this priority level]

**Independent Test**: [Describe how this can be tested independently]

**Acceptance Scenarios**:

1. **Given** [initial state], **When** [action], **Then** [expected outcome]

---

### User Story 3 - [Brief Title] (Priority: P3)

[Describe this user journey in plain language]

**Why this priority**: [Explain the value and why it has this priority level]

**Independent Test**: [Describe how this can be tested independently]

**Acceptance Scenarios**:

1. **Given** [initial state], **When** [action], **Then** [expected outcome]

---

[Add more user stories as needed, each with an assigned priority]

### Edge Cases

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right edge cases.
-->

- What happens when [boundary condition]?
- How does system handle [error scenario]?

## Requirements *(mandatory)*

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right functional requirements.
  All requirements MUST be traceable to a user story.
-->

### Functional Requirements

- **FR-001**: System MUST [specific capability, e.g., "allow users to create accounts"]
- **FR-002**: System MUST [specific capability, e.g., "validate email addresses"]
- **FR-003**: Users MUST be able to [key interaction, e.g., "reset their password"]
- **FR-004**: System MUST [data requirement, e.g., "persist user preferences"]
- **FR-005**: System MUST [behavior, e.g., "log all security events"]

*Example of marking unclear requirements:*

- **FR-006**: System MUST authenticate users via [NEEDS CLARIFICATION: auth method not specified - email/password, SSO, OAuth?]
- **FR-007**: System MUST retain user data for [NEEDS CLARIFICATION: retention period not specified]

### Non-Functional Requirements (Constitution-Aligned)

<!-- Constitution: Product-First Design, Accessibility Floor, Restrained Technical Stack -->

- **NFR-001**: Frontend MUST use only design tokens from `frontend/src/tokens.css` — no raw colors, spacing, or radii
- **NFR-002**: All colors MUST be OKLCH via CSS custom properties — never hex, rgb, or named colors
- **NFR-003**: Interactive elements MUST have visible focus rings (`:focus-visible`) — never removed without replacement
- **NFR-004**: Body text contrast MUST meet ≥ 4.5:1; large text ≥ 3:1 (WCAG 2.2 AA)
- **NFR-005**: `prefers-reduced-motion` MUST be honored — all transitions/animations reduce to 100ms crossfade or instant
- **NFR-006**: Touch targets MUST be ≥ 44×44px
- **NFR-007**: Form fields MUST have programmatic labels; errors associated via `aria-describedby`
- **NFR-008**: No purple/indigo gradients, no drop shadows > 8px blur, no border-radius > 16px on cards, no gradient text, no glassmorphism, no sketchy SVG, no uppercase tracked kickers, no `translateY(-2px)` hover bumps, no bounce/elastic easing
- **NFR-009**: Primary action uses `--primary` (burnt honey) only; accent (`--accent` slate-blue) for links/info only — never for buttons
- **NFR-010**: Motion durations: `--dur-fast` (120ms), `--dur-base` (150ms), `--dur-slow` (250ms) with `--ease-out-quart` / `--ease-in-quart` only
- **NFR-011**: RAG pipeline stages (classify → retrieve → rerank → generate) MUST remain intact — no stage removal without evaluation plan
- **NFR-012**: Backend MUST maintain async SQLAlchemy + PostgreSQL; no sync DB calls in request path
- **NFR-013**: API latency budget: `/support/submit` p95 < 2s for response generation; loading state visible within 100ms

### Key Entities *(include if feature involves data)*

- **[Entity 1]**: [What it represents, key attributes without implementation]
- **[Entity 2]**: [What it represents, relationships to other entities]

## Success Criteria *(mandatory)*

<!--
  ACTION REQUIRED: Define measurable success criteria.
  These must be technology-agnostic and measurable.
-->

### Measurable Outcomes

- **SC-001**: [Measurable metric, e.g., "Users can complete account creation in under 2 minutes"]
- **SC-002**: [Measurable metric, e.g., "System handles 1000 concurrent users without degradation"]
- **SC-003**: [User satisfaction metric, e.g., "90% of users successfully complete primary task on first attempt"]
- **SC-004**: [Business metric, e.g., "Reduce support tickets related to [X] by 50%"]

## Assumptions

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right assumptions based on reasonable defaults
  chosen when the feature description did not specify certain details.
-->

- [Assumption about target users, e.g., "Users have stable internet connectivity"]
- [Assumption about scope boundaries, e.g., "Mobile support is out of scope for v1"]
- [Assumption about data/environment, e.g., "Existing authentication system will be reused"]
- [Dependency on existing system/service, e.g., "Requires access to the existing user profile API"]