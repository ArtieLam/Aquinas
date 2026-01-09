#!/usr/bin/env python3
"""
Smart Chapter Summarizer - Adaptive prompting with manual override
Best of both worlds: automatic adaptation + manual control when needed
"""

import anthropic
import os
from pathlib import Path
import json
from typing import Optional, List

client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))


# ============================================================
# ADAPTIVE SMART PROMPT (Default)
# ============================================================
ADAPTIVE_PROMPT = """You are an expert at creating structured book chapter summaries.

Your task: Analyze this chapter and create the MOST USEFUL summary by intelligently combining these approaches:

**Strategy 1: Hierarchical Structure**
- Detect section breaks (look for "...", spacing, topic shifts, formatting changes)
- Create outline with section titles
- Identify page ranges

**Strategy 2: Thematic Analysis**
- Main thesis and supporting claims
- Key themes with descriptions
- Evidence and examples
- Narrative arc

**Strategy 3: Progressive Summarization**
- TL;DR (1-2 sentences)
- Executive summary (1 paragraph)
- Detailed summary with subsections

**Strategy 4: Critical Analysis**
- Rhetorical strategies
- Types of evidence used
- Underlying assumptions
- Potential counterarguments

**ADAPTIVE RULES:**
1. If chapter has clear sections/structure → prioritize Hierarchical
2. If chapter is argument-heavy → include Thematic + Critical elements
3. If chapter is narrative/story-driven → emphasize Progressive layers
4. ALWAYS include: TL;DR, key concepts, and questions raised

**Chapter Text:**
{chapter_text}

**Return JSON with this FLEXIBLE structure:**
```json
{{
  "chapter_title": "...",
  "tldr": "1-2 sentences",
  "executive_summary": "1 paragraph",

  // Include if structure detected:
  "sections": [
    {{
      "title": "...",
      "page_range": "...",
      "summary": "...",
      "key_points": ["...", "..."]
    }}
  ],

  // Include if themes are prominent:
  "main_thesis": "...",
  "themes": [
    {{
      "theme": "...",
      "description": "...",
      "significance": "..."
    }}
  ],

  // Include if argument/rhetoric is notable:
  "rhetorical_strategies": ["...", "..."],
  "evidence_types": {{"statistical": "...", "anecdotal": "...", "expert": "..."}},
  "assumptions": ["...", "..."],

  // ALWAYS include these:
  "key_concepts": ["concept 1", "concept 2"],
  "important_references": ["reference 1", "reference 2"],
  "questions_raised": ["question 1", "question 2"],
  "broader_connections": "How this connects to larger themes"
}}
```

**Important:** Only include sections that add value. Omit sections if not applicable.
"""


# ============================================================
# FOCUSED PROMPT TEMPLATES (For Manual Override)
# ============================================================
FOCUSED_PROMPTS = {
    "hierarchical": """Analyze this chapter to detect its internal structure.

Focus on:
- Section breaks (look for "...", spacing changes, topic shifts)
- Hierarchical organization
- Page ranges for each section
- Key points per section

Chapter: {chapter_text}

Return JSON:
{{
  "chapter_title": "...",
  "overview": "2-3 sentences",
  "sections": [
    {{"title": "...", "page_range": "...", "key_points": ["..."], "summary": "..."}}
  ],
  "key_concepts": ["..."],
  "questions_raised": ["..."]
}}""",

    "thematic": """Analyze the themes and arguments in this chapter.

Focus on:
- Main thesis and supporting claims
- Major themes explored
- Evidence and examples
- Narrative arc

Chapter: {chapter_text}

Return JSON with thesis, themes array, evidence, and narrative structure.""",

    "progressive": """Create a multi-layered summary of this chapter.

Provide:
- TL;DR (1-2 sentences)
- Executive Summary (1 paragraph)
- Detailed summary (with subsections)
- Key concepts
- Questions raised

Chapter: {chapter_text}

Return JSON with progressive detail levels.""",

    "critical": """Critically analyze how this chapter makes its argument.

Focus on:
- Author's claims
- Rhetorical strategies
- Evidence quality and types
- Underlying assumptions
- Potential counterarguments
- Chapter structure

Chapter: {chapter_text}

Return JSON with critical analysis elements.""",

    "all": """Create a COMPREHENSIVE summary using ALL four strategies:
1. Hierarchical structure detection
2. Thematic analysis
3. Progressive summarization (TL;DR → detailed)
4. Critical analysis

Chapter: {chapter_text}

Return complete JSON with all elements from all strategies."""
}


def generate_summary(
    chapter_text: str,
    strategy: str = "adaptive",
    model: str = "claude-sonnet-4-20250514",
    temperature: float = 0.3
) -> dict:
    """
    Generate chapter summary with specified strategy

    Args:
        chapter_text: The chapter content
        strategy: One of "adaptive", "hierarchical", "thematic", "progressive", "critical", "all"
        model: Claude model to use
        temperature: 0.0-1.0 (lower = more consistent, higher = more creative)

    Returns:
        Dictionary with structured summary
    """
    # Select prompt template
    if strategy == "adaptive":
        prompt_template = ADAPTIVE_PROMPT
        print(f"📊 Using ADAPTIVE strategy (Claude will choose best approach)")
    elif strategy in FOCUSED_PROMPTS:
        prompt_template = FOCUSED_PROMPTS[strategy]
        print(f"🎯 Using FOCUSED strategy: {strategy.upper()}")
    else:
        raise ValueError(f"Unknown strategy: {strategy}. Use 'adaptive' or one of: {list(FOCUSED_PROMPTS.keys())}")

    # Truncate if too long
    if len(chapter_text) > 30000:
        print(f"⚠️  Chapter too long ({len(chapter_text):,} chars), truncating to 30,000")
        chapter_text = chapter_text[:30000] + "\n\n[... truncated for API limits ...]"

    prompt = prompt_template.format(chapter_text=chapter_text)

    print(f"🤖 Generating summary with {model} (temp={temperature})...")

    response = client.messages.create(
        model=model,
        max_tokens=4000,
        temperature=temperature,
        messages=[{"role": "user", "content": prompt}]
    )

    result_text = response.content[0].text.strip()

    # Extract JSON
    if "```json" in result_text:
        result_text = result_text.split("```json")[1].split("```")[0].strip()
    elif "```" in result_text:
        result_text = result_text.split("```")[1].split("```")[0].strip()

    try:
        summary = json.loads(result_text)
        print("✅ Summary generated successfully")
        return summary
    except json.JSONDecodeError as e:
        print(f"❌ JSON parsing error: {e}")
        print(f"Raw response preview: {result_text[:500]}")
        return {"error": "JSON parse failed", "raw": result_text}


def save_summary(summary: dict, output_file: str):
    """Save summary to JSON file"""
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(f"💾 Saved to: {output_path}")


def main():
    """Example usage with different strategies"""
    import sys

    if len(sys.argv) < 2:
        print("""
Smart Chapter Summarizer
========================

Usage:
  python smart_summarizer.py <chapter_file> [strategy] [output_file]

Strategies:
  adaptive      - Let Claude choose best approach (DEFAULT)
  hierarchical  - Focus on structure detection
  thematic      - Focus on themes and arguments
  progressive   - Focus on layered summaries
  critical      - Focus on critical analysis
  all           - Use all strategies comprehensively

Examples:
  python smart_summarizer.py chapters/chapter_1.txt
  python smart_summarizer.py chapters/chapter_1.txt hierarchical
  python smart_summarizer.py chapters/chapter_2.txt adaptive summaries/ch2.json
  python smart_summarizer.py chapters/chapter_1.txt all
        """)
        sys.exit(1)

    chapter_file = sys.argv[1]
    strategy = sys.argv[2] if len(sys.argv) > 2 else "adaptive"
    output_file = sys.argv[3] if len(sys.argv) > 3 else f"summaries/{Path(chapter_file).stem}_{strategy}.json"

    # Read chapter
    print(f"\n📖 Reading: {chapter_file}")
    chapter_text = Path(chapter_file).read_text(encoding='utf-8')
    print(f"   Length: {len(chapter_text):,} characters\n")

    # Generate summary
    summary = generate_summary(chapter_text, strategy=strategy)

    # Save
    if "error" not in summary:
        save_summary(summary, output_file)
        print(f"\n✨ Done! Review your summary at: {output_file}\n")
    else:
        print(f"\n❌ Failed to generate summary\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
