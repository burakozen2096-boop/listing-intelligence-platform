"""AI Insight Agent for market analysis.

This agent generates insights from curated metrics only.
It does NOT access raw scraped data (per governance rules).
"""

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Protocol
from uuid import UUID, uuid4

from cmi.ai.prompts import PromptTemplates
from cmi.config import get_settings
from cmi.db.connect import get_connection_context

logger = logging.getLogger(__name__)


class LLMClient(Protocol):
    """Protocol for LLM client implementations."""
    
    def generate(self, prompt: str) -> str:
        """Generate a response from the LLM."""
        ...


@dataclass
class MockLLMClient:
    """Mock LLM client for testing and development."""
    
    def generate(self, prompt: str) -> str:
        """Return a placeholder response."""
        return """## Market Analysis (Mock Response)

This is a placeholder response from the mock LLM client.
To enable real AI insights, configure an LLM provider:

1. **Local**: Set up Ollama with a model like llama2 or mistral
2. **API**: Configure OpenAI or Anthropic API keys

### Key Observations
- Market data analysis would appear here
- District comparisons would be included
- Investment recommendations would follow

*Note: Replace MockLLMClient with a real implementation for production use.*
"""


@dataclass
class InsightReport:
    """A generated insight report."""
    
    report_id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=datetime.now)
    report_type: str = "market_summary"
    run_id: UUID | None = None
    content: str = ""
    metadata: dict = field(default_factory=dict)
    
    def save(self, output_dir: Path | None = None) -> Path:
        """Save report as markdown file."""
        if output_dir is None:
            output_dir = get_settings().project_root / "reports" / "insights"
        
        output_dir.mkdir(parents=True, exist_ok=True)
        
        filename = f"{self.created_at.strftime('%Y%m%d_%H%M%S')}_{self.report_type}.md"
        filepath = output_dir / filename
        
        # Build full report with metadata header
        header = f"""---
report_id: {self.report_id}
report_type: {self.report_type}
created_at: {self.created_at.isoformat()}
run_id: {self.run_id or 'N/A'}
---

"""
        filepath.write_text(header + self.content, encoding="utf-8")
        logger.info(f"Saved insight report to {filepath}")
        return filepath


class InsightAgent:
    """AI agent for generating market insights.
    
    This agent follows governance rules:
    - Reads only curated metrics (not raw data)
    - Never accesses raw HTML or scraped payloads
    - Saves outputs as markdown artifacts
    """
    
    def __init__(self, llm_client: LLMClient | None = None):
        """Initialize the insight agent.
        
        Args:
            llm_client: LLM client for generation. Uses MockLLMClient if None.
        """
        self.llm = llm_client or MockLLMClient()
        self.templates = PromptTemplates()
    
    def get_market_summary(self) -> dict[str, Any]:
        """Fetch curated market summary from database."""
        query = """
            SELECT 
                COUNT(DISTINCT listing_id) as total_listings,
                AVG(price) as avg_price,
                AVG(price_per_m2) as avg_price_per_m2,
                AVG(area_m2) as avg_area,
                MIN(price) as min_price,
                MAX(price) as max_price
            FROM staging.stg_raw_events
            WHERE price IS NOT NULL AND price > 0
        """
        
        try:
            with get_connection_context() as conn:
                with conn.cursor() as cur:
                    cur.execute(query)
                    row = cur.fetchone()
                    if row:
                        return {
                            "total_listings": row[0] or 0,
                            "avg_price": row[1] or 0,
                            "avg_price_per_m2": row[2] or 0,
                            "avg_area": row[3] or 0,
                            "min_price": row[4] or 0,
                            "max_price": row[5] or 0,
                        }
        except Exception as e:
            logger.warning(f"Could not fetch market summary: {e}")
        
        return {}
    
    def get_district_summary(self) -> list[dict[str, Any]]:
        """Fetch district-level summary from database."""
        query = """
            SELECT 
                district,
                COUNT(*) as listing_count,
                AVG(price) as avg_price,
                AVG(price_per_m2) as avg_price_per_m2
            FROM staging.stg_raw_events
            WHERE district IS NOT NULL AND price IS NOT NULL AND price > 0
            GROUP BY district
            ORDER BY listing_count DESC
            LIMIT 15
        """
        
        try:
            with get_connection_context() as conn:
                with conn.cursor() as cur:
                    cur.execute(query)
                    return [
                        {
                            "district": row[0],
                            "listing_count": row[1],
                            "avg_price": row[2] or 0,
                            "avg_price_per_m2": row[3] or 0,
                        }
                        for row in cur.fetchall()
                    ]
        except Exception as e:
            logger.warning(f"Could not fetch district summary: {e}")
        
        return []
    
    def generate_market_report(self, run_id: UUID | None = None) -> InsightReport:
        """Generate a comprehensive market analysis report."""
        # Fetch curated data (not raw)
        market_data = self.get_market_summary()
        district_data = self.get_district_summary()
        
        # Format data for prompt
        market_text = self.templates.format_market_summary(market_data)
        district_text = self.templates.format_district_data(district_data)
        
        # Build prompt
        prompt = self.templates.MARKET_SUMMARY.format(
            market_data=f"{market_text}\n\n### By District\n{district_text}"
        )
        
        # Generate insight
        content = self.llm.generate(prompt)
        
        return InsightReport(
            report_type="market_summary",
            run_id=run_id,
            content=content,
            metadata={
                "market_data": market_data,
                "district_count": len(district_data),
            }
        )
    
    def generate_quality_report(self, quality_data: dict[str, Any]) -> InsightReport:
        """Generate a data quality assessment report."""
        quality_text = self.templates.format_quality_data(quality_data)
        
        prompt = self.templates.QUALITY_ASSESSMENT.format(
            quality_data=quality_text
        )
        
        content = self.llm.generate(prompt)
        
        return InsightReport(
            report_type="quality_assessment",
            run_id=quality_data.get("run_id"),
            content=content,
            metadata={"quality_score": quality_data.get("quality_score")},
        )
