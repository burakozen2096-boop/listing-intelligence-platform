"""Prompt templates for AI insight generation.

These templates are designed to work with curated metrics data only,
following governance rules that prohibit AI access to raw scraped content.
"""

from dataclasses import dataclass
from typing import Any


@dataclass
class PromptTemplates:
    """Collection of prompt templates for market analysis."""
    
    MARKET_SUMMARY = """You are a real estate market analyst. Analyze the following market summary data and provide insights.

## Market Data
{market_data}

## Instructions
1. Identify key trends in pricing and inventory
2. Highlight any notable patterns by district
3. Provide actionable insights for potential buyers/investors
4. Keep the analysis concise (3-5 key points)

Respond in markdown format."""

    PRICE_TREND = """Analyze the following price trend data for the Istanbul housing market.

## Price Data
{price_data}

## Instructions
1. Describe the overall price trajectory
2. Identify any price anomalies or outliers
3. Compare price per square meter across districts
4. Suggest which districts offer best value

Respond in markdown format with clear sections."""

    QUALITY_ASSESSMENT = """Review the following data quality metrics and provide an assessment.

## Quality Metrics
{quality_data}

## Instructions
1. Summarize the overall data quality status
2. Identify any concerning quality issues
3. Recommend actions to improve data quality
4. Rate the data reliability (High/Medium/Low)

Respond in markdown format."""

    INVESTMENT_OPPORTUNITY = """Based on the market data, identify potential investment opportunities.

## Market Summary
{market_data}

## Price Trends
{price_data}

## Instructions
1. Identify undervalued districts based on price per m²
2. Highlight areas with high inventory (buyer's market)
3. Note any districts with unusual price movements
4. Provide 3 specific investment recommendations

Respond in markdown format with clear recommendations."""

    @classmethod
    def format_market_summary(cls, data: dict[str, Any]) -> str:
        """Format market summary data for prompts."""
        lines = []
        for key, value in data.items():
            if isinstance(value, float):
                lines.append(f"- **{key}**: {value:,.2f}")
            elif isinstance(value, int):
                lines.append(f"- **{key}**: {value:,}")
            else:
                lines.append(f"- **{key}**: {value}")
        return "\n".join(lines)
    
    @classmethod
    def format_district_data(cls, districts: list[dict]) -> str:
        """Format district-level data for prompts."""
        if not districts:
            return "No district data available."
        
        lines = ["| District | Listings | Avg Price | Avg Price/m² |"]
        lines.append("|----------|----------|-----------|--------------|")
        
        for d in districts[:10]:  # Limit to top 10
            lines.append(
                f"| {d.get('district', 'N/A')} | "
                f"{d.get('listing_count', 0):,} | "
                f"₺{d.get('avg_price', 0):,.0f} | "
                f"₺{d.get('avg_price_per_m2', 0):,.0f} |"
            )
        
        return "\n".join(lines)
    
    @classmethod
    def format_quality_data(cls, quality: dict[str, Any]) -> str:
        """Format quality metrics for prompts."""
        return f"""- **Quality Score**: {quality.get('quality_score', 'N/A')}/100
- **Null Rate (Price)**: {quality.get('null_rate_price', 0):.1%}
- **Null Rate (Area)**: {quality.get('null_rate_area', 0):.1%}
- **Uniqueness Rate**: {quality.get('uniqueness_rate', 1):.1%}
- **Status**: {'Passing' if quality.get('is_passing', False) else 'Failing'}"""
