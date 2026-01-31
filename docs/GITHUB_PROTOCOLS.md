# GitHub Protocols

## Branch Strategy

### Main Branches
- `main` - Production-ready code, protected
- `develop` - Integration branch for features

### Feature Branches
```
feature/<phase>-<slice>-<description>
feature/p1-s1-housing-parser
feature/p0-s2-cli-commands
```

### Fix Branches
```
fix/<issue-number>-<description>
fix/42-hash-collision
```

## Commit Messages

### Format
```
<type>(<scope>): <subject>

<body>

<footer>
```

### Types
- `feat` - New feature
- `fix` - Bug fix
- `docs` - Documentation only
- `test` - Adding tests
- `refactor` - Code refactoring
- `chore` - Maintenance tasks

### Examples
```
feat(ingest): add housing parser for sahibinden

Implements field extraction for Istanbul housing listings.
Includes price, area, room count, and location parsing.

Closes #15
```

```
fix(db): handle null payload_hash gracefully

Previously caused integrity error on empty responses.
Now generates hash of empty string with warning log.

Fixes #23
```

## Pull Request Process

### PR Template
```markdown
## Summary
Brief description of changes.

## Type
- [ ] Feature
- [ ] Bug Fix
- [ ] Documentation
- [ ] Refactor

## Checklist
- [ ] Tests pass locally
- [ ] Linting passes (ruff)
- [ ] Documentation updated
- [ ] No secrets committed
- [ ] No raw data committed

## Related Issues
Closes #XX
```

### Review Requirements
- At least 1 approval for `develop`
- At least 2 approvals for `main`
- All CI checks must pass

## Protected Branch Rules

### `main`
- Require PR reviews (2)
- Require status checks
- No direct pushes
- No force pushes

### `develop`
- Require PR reviews (1)
- Require status checks
- No force pushes

## CI/CD Pipeline

### On Push to Feature Branch
1. Lint (ruff)
2. Unit tests
3. Contract tests

### On PR to Develop
1. All above +
2. Integration tests
3. Coverage report

### On Merge to Main
1. All above +
2. E2E smoke tests
3. Build artifacts

## Release Process

### Versioning
Semantic versioning: `MAJOR.MINOR.PATCH`
- MAJOR: Breaking changes
- MINOR: New features (backward compatible)
- PATCH: Bug fixes

### Tags
```
v0.1.0-phase0
v0.2.0-phase1-slice1
v1.0.0
```

### Release Notes
Auto-generated from commit messages using conventional commits.

## Security

### Secrets Management
- Use `.env` for local development
- Use GitHub Secrets for CI/CD
- Never commit secrets

### Pre-commit Hooks
```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    hooks:
      - id: detect-private-key
      - id: check-added-large-files
        args: ['--maxkb=500']
```

## Issue Templates

### Bug Report
```markdown
## Bug Description
Clear description of the bug.

## Steps to Reproduce
1. Step one
2. Step two

## Expected Behavior
What should happen.

## Actual Behavior
What actually happens.

## Environment
- OS:
- Python:
- Database:
```

### Feature Request
```markdown
## Feature Description
What feature do you want?

## Use Case
Why is this needed?

## Proposed Solution
How might this work?

## Alternatives Considered
Other approaches thought about.
```
