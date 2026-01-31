# Technical Debt Register

> **Last Updated**: 2026-01-19

## Overview

This document tracks known technical debt, shortcuts, and areas requiring future improvement.

## Debt Categories

- **🔴 Critical**: Must address before next phase
- **🟠 High**: Address within current phase
- **🟡 Medium**: Address when convenient
- **🟢 Low**: Nice to have improvements

---

## Active Debt Items

### TD-001: No Connection Pooling
- **Category**: 🟡 Medium
- **Created**: 2026-01-19
- **Component**: `cmi/db/connect.py`
- **Description**: Direct psycopg2 connections without pooling
- **Impact**: Performance under load, connection limits
- **Proposed Fix**: Implement connection pool (psycopg2.pool or SQLAlchemy)
- **Effort**: 2-4 hours

### TD-002: Migrations Not Version Controlled
- **Category**: 🟠 High
- **Created**: 2026-01-19
- **Component**: `cmi/db/migrations/`
- **Description**: Raw SQL files without migration tracking
- **Impact**: Hard to track which migrations applied
- **Proposed Fix**: Implement migration versioning (Alembic or custom)
- **Effort**: 4-8 hours

### TD-003: Demo Data Hardcoded
- **Category**: 🟢 Low
- **Created**: 2026-01-19
- **Component**: `cmi/ingest/base.py`
- **Description**: Demo listings hardcoded in Python
- **Impact**: Maintenance burden for test data
- **Proposed Fix**: Move to fixtures/YAML files
- **Effort**: 1-2 hours

---

## Resolved Debt Items

| ID | Description | Resolved Date | Resolution |
|----|-------------|---------------|------------|
| - | - | - | - |

---

## Debt Prevention Guidelines

### Before Adding Debt
1. Is there a simpler solution that doesn't create debt?
2. Can this be addressed in the current slice?
3. Is the debt clearly documented?

### When Adding Debt
1. Create entry in this document
2. Add `# TODO: TD-XXX` comment in code
3. Set appropriate category
4. Estimate effort to resolve

### Reviewing Debt
- Review debt register at start of each phase
- Address critical items before proceeding
- Re-evaluate categories as project evolves

---

## Debt by Component

| Component | Count | Critical | High | Medium | Low |
|-----------|-------|----------|------|--------|-----|
| Database | 2 | 0 | 1 | 1 | 0 |
| Ingestion | 1 | 0 | 0 | 0 | 1 |
| CLI | 0 | 0 | 0 | 0 | 0 |
| Utils | 0 | 0 | 0 | 0 | 0 |
| **Total** | **3** | **0** | **1** | **1** | **1** |

---

## Scheduled Debt Paydown

### Phase 1
- [ ] TD-002: Migration versioning (before real data ingestion)

### Phase 2
- [ ] TD-001: Connection pooling (before dbt workloads)

### Backlog
- [ ] TD-003: Demo data fixtures

---

## Metrics

| Metric | Value | Target |
|--------|-------|--------|
| Total Items | 3 | < 10 |
| Critical Items | 0 | 0 |
| High Items | 1 | < 3 |
| Avg Age (days) | 0 | < 30 |

---

## AI Development Rules

### Credit Usage Optimization

**MANDATORY RULE**: When the AI assistant has used less than 50% of assigned credits in a Windsurf IDE session, it MUST proactively initialize the next phase using already-provided commands and project structure.

**Rationale**: 
- Maximize productivity per session
- Avoid wasted credits
- Maintain development momentum

**Process**:
1. After completing current phase/task, check credit usage
2. If < 50% used, proceed to next planned phase
3. Follow the phase plan in `docs/PHASES_AND_SLICES.md`
4. Update all relevant memory_bank files as work progresses
5. Only pause for genuine blockers requiring user input

**Exceptions**:
- User explicitly requests to stop
- Critical blockers requiring user decision
- End of defined project scope
