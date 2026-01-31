# Project Rules

> **IMMUTABLE**: These rules cannot be changed without explicit user approval in chat.

## Legal & Ethical Rules

### Rule 1: Public Access Only
Scrape only publicly accessible pages. No authentication required content.

### Rule 2: No Bypass Mechanisms
- No login automation
- No captcha bypass
- No paywall circumvention
- No anti-bot reverse engineering

### Rule 3: Polite Scraping
- Strict rate limits (minimum 2 seconds between requests)
- Exponential backoff on failures
- Configurable timeouts
- Response caching to minimize redundant requests

### Rule 4: No Raw Data in Git
**NEVER** commit:
- Real scraped datasets
- Raw HTML responses
- Any data that could contain PII

## Data Safety Rules

### Rule 5: No PII Storage
- No storage of personally identifiable information
- No publication of seller contact details
- Anonymize or exclude any personal data

### Rule 6: Public Repository Safety
Repository must remain safe to be public at all times.
- No secrets in code
- No API keys committed
- No sensitive configuration

## Engineering Rules

### Rule 7: Append-Only Raw Layer
Raw layer uses INSERT only. Never UPDATE or DELETE raw records.

### Rule 8: Run Metadata
Every ingestion run must have:
- `run_id` (UUID)
- `fetched_at` (timestamp)
- `source_url` (origin URL)
- `payload_hash` (SHA-256)
- `domain` (e.g., "sahibinden")
- `entity_type` (e.g., "housing_sale")

### Rule 9: Idempotent Pipelines
- Same input → same output
- Re-runs must not create duplicates
- Hash-based deduplication

### Rule 10: SCD Type 2 for Attributes
Changing attributes tracked with:
- `valid_from` timestamp
- `valid_to` timestamp (NULL = current)
- `is_current` flag

### Rule 11: Snapshot-Based Facts
Point-in-time facts captured per run:
- Price at time of scrape
- Availability status
- View counts (if available)

### Rule 12: Config-Driven Filters
All scraping filters must be:
- Defined in configuration files
- Versioned as "filter profiles"
- Reproducible for regression testing

## Change Control

### Rule 13: AI Modification Restriction
The AI assistant cannot modify these rules without explicit user approval in the chat conversation.

---

## Rule Enforcement

These rules are enforced through:
1. **Code review** - PR checks for rule compliance
2. **Automated tests** - Contract tests for metadata presence
3. **Pre-commit hooks** - Prevent secrets/data commits
4. **CI/CD gates** - Block non-compliant merges

## Exceptions

Any exception to these rules requires:
1. Written justification in chat
2. Explicit user approval
3. Documentation in `memory_bank/02_ARCHITECTURE_DECISIONS.md`
4. Time-bound scope (if temporary)
