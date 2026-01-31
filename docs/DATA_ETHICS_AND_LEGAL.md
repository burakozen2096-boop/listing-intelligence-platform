# Data Ethics and Legal Compliance

## Overview

This document outlines the ethical principles and legal considerations governing data collection, storage, and use within the Listing Intelligence Platform.

## Core Principles

### 1. Transparency
- All data sources are publicly documented
- Collection methods are open and auditable
- No deceptive practices or hidden scraping

### 2. Respect for Source
- Honor robots.txt directives
- Implement polite rate limiting
- Minimize server load impact
- Cache responses to reduce redundant requests

### 3. Data Minimization
- Collect only necessary fields
- Exclude personal identifiers
- No storage of contact information

### 4. Purpose Limitation
- Data used only for analytics and portfolio demonstration
- No commercial resale of scraped data
- No user profiling or tracking

## Legal Compliance

### Public Data Only
All scraped data must be:
- Publicly accessible without authentication
- Viewable by any visitor to the website
- Not behind paywalls or login walls

### Prohibited Actions
- **No login bypass**: Never automate login processes
- **No captcha solving**: Never circumvent captcha challenges
- **No paywall access**: Never access paid content
- **No anti-bot evasion**: Never reverse-engineer protection systems

### Terms of Service
While ToS enforcement varies by jurisdiction, we:
- Review ToS of target sites
- Document any relevant restrictions
- Err on the side of caution
- Respect explicit scraping prohibitions

## Rate Limiting Policy

### Default Limits
| Parameter | Value | Rationale |
|-----------|-------|-----------|
| Request delay | 2+ seconds | Minimize server impact |
| Max concurrent | 1 | Sequential requests only |
| Daily cap | 1000 requests | Reasonable for analysis |
| Retry delay | Exponential | 5s, 10s, 20s, 40s |
| Max retries | 3 | Fail gracefully |

### Adaptive Behavior
- Increase delay on 429 responses
- Back off on server errors
- Respect Retry-After headers
- Stop on repeated failures

## PII Handling

### What is PII?
Personally Identifiable Information includes:
- Names
- Phone numbers
- Email addresses
- Physical addresses (of individuals)
- Photos of people
- Any data that could identify a specific person

### Our Approach
| Data Type | Action |
|-----------|--------|
| Seller names | **EXCLUDE** |
| Phone numbers | **EXCLUDE** |
| Email addresses | **EXCLUDE** |
| Listing addresses | **ANONYMIZE** to district level |
| Agent photos | **EXCLUDE** |

### Technical Safeguards
- Parser explicitly skips PII fields
- No PII columns in schema
- Pre-commit hooks scan for patterns
- Code review checklist includes PII check

## Data Retention

### Raw Data
- Stored in append-only raw layer
- No modification or deletion
- Retention: Duration of project

### Processed Data
- Derived from raw with transformations
- May be regenerated from raw
- Subject to same ethical constraints

### Reporting Data
- Aggregated statistics only
- No individual listing exposure
- Safe for public sharing

## Repository Safety

### Git Hygiene
**Never commit**:
- Real scraped HTML
- Real listing datasets
- API keys or secrets
- Database dumps

### .gitignore
```gitignore
# Data files
*.csv
*.json
*.html
data/
raw_data/

# Secrets
.env
*.pem
*.key

# Database
*.db
*.sqlite
```

### Pre-commit Checks
- Large file detection (>500KB)
- Secret scanning
- PII pattern matching

## Incident Response

### If PII is Accidentally Collected
1. **Stop** ingestion immediately
2. **Delete** affected records
3. **Document** incident in memory_bank
4. **Review** parser to prevent recurrence
5. **Audit** existing data

### If Rate Limit Causes Issues
1. **Stop** all requests
2. **Increase** delay parameters
3. **Document** incident
4. **Resume** with conservative settings

## Ethical Review Checklist

Before each phase, verify:

- [ ] Data source is publicly accessible
- [ ] No authentication required
- [ ] Rate limits are configured
- [ ] PII fields are excluded
- [ ] robots.txt is respected
- [ ] ToS reviewed (if available)
- [ ] No secrets in code
- [ ] No raw data in git

## Resources

### Relevant Laws & Regulations
- GDPR (EU) - General Data Protection Regulation
- KVKK (Turkey) - Personal Data Protection Law
- CFAA (US) - Computer Fraud and Abuse Act

### Further Reading
- [Web Scraping Best Practices](https://www.scrapehero.com/how-to-prevent-getting-blacklisted-while-scraping/)
- [Ethical Web Scraping](https://towardsdatascience.com/ethics-in-web-scraping-b96b18136f01)
- [robots.txt Specification](https://www.robotstxt.org/)

## Sign-off

This ethics policy is binding for all contributors to the project.
Violations should be reported and addressed immediately.
