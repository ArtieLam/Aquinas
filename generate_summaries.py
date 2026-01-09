#!/usr/bin/env python3
"""
Experiment with different prompting strategies for generating structured chapter summaries
"""

import anthropic
import os
from pathlib import Path
import json

# Initialize Claude client
client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

def read_chapter(chapter_num: int) -> str:
    """Read chapter text from file"""
    chapter_file = Path(f"chapters/chapter_{chapter_num}.txt")
    if not chapter_file.exists():
        raise FileNotFoundError(f"Chapter file not found: {chapter_file}")
    return chapter_file.read_text(encoding='utf-8')


# ============================================================
# PROMPTING STRATEGY 1: Hierarchical Structure Detection
# ============================================================
PROMPT_STRATEGY_1 = """You are analyzing a book chapter to create a structured summary.

First, identify the internal structure of this chapter:
1. Detect section breaks (look for formatting changes, special characters like "...", indentation changes, topic shifts)
2. Identify the main sections and their boundaries
3. Create a hierarchical outline

Then, for each section, provide:
- Section title (create one if not explicitly stated)
- Key points (3-5 bullet points)
- Main argument or thesis

Chapter text:
{chapter_text}

Return your analysis as a JSON object with this structure:
{{
  "chapter_title": "Title of the chapter",
  "overview": "2-3 sentence overview of the entire chapter",
  "sections": [
    {{
      "section_number": 1,
      "title": "Section title",
      "page_range": "estimated page range",
      "key_points": ["point 1", "point 2", "point 3"],
      "main_argument": "1-2 sentence summary"
    }}
  ],
  "conclusion": "Overall takeaway from the chapter"
}}"""


# ============================================================
# PROMPTING STRATEGY 2: Thematic Analysis
# ============================================================
PROMPT_STRATEGY_2 = """Analyze this book chapter by identifying major themes and arguments.

Chapter text:
{chapter_text}

Provide a structured summary focusing on:
1. Main thesis: What is the central argument?
2. Supporting themes: What are the 3-5 major themes explored?
3. Evidence & examples: What key examples or data support the thesis?
4. Narrative arc: How does the chapter flow from beginning to end?
5. Key quotes: Identify 2-3 memorable or significant quotes

Return as JSON:
{{
  "chapter_title": "Title",
  "main_thesis": "Central argument in 2-3 sentences",
  "themes": [
    {{
      "theme": "Theme name",
      "description": "How this theme is explored",
      "significance": "Why it matters"
    }}
  ],
  "evidence_and_examples": ["example 1", "example 2"],
  "narrative_arc": {{
    "opening": "How chapter begins",
    "development": "How argument develops",
    "conclusion": "How it concludes"
  }},
  "key_quotes": ["quote 1", "quote 2"]
}}"""


# ============================================================
# PROMPTING STRATEGY 3: Progressive Summarization (Layers)
# ============================================================
PROMPT_STRATEGY_3 = """Create a multi-layered summary of this chapter, allowing readers to choose their level of detail.

Chapter text:
{chapter_text}

Provide summaries at three levels of detail:
1. TL;DR (1-2 sentences): The absolute essence
2. Executive Summary (1 paragraph): Main points for quick understanding
3. Detailed Summary (multiple paragraphs): Comprehensive overview with subsections

Also identify:
- Key concepts and definitions
- Important names, places, or events mentioned
- Questions raised by the chapter
- Connections to broader themes

Return as JSON:
{{
  "chapter_title": "Title",
  "tldr": "1-2 sentence summary",
  "executive_summary": "1 paragraph summary",
  "detailed_summary": {{
    "introduction": "Opening section summary",
    "body_sections": [
      {{"section": "Section name", "summary": "Section summary"}}
    ],
    "conclusion": "Closing section summary"
  }},
  "key_concepts": ["concept 1", "concept 2"],
  "important_references": ["reference 1", "reference 2"],
  "questions_raised": ["question 1", "question 2"],
  "broader_connections": "How this connects to larger themes"
}}"""


# ============================================================
# PROMPTING STRATEGY 4: Comparative & Critical Analysis
# ============================================================
PROMPT_STRATEGY_4 = """Analyze this chapter with a critical lens, identifying both what the author argues and how they argue it.

Chapter text:
{chapter_text}

Provide:
1. Author's argument: What is being claimed?
2. Rhetorical strategies: How does the author persuade?
3. Evidence quality: What types of evidence are used?
4. Assumptions: What underlying assumptions does the argument rest on?
5. Counterarguments: What opposing views might exist?
6. Structural analysis: How is the chapter organized?

Return as JSON:
{{
  "chapter_title": "Title",
  "authors_argument": {{
    "main_claim": "Primary claim",
    "supporting_claims": ["claim 1", "claim 2"]
  }},
  "rhetorical_strategies": ["strategy 1", "strategy 2"],
  "evidence_types": {{
    "statistical": "description of statistical evidence",
    "anecdotal": "description of anecdotal evidence",
    "expert_citations": "description of expert citations",
    "historical": "description of historical evidence"
  }},
  "underlying_assumptions": ["assumption 1", "assumption 2"],
  "potential_counterarguments": ["counterargument 1", "counterargument 2"],
  "chapter_structure": {{
    "organization_type": "chronological/thematic/comparative/etc",
    "flow": "How ideas connect"
  }}
}}"""


def generate_summary(chapter_text: str, prompt_template: str, strategy_name: str) -> dict:
    """Generate summary using Claude API"""
    print(f"\n{'='*60}")
    print(f"Generating summary using: {strategy_name}")
    print(f"{'='*60}")

    prompt = prompt_template.format(chapter_text=chapter_text)

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4000,
        temperature=0.3,  # Lower temperature for more consistent structure
        messages=[
            {"role": "user", "content": prompt}
        ]
    )

    result_text = response.content[0].text.strip()

    # Try to extract JSON
    if "```json" in result_text:
        result_text = result_text.split("```json")[1].split("```")[0].strip()
    elif "```" in result_text:
        result_text = result_text.split("```")[1].split("```")[0].strip()

    try:
        summary = json.loads(result_text)
        print(f"✓ Successfully generated {strategy_name}")
        return summary
    except json.JSONDecodeError as e:
        print(f"✗ JSON parsing error for {strategy_name}: {e}")
        print(f"Raw response: {result_text[:500]}")
        return {"error": "Could not parse JSON", "raw_response": result_text}


def save_summary(summary: dict, strategy_name: str, chapter_num: int):
    """Save summary to file"""
    output_dir = Path("summaries")
    output_dir.mkdir(exist_ok=True)

    filename = f"chapter_{chapter_num}_{strategy_name.lower().replace(' ', '_')}.json"
    output_file = output_dir / filename

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(f"  Saved to: {output_file}")


def main():
    """Run all prompting strategies on both chapters"""

    strategies = [
        ("Strategy 1: Hierarchical Structure", PROMPT_STRATEGY_1),
        ("Strategy 2: Thematic Analysis", PROMPT_STRATEGY_2),
        ("Strategy 3: Progressive Summarization", PROMPT_STRATEGY_3),
        ("Strategy 4: Critical Analysis", PROMPT_STRATEGY_4),
    ]

    # For demonstration, we'll run on Introduction and Chapter 1
    # Introduction is in chapter_1.txt, Chapter 1 is in chapter_2.txt
    chapters_to_process = [
        (1, "Introduction"),
        (2, "Chapter 1: Engineers vs. Lawyers")
    ]

    print("="*60)
    print("CHAPTER SUMMARY GENERATION EXPERIMENT")
    print("="*60)
    print("\nThis script will test 4 different prompting strategies")
    print("on 2 chapters to help you decide which approach works best.\n")

    for chapter_num, chapter_name in chapters_to_process:
        print(f"\n{'#'*60}")
        print(f"Processing: {chapter_name}")
        print(f"{'#'*60}")

        try:
            chapter_text = read_chapter(chapter_num)
            print(f"✓ Loaded chapter ({len(chapter_text):,} characters)")

            # Limit text to avoid token limits
            if len(chapter_text) > 30000:
                print(f"  Truncating to 30,000 characters for processing...")
                chapter_text = chapter_text[:30000] + "\n\n[... text truncated for API limits ...]"

            for strategy_name, prompt_template in strategies:
                summary = generate_summary(chapter_text, prompt_template, strategy_name)
                save_summary(summary, strategy_name, chapter_num)

        except Exception as e:
            print(f"✗ Error processing chapter {chapter_num}: {e}")
            import traceback
            traceback.print_exc()

    print("\n" + "="*60)
    print("EXPERIMENT COMPLETE")
    print("="*60)
    print("\nSummaries saved in the 'summaries/' directory")
    print("Review the JSON files to compare different approaches.")
    print("\nRecommended next steps:")
    print("1. Review each strategy's output")
    print("2. Identify which format is most useful for your needs")
    print("3. Customize the winning strategy for your workflow")


if __name__ == "__main__":
    main()
