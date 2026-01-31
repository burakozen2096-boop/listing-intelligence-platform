"""AI Insight Agent module.

This module provides AI-powered analysis of curated market data.
Per governance rules, the AI agent:
- Reads ONLY curated metrics tables (not raw data)
- Never accesses raw HTML or scraped text payloads
- Saves outputs as run-linked markdown artifacts
"""

from cmi.ai.agent import InsightAgent
from cmi.ai.prompts import PromptTemplates

__all__ = ["InsightAgent", "PromptTemplates"]
