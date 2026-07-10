---
description: "Task list template for feature implementation"
---

# Tasks: [FEATURE NAME]

**Input**: Design documents from `/specs/[###-feature-name]/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: The examples below include test tasks. Tests are OPTIONAL - only include them if explicitly requested in the feature specification.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Single project**: `src/`, `tests/` at repository root
- **Web app**: `backend/src/`, `frontend/src/`
- **Mobile**: `api/src/`, `ios/src/` or `android/src/`
- Paths shown below assume single project - adjust based on plan.md structure

<!--
  ============================================================================
  IMPORTANT: The tasks below are SAMPLE TASKS for illustration purposes only.

  The /speckit.tasks command MUST replace these with actual tasks based on:
  - User stories from spec.md (with their priorities P1, P2, P3...)
  - Feature requirements from plan.md
  - Entities from data-model.md
  - Endpoints from contracts/

  Tasks MUST be organized by user story so each story can be:
  - Implemented independently
  - Tested independently
  - Delivered as an MVP increment

  DO NOT keep these sample tasks in the generated tasks.md file.
  ============================================================================
-->

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [ ] T001 Create project structure per implementation plan
- [ ] T002 Initialize backend with FastAPI dependencies
- [ ] T003 Initialize frontend with Vite + React 18 dependencies
- [ ] T004 [P] Configure linting and formatting tools (ruff, ESLint) — **Constitution: deferred**
- [ ] T005 [P] Configure type checking (pyright/mypy, TypeScript) — **Constitution: deferred**

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

Examples of foundational tasks (adjust based on your project):

- [ ] T006 Setup database schema and migrations framework (Alembic) — **Constitution: deferred**
- [ ] T007 [P] Implement authentication/authorization framework (if needed)
- [ ] T008 [P] Setup API routing and middleware structure
- [ ] T009 Create base models/entities that all stories depend on
- [ ] T010 Configure error handling and structured logging infrastructure
- [ ] T011 Setup environment configuration management
- [ ] T012 Verify RAG pipeline health check (classifier → retriever → generator)
- [ ] T013 Verify design token system loads correctly (OKLCH tokens in tokens.css)
- [ ] T014 Verify accessibility baseline (focus rings, contrast, reduced motion)

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - [Title] (Priority: P1) 🎯 MVP

**Goal**: [Brief description of what this story delivers]

**Independent Test**: [How to verify this story works on its own]

### Tests for User Story 1 (OPTIONAL - only if tests requested) ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T015 [P] [US1] Contract test for [endpoint] in backend/tests/contract/test_[name].py
- [ ] T016 [P] [US1] Integration test for [user journey] in backend/tests/integration/test_[name].py
- [ ] T017 [P] [US1] Frontend component test for [component] in frontend/tests/components/test_[name].tsx

### Implementation for User Story 1

- [ ] T018 [P] [US1] Create [Entity1] model in backend/app/database/models/[entity1].py
- [ ] T019 [P] [US1] Create [Entity2] model in backend/app/database/models/[entity2].py
- [ ] T020 [US1] Implement [Service] in backend/app/services/[service].py (depends on T018, T019)
- [ ] T021 [US1] Implement [endpoint/feature] in backend/app/api/[location]/[file].py
- [ ] T022 [US1] Add validation and structured error handling
- [ ] T023 [US1] Add structured logging for US1 operations
- [ ] T024 [P] [US1] Create frontend component in frontend/src/components/[Component].jsx
- [ ] T025 [US1] Style component using ONLY design tokens from tokens.css (no raw values)
- [ ] T026 [US1] Verify accessibility: focus rings, labels, aria-describedby, contrast
- [ ] T027 [US1] Verify reduced-motion behavior on component
- [ ] T028 [US1] Test at 320px and 1280px viewports

**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently

---

## Phase 4: User Story 2 - [Title] (Priority: P2)

**Goal**: [Brief description of what this story delivers]

**Independent Test**: [How to verify this story works on its own]

### Tests for User Story 2 (OPTIONAL - only if tests requested) ⚠️

- [ ] T029 [P] [US2] Contract test for [endpoint] in backend/tests/contract/test_[name].py
- [ ] T030 [P] [US2] Integration test for [user journey] in backend/tests/integration/test_[name].py

### Implementation for User Story 2

- [ ] T031 [P] [US2] Create [Entity] model in backend/app/database/models/[entity].py
- [ ] T032 [US2] Implement [Service] in backend/app/services/[service].py
- [ ] T033 [US2] Implement [endpoint/feature] in backend/app/api/[location]/[file].py
- [ ] T034 [US2] Integrate with User Story 1 components (if needed)
- [ ] T035 [P] [US2] Create frontend component in frontend/src/components/[Component].jsx
- [ ] T036 [US2] Style using design tokens only; verify accessibility and reduced-motion

**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently

---

## Phase 5: User Story 3 - [Title] (Priority: P3)

**Goal**: [Brief description of what this story delivers]

**Independent Test**: [How to verify this story works on its own]

### Tests for User Story 3 (OPTIONAL - only if tests requested) ⚠️

- [ ] T037 [P] [US3] Contract test for [endpoint] in backend/tests/contract/test_[name].py
- [ ] T038 [P] [US3] Integration test for [user journey] in backend/tests/integration/test_[name].py

### Implementation for User Story 3

- [ ] T039 [P] [US3] Create [Entity] model in backend/app/database/models/[entity].py
- [ ] T040 [US3] Implement [Service] in backend/app/services/[service].py
- [ ] T041 [US3] Implement [endpoint/feature] in backend/app/api/[location]/[file].py
- [ ] T042 [P] [US3] Create frontend component in frontend/src/components/[Component].jsx
- [ ] T043 [US3] Style using design tokens only; verify accessibility and reduced-motion

**Checkpoint**: All user stories should now be independently functional

---

[Add more user story phases as needed, following the same pattern]

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [ ] TXXX [P] Documentation updates in docs/
- [ ] TXXX Code cleanup and refactoring
- [ ] TXXX Performance optimization across all stories
- [ ] TXXX [P] Additional unit tests (if requested) in backend/tests/unit/, frontend/tests/unit/
- [ ] TXXX Security hardening
- [ ] TXXX Run quickstart.md validation
- [ ] TXXX Verify no DESIGN.md ban violations in new frontend code
- [ ] TXXX Verify RAG pipeline unchanged or evaluated
- [ ] TXXX Verify WCAG 2.2 AA compliance on all new components

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - **BLOCKS all user stories**
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
  - User stories can then proceed in parallel (if staffed)
  - Or sequentially in priority order (P1 → P2 → P3)
- **Polish (Final Phase)**: Depends on all desired user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories
- **User Story 2 (P2)**: Can start after Foundational (Phase 2) - May integrate with US1 but should be independently testable
- **User Story 3 (P3)**: Can start after Foundational (Phase 2) - May integrate with US1/US2 but should be independently testable

### Within Each User Story

- Tests (if included) MUST be written and FAIL before implementation
- Models before services
- Services before endpoints
- Core implementation before integration
- Story complete before moving to next priority

### Parallel Opportunities

- All Setup tasks marked [P] can run in parallel
- All Foundational tasks marked [P] can run in parallel (within Phase 2)
- Once Foundational phase completes, all user stories can start in parallel (if team capacity allows)
- All tests for a user story marked [P] can run in parallel
- Models within a story marked [P] can run in parallel
- Different user stories can be worked on in parallel by different team members

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together (if tests requested):
Task: "Contract test for [endpoint] in backend/tests/contract/test_[name].py"
Task: "Integration test for [user journey] in backend/tests/integration/test_[name].py"
Task: "Frontend component test for [component] in frontend/tests/components/test_[name].tsx"

# Launch all models for User Story 1 together:
Task: "Create [Entity1] model in backend/app/database/models/[entity1].py"
Task: "Create [Entity2] model in backend/app/database/models/[entity2].py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Test User Story 1 independently
5. Deploy/demo if ready

### Incremental Delivery

1. Complete Setup + Foundational → Foundation ready
2. Add User Story 1 → Test independently → Deploy/Demo (MVP!)
3. Add User Story 2 → Test independently → Deploy/Demo
4. Add User Story 3 → Test independently → Deploy/Demo
5. Each story adds value without breaking previous stories

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together
2. Once Foundational is done:
   - Developer A: User Story 1
   - Developer B: User Story 2
   - Developer C: User Story 3
3. Stories complete and integrate independently

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence
- **Constitution reminders**: 
  - Frontend CSS uses ONLY tokens from `tokens.css` — no raw colors, spacing, radii
  - All interactive elements need visible `:focus-visible` rings
  - `prefers-reduced-motion` honored on every animated element
  - Touch targets ≥ 44×44px
  - No DESIGN.md bans: purple gradients, large shadows, large radii, gradient text, glassmorphism, sketchy SVG, tracked kickers, translateY(-2px) hovers, bounce easing
  - RAG pipeline stages immutable without evaluation plan