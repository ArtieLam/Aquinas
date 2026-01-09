#!/usr/bin/env python3
"""
Chapter Summarizer - Generate structured summaries from book chapters
"""

import anthropic
import os
from pathlib import Path
import json
import sys


# ============================================================
# API KEY CONFIGURATION
# ============================================================
# Option 1: Set environment variable (recommended for security)
#   export ANTHROPIC_API_KEY="your-key-here"
#
# Option 2: Set directly here (easier but less secure)
#   API_KEY = "your-key-here"
#
# The script will try environment variable first, then fall back to direct setting

API_KEY = os.environ.get("ANTHROPIC_API_KEY")  # Try environment first
# API_KEY = "your-key-here"  # Uncomment and add your key here if not using environment variable

if not API_KEY:
    print("❌ Error: ANTHROPIC_API_KEY not set")
    print("\nSet your API key using one of these methods:")
    print("  1. Environment variable (recommended):")
    print("     export ANTHROPIC_API_KEY='your-key-here'")
    print("  2. Edit this file and uncomment line 20:")
    print("     API_KEY = 'your-key-here'")
    sys.exit(1)

client = anthropic.Anthropic(api_key=API_KEY)


# ============================================================
# YOUR REFINED PROMPT
# ============================================================
CHAPTER_SUMMARY_PROMPT = """You are analyzing a book chapter to create a structured summary.

First, identify the internal structure of this chapter:
1. Detect section breaks (look for formatting changes, special characters like "...", indentation changes, topic shifts)
2. Identify the main sections and their boundaries
3. Create a hierarchical outline

Then, for each section, provide:
- Section title (create one if not explicitly stated)
- Main argument or thesis. A max 2-line summary stating its argument
- Key concepts and definitions. These concepts should be what the analysis centres on.
- Key points and main questions raised by the chapter (3-5 bullet points)
- Evidence & examples: What key examples or data support the thesis?
- Key quotes: Identify 2-3 memorable or significant quotes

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
      "main_argument": "1-2 sentence summary",
      "key_concepts": ["concept 1", "concept 2"],
      "key_points": ["point 1", "point 2", "point 3"],
      "questions_raised": ["question 1", "question 2"],
      "evidence_and_examples": ["example 1", "example 2"],
      "key_quotes": ["quote 1", "quote 2"]
    }}
  ],
  "conclusion": "Overall takeaway from the chapter"
}}"""


def read_chapter(chapter_file: str) -> str:
    """Read chapter text from file"""
    path = Path(chapter_file)
    if not path.exists():
        raise FileNotFoundError(f"Chapter file not found: {chapter_file}")
    return path.read_text(encoding='utf-8')


def generate_summary(
    chapter_text: str,
    model: str = "claude-sonnet-4-20250514",
    temperature: float = 0.3,
    max_tokens: int = 4000
) -> dict:
    """
    Generate structured chapter summary

    Args:
        chapter_text: The chapter content
        model: Claude model to use (sonnet-4 recommended for quality/cost balance)
        temperature: 0.0-1.0 (lower = more consistent, higher = more creative)
        max_tokens: Maximum tokens in response

    Returns:
        Dictionary with structured summary
    """
    # Truncate if too long to avoid token limits
    if len(chapter_text) > 30000:
        print(f"⚠️  Chapter is long ({len(chapter_text):,} chars), truncating to 30,000")
        chapter_text = chapter_text[:30000] + "\n\n[... text truncated for API limits ...]"

    prompt = CHAPTER_SUMMARY_PROMPT.format(chapter_text=chapter_text)

    print(f"🤖 Generating summary with {model} (temperature={temperature})...")

    try:
        response = client.messages.create(
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            messages=[{"role": "user", "content": prompt}]
        )

        result_text = response.content[0].text.strip()

        # Extract JSON from markdown code blocks if present
        if "```json" in result_text:
            result_text = result_text.split("```json")[1].split("```")[0].strip()
        elif "```" in result_text:
            result_text = result_text.split("```")[1].split("```")[0].strip()

        # Parse JSON
        summary = json.loads(result_text)
        print("✅ Summary generated successfully")
        return summary

    except json.JSONDecodeError as e:
        print(f"❌ JSON parsing error: {e}")
        print(f"Raw response preview:\n{result_text[:500]}")
        return {"error": "JSON parse failed", "raw_response": result_text}

    except Exception as e:
        print(f"❌ Error generating summary: {e}")
        return {"error": str(e)}


def save_summary(summary: dict, output_file: str):
    """Save summary to JSON file"""
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(f"💾 Saved to: {output_path}")
    return output_path


def print_summary_preview(summary: dict):
    """Print a nice preview of the summary"""
    if "error" in summary:
        return

    print("\n" + "="*60)
    print(f"📖 {summary.get('chapter_title', 'Chapter Summary')}")
    print("="*60)
    print(f"\n{summary.get('overview', 'N/A')}\n")

    sections = summary.get('sections', [])
    print(f"Found {len(sections)} sections:\n")

    for section in sections:
        print(f"  {section.get('section_number', '?')}. {section.get('title', 'Untitled')}")
        print(f"     {section.get('page_range', 'pages unknown')}")

    print(f"\n💡 Conclusion: {summary.get('conclusion', 'N/A')}\n")
    print("="*60 + "\n")


def main():
    """Main execution"""
    if len(sys.argv) < 2:
        print("""
Chapter Summarizer
==================

Generate structured summaries from book chapters using Claude AI.

Usage:
  python summarize_chapter.py <chapter_file> [output_file]

Examples:
  python summarize_chapter.py chapters/chapter_1.txt
  python summarize_chapter.py chapters/chapter_2.txt summaries/ch2_summary.json

The summary will be saved as JSON with detailed structure including:
- Chapter overview
- Sections with main arguments, key concepts, evidence, and quotes
- Overall conclusion
        """)
        sys.exit(1)

    chapter_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else f"summaries/{Path(chapter_file).stem}_summary.json"

    print("\n" + "="*60)
    print("CHAPTER SUMMARIZER")
    print("="*60 + "\n")

    # Read chapter
    print(f"📖 Reading: {chapter_file}")
    try:
        chapter_text = read_chapter(chapter_file)
        print(f"   Length: {len(chapter_text):,} characters\n")
    except Exception as e:
        print(f"❌ Error reading file: {e}")
        sys.exit(1)

    # Generate summary
    summary = generate_summary(chapter_text)

    # Check for errors
    if "error" in summary:
        print("\n❌ Failed to generate summary")
        if "raw_response" in summary:
            print(f"\nRaw response saved to: {output_file}.error.txt")
            Path(f"{output_file}.error.txt").write_text(summary["raw_response"])
        sys.exit(1)

    # Print preview
    print_summary_preview(summary)

    # Save
    saved_path = save_summary(summary, output_file)

    print(f"✨ Done! Review your summary at:\n   {saved_path}\n")


if __name__ == "__main__":
    main()
