#!/usr/bin/env python3
"""
Improved Flask web interface with:
- Pre-extraction to save tokens
- Accurate token counting
- User approval before API calls
- Beautiful JSON display
"""

from flask import Flask, render_template, request, jsonify, send_file
import os
import json
import logging
import re
from pathlib import Path
from pdf_to_obsidian import PDFProcessor, TOCExtractor, TOCEnhancer, TOCEntry
import anthropic

# Configure logging
logging.basicConfig(
    filename='app.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
console = logging.StreamHandler()
console.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
console.setFormatter(formatter)
logging.getLogger('').addHandler(console)

logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = '/tmp/uploads'
app.config['CHAPTERS_FOLDER'] = '/tmp/chapters'
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB max

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['CHAPTERS_FOLDER'], exist_ok=True)

# Store processing state
processing_state = {}

# Store custom prompts (persisted in memory, could be saved to file)
custom_prompts = {}


# ============================================================
# PROMPT LIBRARY
# ============================================================

PROMPT_LIBRARY = {
    "current": {
        "name": "Current (Enhanced with Overview)",
        "description": "The current prompt with comprehensive chapter overview, section analysis, and signposting preservation",
        "template": """You are analyzing a book chapter to create a structured summary.

First, identify the internal structure of this chapter:
1. Detect section breaks (look for formatting changes, special characters like "...", indentation changes, topic shifts)
2. Identify the main sections and their boundaries
3. Create a hierarchical outline

CRITICAL: Pay special attention to SIGNPOSTING LANGUAGE. Authors use explicit markers to highlight important arguments:
- Numbered points: "There are three key aspects: First, ...; Second, ...; Third, ..."
- Explicit enumeration: "The main arguments are as follows: 1) ..., 2) ..., 3) ..."
- Structural markers: "On the one hand... On the other hand...", "In contrast...", "Moreover...", "Furthermore..."
- Emphasis indicators: "Most importantly...", "The key point is...", "Critically...", "It is essential to note..."
- Summary phrases: "In sum...", "To summarize...", "The central claim is..."

IMPORTANT: There can be MULTIPLE signposted structures within a single section or across sections:
- Example: A section might have "First, second, third" for one argument, then later "First, second, third" for a different argument
- These are SEPARATE structures - preserve each one independently
- Signposting structures typically stay within a chapter but may span multiple sections
- When you find multiple signposted lists, number them or clearly separate them (e.g., "Argument 1 - First:..., Second:...; Argument 2 - First:..., Second:...")

When you encounter signposted structures, PRESERVE THEM EXACTLY in your summary. These are the author's explicit guides to their argument structure and must not be lost or flattened.

CHAPTER OVERVIEW REQUIREMENTS:
After analyzing all sections, you MUST provide a comprehensive chapter overview that:
- Synthesizes the key arguments across ALL sections
- Explains the overall narrative arc: how the chapter flows from beginning to end
- Describes the argumentative arc: how the author builds their case progressively
- Shows how the sections connect and build upon each other
- Identifies the chapter's main thesis and how each section contributes to it
- This should be a substantial paragraph (4-6 sentences), not just a brief summary

Then, for each section, provide:
- Section title (create one if not explicitly stated)
- Main argument or thesis. A max 2-line summary stating its argument
- Key concepts and definitions. These concepts should be what the analysis centres on.
- Key points and main questions raised by the chapter (3-5 bullet points)
  * When the author uses signposting (e.g., "There are three aspects: First... Second... Third..."), preserve this structure
  * If multiple signposted structures exist, preserve ALL of them separately
  * Format as: "First: ...", "Second: ...", "Third: ..." to maintain the author's organization
  * For multiple structures: "Structure 1 - First:..., Second:...; Structure 2 - First:..., Second:..."
- Evidence & examples: What key examples or data support the thesis?
- Key quotes: Identify 2-3 memorable or significant quotes

Chapter text:
{chapter_text}

Return your analysis as a JSON object with this structure:
{{
  "chapter_title": "Title of the chapter",
  "overview": "A comprehensive paragraph (4-6 sentences) that synthesizes all sections, explains the narrative arc (how the chapter flows), the argumentative arc (how the author builds their case), and shows how sections connect to support the main thesis",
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
    },

    "adaptive": {
        "name": "Adaptive Smart Prompt",
        "description": "AI automatically chooses the best approach (hierarchical, thematic, progressive, or critical) based on chapter content",
        "template": """You are an expert at creating structured book chapter summaries.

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
{{
  "chapter_title": "...",
  "tldr": "1-2 sentences",
  "executive_summary": "1 paragraph",
  "sections": [...],
  "main_thesis": "...",
  "themes": [...],
  "key_concepts": ["..."],
  "questions_raised": ["..."]
}}

**Important:** Only include sections that add value. Omit sections if not applicable."""
    },

    "hierarchical": {
        "name": "Hierarchical Structure Focus",
        "description": "Best for chapters with clear sections. Focuses on detecting structure, section breaks, and organization",
        "template": """Analyze this chapter to detect its internal structure.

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
}}"""
    },

    "thematic": {
        "name": "Thematic Analysis",
        "description": "Best for argument-heavy chapters. Focuses on themes, thesis, and evidence",
        "template": """Analyze the themes and arguments in this chapter.

Focus on:
- Main thesis and supporting claims
- Major themes explored
- Evidence and examples
- Narrative arc

Chapter: {chapter_text}

Return JSON with thesis, themes array, evidence, and narrative structure."""
    },

    "progressive": {
        "name": "Progressive Summarization",
        "description": "Multi-layered summary from TL;DR to detailed. Best for complex narrative chapters",
        "template": """Create a multi-layered summary of this chapter.

Provide:
- TL;DR (1-2 sentences)
- Executive Summary (1 paragraph)
- Detailed summary (with subsections)
- Key concepts
- Questions raised

Chapter: {chapter_text}

Return JSON with progressive detail levels."""
    },

    "critical": {
        "name": "Critical Analysis",
        "description": "Analyzes how the chapter makes its argument. Focuses on rhetoric, evidence quality, and assumptions",
        "template": """Critically analyze how this chapter makes its argument.

Focus on:
- Author's claims
- Rhetorical strategies
- Evidence quality and types
- Underlying assumptions
- Potential counterarguments
- Chapter structure

Chapter: {chapter_text}

Return JSON with critical analysis elements."""
    },

    "historical": {
        "name": "Historical Analysis",
        "description": "Optimized for history books: tracks figures, events, causation, and consequences",
        "template": """You are an expert historian analyzing a book chapter. Your task is to extract and organize historical content with emphasis on actors, events, causality, and interpretive debates.

Focus on these key elements:
1. **Historical figures**: Identify key actors, their roles, and what they did (not full biographies)
2. **Event sequences**: Build a chronological timeline with dates as specific as the text allows
3. **Multi-factor causation**: Distinguish between immediate causes (triggers), underlying factors (background conditions), and consequences
4. **Historiographical context**: Note when the author discusses competing historical interpretations or debates
5. **Chains of consequences**: Track both immediate and long-term impacts of events

IMPORTANT GUIDELINES:
- For figures: Include role + actions in THIS chapter's narrative, not comprehensive biography
- For timeline: Only events directly discussed in the chapter, with dates as specific as the text provides (year, month, season, etc.)
- For causation: Clearly separate immediate triggers from underlying structural conditions
- For historiography: Only note debates the author explicitly discusses, don't infer
- For consequences: Track outcomes at multiple timescales if the author discusses them

Chapter to analyze:
{chapter_text}

Return a JSON object with the following structure:
{{
  "chapter_title": "Title of the chapter",
  "overview": "2-3 sentences covering: time period discussed, main events, and the chapter's central historical argument",
  "timeline": [
    {{
      "date": "1789" or "Summer 1789" or "1789-1791" (as specific as text allows),
      "event": "Brief description of what happened",
      "significance": "Why this event matters in the narrative"
    }}
  ],
  "key_figures": [
    {{
      "name": "Person's name",
      "role": "Their position, title, or group affiliation",
      "actions": "What they did in this chapter's events",
      "significance": "Why they mattered to the outcomes discussed"
    }}
  ],
  "sections": [
    {{
      "title": "Section heading or main topic",
      "page_range": "pp. X-Y",
      "narrative_summary": "What happened in this section and why it's important",
      "causal_analysis": {{
        "immediate_causes": ["Direct triggers or precipitating events"],
        "underlying_factors": ["Long-term conditions, structural factors, or background context that made events possible"],
        "consequences": ["Short-term and long-term outcomes, impacts, or results"]
      }},
      "key_arguments": ["The author's analytical claims about this period/event"]
    }}
  ],
  "historiographical_notes": [
    {{
      "debate": "Topic of historical disagreement or competing interpretation",
      "author_position": "What this book/chapter argues",
      "alternative_views": "Other interpretations or schools of thought the author discusses"
    }}
  ],
  "key_concepts": ["Important historical terms, ideas, or analytical frameworks used"],
  "questions_raised": ["Open questions, unresolved issues, or points for further inquiry mentioned by author"],
  "conclusion": "1-2 sentences on how this chapter advances the book's overall historical argument"
}}

Ensure all JSON is valid and properly formatted."""
    }
}


def count_tokens(text: str) -> int:
    """
    Estimate token count for text
    Uses Anthropic's recommended approximation: ~4 chars per token
    """
    return len(text) // 4


def estimate_cost(input_tokens: int, output_tokens: int) -> dict:
    """
    Calculate accurate cost estimate for Claude Sonnet 4

    Current pricing (2026):
    - Input: $3.00 per million tokens
    - Output: $15.00 per million tokens
    """
    input_cost = (input_tokens / 1_000_000) * 3.00
    output_cost = (output_tokens / 1_000_000) * 15.00
    total_cost = input_cost + output_cost

    return {
        'input_tokens': input_tokens,
        'output_tokens': output_tokens,
        'input_cost': input_cost,
        'output_cost': output_cost,
        'total_cost': total_cost
    }


def summaries_to_markdown(summaries: list) -> str:
    """Convert summaries JSON to markdown format for Obsidian"""
    md_lines = []

    for summary in summaries:
        if 'error' in summary:
            continue

        # Chapter title
        chapter_title = summary.get('chapter_title', 'Untitled Chapter')
        md_lines.append(f"# {chapter_title}\n")

        # Overview
        if summary.get('overview'):
            md_lines.append(f"**Overview:** {summary['overview']}\n")

        # Sections
        for section in summary.get('sections', []):
            section_title = section.get('title', 'Untitled Section')
            md_lines.append(f"## {section_title}\n")

            if section.get('main_argument'):
                md_lines.append(f"**Main Argument:** {section['main_argument']}\n")

            if section.get('key_concepts'):
                concepts = ', '.join(section['key_concepts'])
                md_lines.append(f"**Key Concepts:** {concepts}\n")

            if section.get('key_points'):
                md_lines.append("**Key Points:**")
                for point in section['key_points']:
                    md_lines.append(f"- {point}")
                md_lines.append("")

            if section.get('evidence_and_examples'):
                md_lines.append("**Evidence & Examples:**")
                for evidence in section['evidence_and_examples']:
                    md_lines.append(f"- {evidence}")
                md_lines.append("")

            if section.get('key_quotes'):
                md_lines.append("**Key Quotes:**")
                for quote in section['key_quotes']:
                    md_lines.append(f"- \"{quote}\"")
                md_lines.append("")

            if section.get('questions_raised'):
                md_lines.append("**Questions Raised:**")
                for question in section['questions_raised']:
                    md_lines.append(f"- {question}")
                md_lines.append("")

        # Conclusion
        if summary.get('conclusion'):
            md_lines.append(f"**Conclusion:** {summary['conclusion']}\n")

        md_lines.append("---\n")

    return '\n'.join(md_lines)


@app.route('/')
def index():
    return render_template('index_improved.html')


@app.route('/check_api_key', methods=['GET'])
def check_api_key():
    """Check if API key is available in environment"""
    api_key = os.environ.get('ANTHROPIC_API_KEY')
    if api_key:
        # Don't return the actual key, just confirm it's set
        return jsonify({
            'api_key_set': True,
            'key_length': len(api_key),
            'key_preview': api_key[:10] + '...' if len(api_key) > 10 else 'too short'
        })
    else:
        return jsonify({
            'api_key_set': False,
            'message': 'ANTHROPIC_API_KEY environment variable not found'
        })


@app.route('/upload', methods=['POST'])
def upload_pdf():
    """Handle PDF upload and initial analysis"""
    logger.info("PDF upload request received")

    if 'pdf' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400

    file = request.files['pdf']
    if not file.filename.endswith('.pdf'):
        return jsonify({'error': 'File must be a PDF'}), 400

    # Save file
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
    file.save(filepath)
    logger.info(f"PDF saved to: {filepath}")

    # Initialize PDF processor
    pdf = PDFProcessor(filepath)
    pdf.open()
    logger.info(f"PDF opened: {file.filename} ({pdf.total_pages} pages)")

    # Store in state
    session_id = file.filename
    processing_state[session_id] = {
        'pdf': pdf,
        'filepath': filepath,
        'total_pages': pdf.total_pages
    }

    # Try to extract embedded TOC
    embedded_toc_data = pdf.extract_embedded_toc()
    chapters = embedded_toc_data['chapters']
    has_embedded_toc = len(chapters) > 0

    if has_embedded_toc:
        logger.info(f"Found embedded TOC with {len(chapters)} chapters")
    else:
        logger.info("No embedded TOC found")

    return jsonify({
        'session_id': session_id,
        'total_pages': pdf.total_pages,
        'filename': file.filename,
        'has_embedded_toc': has_embedded_toc,
        'embedded_toc_count': len(chapters)
    })


@app.route('/get_embedded_toc/<session_id>', methods=['GET'])
def get_embedded_toc(session_id):
    """Get embedded TOC from PDF metadata - returns chapters with their sections"""
    if session_id not in processing_state:
        return jsonify({'error': 'Session not found'}), 404

    pdf = processing_state[session_id]['pdf']
    toc_data = pdf.extract_embedded_toc()

    return jsonify({
        'chapters': toc_data['chapters'],
        'raw_toc': toc_data['raw_toc'],
        'count': len(toc_data['chapters'])
    })


@app.route('/get_pdf/<session_id>', methods=['GET'])
def get_pdf(session_id):
    """Serve the PDF file for PDF.js viewer"""
    if session_id not in processing_state:
        return jsonify({'error': 'Session not found'}), 404

    filepath = processing_state[session_id]['filepath']
    if not os.path.exists(filepath):
        return jsonify({'error': 'PDF file not found'}), 404

    return send_file(filepath, mimetype='application/pdf')


@app.route('/extract_toc', methods=['POST'])
def extract_toc():
    """Extract basic TOC from specified pages"""
    data = request.json
    session_id = data.get('session_id')
    toc_start = int(data.get('toc_start'))
    toc_end = int(data.get('toc_end'))

    logger.info(f"TOC extraction: session={session_id}, pages={toc_start}-{toc_end}")

    if session_id not in processing_state:
        return jsonify({'error': 'Session not found'}), 404

    pdf = processing_state[session_id]['pdf']

    try:
        extractor = TOCExtractor(pdf)
        basic_toc = extractor.extract_basic_toc(toc_start, toc_end)

        if basic_toc:
            basic_toc = extractor.find_title_pages(basic_toc, toc_start + 1)

        processing_state[session_id]['basic_toc'] = basic_toc

        return jsonify({
            'toc_entries': len(basic_toc),
            'toc': basic_toc
        })

    except Exception as e:
        logger.error(f"Error in extract_toc: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/save_sections', methods=['POST'])
def save_sections():
    """Save user-defined section structure for chapters"""
    data = request.json
    session_id = data.get('session_id')
    chapter_sections = data.get('chapter_sections', {})

    if session_id not in processing_state:
        return jsonify({'error': 'Session not found'}), 404

    # Store sections in processing state
    processing_state[session_id]['chapter_sections'] = chapter_sections

    logger.info(f"Saved sections for session {session_id}: {len(chapter_sections)} chapters")

    return jsonify({
        'success': True,
        'chapters_with_sections': len(chapter_sections)
    })


@app.route('/auto_detect_sections', methods=['POST'])
def auto_detect_sections():
    """Auto-detect sections based on a sample section provided by the user"""
    data = request.json
    session_id = data.get('session_id')
    page_start = data.get('page_start')
    page_end = data.get('page_end')
    sample_section = data.get('sample_section')  # The user-marked section to learn from

    if session_id not in processing_state:
        return jsonify({'error': 'Session not found'}), 404

    pdf = processing_state[session_id]['pdf']

    detected_sections = []

    try:
        # Extract text from all pages in range
        for page_num in range(page_start, page_end + 1):
            page_text = pdf.extract_text_from_page(page_num)
            lines = page_text.split('\n')

            for line in lines:
                line = line.strip()
                if not line:
                    continue

                # Check if line matches the pattern of the sample section
                if is_similar_to_sample(line, sample_section):
                    detected_sections.append({
                        'title': line,
                        'page': page_num,
                        'level': 1,  # Default to section level
                        'confidence': 0.8
                    })

        logger.info(f"Auto-detected {len(detected_sections)} sections for session {session_id}")

        return jsonify({
            'sections': detected_sections,
            'count': len(detected_sections)
        })

    except Exception as exc:
        logger.error(f"Error in auto_detect_sections: {exc}")
        return jsonify({'error': str(exc)}), 500


def is_similar_to_sample(line, sample):
    """Check if a line is similar to the sample section heading"""
    # Simple heuristics - can be expanded

    # 1. Similar length (within 50%)
    if abs(len(line) - len(sample)) > len(sample) * 0.5:
        return False

    # 2. Check for common patterns
    # If sample has numbering (1., 1.1, etc.), look for similar numbering
    sample_numbering = re.match(r'^(\d+\.?\d*\.?)\s+', sample)
    if sample_numbering:
        if re.match(r'^\d+\.?\d*\.?\s+', line):
            return True

    # 3. Check if all caps (if sample is all caps)
    if sample.isupper() and line.isupper():
        return True

    # 4. Check if starts with similar words
    sample_words = sample.lower().split()[:3]
    line_words = line.lower().split()[:3]

    # If both start with common academic words
    academic_starters = ['introduction', 'chapter', 'conclusion', 'part', 'section']
    if any(word in sample_words for word in academic_starters) and \
       any(word in line_words for word in academic_starters):
        return True

    return False


@app.route('/extract_chapters', methods=['POST'])
def extract_chapters():
    """
    NEW: Extract selected chapters to separate files BEFORE API call
    This saves tokens by only sending extracted text, not full PDF
    """
    data = request.json
    session_id = data.get('session_id')
    selected_chapters = data.get('selected_chapters', [])

    logger.info(f"Chapter extraction: session={session_id}, chapters={len(selected_chapters)}")

    if session_id not in processing_state:
        return jsonify({'error': 'Session not found'}), 404

    if not selected_chapters:
        return jsonify({'error': 'No chapters selected'}), 400

    state = processing_state[session_id]
    pdf = state['pdf']

    extracted_chapters = []

    for chapter_data in selected_chapters:
        title = chapter_data['title']
        page_start = chapter_data['page_start']
        page_end = chapter_data['page_end']

        logger.info(f"Extracting: {title} (pages {page_start}-{page_end})")

        try:
            # Extract text
            chapter_text = pdf.extract_text_range(page_start, page_end)

            # Count tokens
            token_count = count_tokens(chapter_text)

            # Save to file
            chapter_filename = f"{session_id}_chapter_{page_start}-{page_end}.txt"
            chapter_filepath = os.path.join(app.config['CHAPTERS_FOLDER'], chapter_filename)

            with open(chapter_filepath, 'w', encoding='utf-8') as f:
                f.write(chapter_text)

            logger.info(f"  Saved to {chapter_filepath} ({token_count:,} tokens)")

            extracted_chapters.append({
                'title': title,
                'page_start': page_start,
                'page_end': page_end,
                'filepath': chapter_filepath,
                'char_count': len(chapter_text),
                'token_count': token_count
            })

        except Exception as e:
            logger.error(f"Error extracting {title}: {e}")
            return jsonify({'error': f'Failed to extract {title}: {str(e)}'}), 500

    # Store extracted chapters
    processing_state[session_id]['extracted_chapters'] = extracted_chapters

    # Calculate cost estimate
    total_input_tokens = sum(ch['token_count'] for ch in extracted_chapters)
    # Estimate output: typically 30-50% of input for structured summaries
    estimated_output_tokens = int(total_input_tokens * 0.4)

    cost_estimate = estimate_cost(total_input_tokens, estimated_output_tokens)

    logger.info(f"Extraction complete. Total input tokens: {total_input_tokens:,}")

    return jsonify({
        'chapters_extracted': len(extracted_chapters),
        'chapters': extracted_chapters,
        'cost_estimate': cost_estimate
    })


@app.route('/summarize_chapters', methods=['POST'])
def summarize_chapters():
    """
    Generate summaries using the improved prompt
    Uses pre-extracted chapter files instead of full PDF
    """
    data = request.json
    session_id = data.get('session_id')
    api_key = data.get('api_key')
    user_approved = data.get('user_approved', False)
    selected_prompt_key = data.get('prompt_key', 'current')  # Default to current prompt

    logger.info(f"Summarization request: session={session_id}, approved={user_approved}, prompt={selected_prompt_key}")

    if not user_approved:
        return jsonify({'error': 'User approval required'}), 400

    if session_id not in processing_state:
        return jsonify({'error': 'Session not found'}), 404

    state = processing_state[session_id]
    extracted_chapters = state.get('extracted_chapters')

    if not extracted_chapters:
        return jsonify({'error': 'No extracted chapters. Run /extract_chapters first'}), 400

    try:
        # Use API key from request or environment variable
        effective_api_key = api_key if api_key else os.environ.get('ANTHROPIC_API_KEY')

        if not effective_api_key:
            return jsonify({'error': 'API key required. Set ANTHROPIC_API_KEY environment variable or provide in request.'}), 400

        # Initialize Claude client
        client = anthropic.Anthropic(api_key=effective_api_key)

        # Select the prompt template based on user selection
        if selected_prompt_key.startswith('custom_'):
            # Custom prompt
            custom_key = selected_prompt_key.replace('custom_', '')
            if custom_key in custom_prompts:
                SUMMARY_PROMPT = custom_prompts[custom_key]['template']
                logger.info(f"  Using custom prompt: {custom_prompts[custom_key]['name']}")
            else:
                logger.warning(f"  Custom prompt not found: {custom_key}, using default")
                SUMMARY_PROMPT = PROMPT_LIBRARY['current']['template']
        elif selected_prompt_key in PROMPT_LIBRARY:
            SUMMARY_PROMPT = PROMPT_LIBRARY[selected_prompt_key]['template']
            logger.info(f"  Using prompt: {PROMPT_LIBRARY[selected_prompt_key]['name']}")
        else:
            logger.warning(f"  Unknown prompt key: {selected_prompt_key}, using default")
            SUMMARY_PROMPT = PROMPT_LIBRARY['current']['template']

        summaries = []
        total_input_tokens = 0
        total_output_tokens = 0

        # Get saved section structure if available
        chapter_sections = state.get('chapter_sections', {})

        for idx, chapter in enumerate(extracted_chapters):
            logger.info(f"Summarizing: {chapter['title']}")

            # Read extracted chapter text
            with open(chapter['filepath'], 'r', encoding='utf-8') as f:
                chapter_text = f.read()

            # Truncate if too long
            if len(chapter_text) > 30000:
                logger.info(f"  Truncating {chapter['title']} to 30k chars")
                chapter_text = chapter_text[:30000] + "\n\n[... truncated for API limits ...]"

            # Check if this chapter has user-defined sections
            sections_info = chapter_sections.get(str(idx), [])

            # Generate summary with section hints if available
            if sections_info:
                section_hints = "\n\nUser has identified the following sections in this chapter:\n"
                for section in sections_info:
                    level_label = "Section" if section['level'] == 1 else "Subsection" if section['level'] == 2 else "Sub-subsection"
                    section_hints += f"- {level_label}: \"{section['title']}\" (page {section['page']})\n"

                section_hints += "\nIMPORTANT GUIDELINES FOR SECTION TREATMENT:\n"
                section_hints += "1. Sections with subsections: Allocate at least one bullet point per subsection in your analysis\n"
                section_hints += "2. Short sections (< 2 pages): Provide brief treatment, can be combined with adjacent sections if appropriate\n"
                section_hints += "3. Sections titled 'Conclusion', 'Summary', or 'Epilogue': Brief treatment sufficient, focus on key takeaways only\n"
                section_hints += "4. Main substantive sections: Full detailed analysis with key points, evidence, and quotes\n"
                section_hints += "\nPlease use these section markers as guides for your breakdown.\n"

                prompt = SUMMARY_PROMPT.format(chapter_text=chapter_text) + section_hints
                logger.info(f"  Using {len(sections_info)} user-defined sections")
            else:
                prompt = SUMMARY_PROMPT.format(chapter_text=chapter_text)

            response = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=4000,
                temperature=0.3,
                messages=[{"role": "user", "content": prompt}]
            )

            # Track actual token usage from response
            total_input_tokens += response.usage.input_tokens
            total_output_tokens += response.usage.output_tokens

            result_text = response.content[0].text.strip()

            # Extract JSON
            if "```json" in result_text:
                result_text = result_text.split("```json")[1].split("```")[0].strip()
            elif "```" in result_text:
                result_text = result_text.split("```")[1].split("```")[0].strip()

            try:
                summary = json.loads(result_text)
                summary['source_chapter'] = {
                    'title': chapter['title'],
                    'pages': f"{chapter['page_start']}-{chapter['page_end']}",
                    'tokens_used': chapter['token_count']
                }
                summaries.append(summary)
                logger.info(f"  ✓ Summary generated for {chapter['title']}")
            except json.JSONDecodeError as e:
                logger.error(f"  ✗ JSON parse error for {chapter['title']}: {e}")
                summaries.append({
                    'error': 'JSON parse failed',
                    'chapter': chapter['title'],
                    'raw_response': result_text[:500]
                })

        # Store summaries
        processing_state[session_id]['summaries'] = summaries

        # Calculate actual costs
        actual_cost = estimate_cost(total_input_tokens, total_output_tokens)

        # Save JSON to /tmp
        tmp_json_path = f"/tmp/{session_id}_summaries.json"
        with open(tmp_json_path, 'w', encoding='utf-8') as f:
            json.dump(summaries, f, indent=2, ensure_ascii=False)

        # Save markdown to /tmp
        tmp_md_path = f"/tmp/{session_id}_summaries.md"
        markdown_content = summaries_to_markdown(summaries)
        with open(tmp_md_path, 'w', encoding='utf-8') as f:
            f.write(markdown_content)

        # ALSO save to project's summaries directory for easy access
        project_summaries_dir = Path("summaries")
        project_summaries_dir.mkdir(exist_ok=True)

        project_json_path = project_summaries_dir / f"{session_id}_summaries.json"
        with open(project_json_path, 'w', encoding='utf-8') as f:
            json.dump(summaries, f, indent=2, ensure_ascii=False)

        project_md_path = project_summaries_dir / f"{session_id}_summaries.md"
        with open(project_md_path, 'w', encoding='utf-8') as f:
            f.write(markdown_content)

        processing_state[session_id]['json_file'] = tmp_json_path
        processing_state[session_id]['md_file'] = tmp_md_path
        processing_state[session_id]['actual_cost'] = actual_cost

        logger.info(f"All summaries generated. Saved to {tmp_json_path} and {tmp_md_path}")
        logger.info(f"Actual cost: ${actual_cost['total_cost']:.4f}")

        return jsonify({
            'summaries_generated': len(summaries),
            'summaries': summaries,
            'download_available': True,
            'actual_cost': actual_cost
        })

    except Exception as e:
        logger.error(f"Error in summarize_chapters: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/download_summaries', methods=['GET'])
def download_summaries():
    """Download summaries as JSON or Markdown"""
    session_id = request.args.get('session_id')
    file_format = request.args.get('format', 'json')  # 'json' or 'md'

    if session_id not in processing_state:
        return jsonify({'error': 'Session not found'}), 404

    if file_format == 'md':
        md_file = processing_state[session_id].get('md_file')
        if not md_file:
            return jsonify({'error': 'No markdown file available'}), 400
        return send_file(md_file, as_attachment=True, download_name=f"{session_id}_summaries.md")
    else:
        json_file = processing_state[session_id].get('json_file')
        if not json_file:
            return jsonify({'error': 'No JSON file available'}), 400
        return send_file(json_file, as_attachment=True, download_name=f"{session_id}_summaries.json")


@app.route('/get_prompts', methods=['GET'])
def get_prompts():
    """Get all available prompts (built-in + custom)"""
    all_prompts = {}

    # Add built-in prompts
    for key, prompt_data in PROMPT_LIBRARY.items():
        all_prompts[key] = {
            'name': prompt_data['name'],
            'description': prompt_data['description'],
            'template': prompt_data['template'],
            'is_custom': False
        }

    # Add custom prompts
    for key, prompt_data in custom_prompts.items():
        all_prompts[f"custom_{key}"] = {
            'name': prompt_data['name'],
            'description': prompt_data['description'],
            'template': prompt_data['template'],
            'is_custom': True
        }

    return jsonify({'prompts': all_prompts})


@app.route('/save_custom_prompt', methods=['POST'])
def save_custom_prompt():
    """Save a new custom prompt"""
    data = request.json
    name = data.get('name', '').strip()
    description = data.get('description', '').strip()
    template = data.get('template', '').strip()

    if not name or not template:
        return jsonify({'error': 'Name and template are required'}), 400

    # Generate a unique key
    import time
    key = f"{name.lower().replace(' ', '_')}_{int(time.time())}"

    custom_prompts[key] = {
        'name': name,
        'description': description or 'Custom user prompt',
        'template': template
    }

    logger.info(f"Saved custom prompt: {name}")

    return jsonify({
        'success': True,
        'prompt_key': f"custom_{key}",
        'message': f'Custom prompt "{name}" saved successfully'
    })


@app.route('/save_to_obsidian', methods=['POST'])
def save_to_obsidian():
    """Save markdown summary directly to Obsidian vault"""
    data = request.json
    session_id = data.get('session_id')
    vault_path = data.get('vault_path')
    author = data.get('author', '').strip()
    year = data.get('year', '').strip()
    title = data.get('title', '').strip()

    logger.info(f"Save to Obsidian: session={session_id}, vault={vault_path}")

    if session_id not in processing_state:
        return jsonify({'error': 'Session not found'}), 404

    # Get the markdown content
    md_file = processing_state[session_id].get('md_file')
    if not md_file or not os.path.exists(md_file):
        return jsonify({'error': 'No markdown file available'}), 400

    # Validate vault path
    if not vault_path:
        return jsonify({'error': 'Vault path is required'}), 400

    vault_path = os.path.expanduser(vault_path)  # Expand ~ to home directory

    if not os.path.exists(vault_path):
        return jsonify({'error': f'Vault directory does not exist: {vault_path}'}), 400

    if not os.path.isdir(vault_path):
        return jsonify({'error': f'Vault path is not a directory: {vault_path}'}), 400

    # Generate filename
    if author and year and title:
        filename = f"{author} {year} - {title}.md"
    elif author and title:
        filename = f"{author} - {title}.md"
    elif title:
        filename = f"{title}.md"
    else:
        filename = f"{session_id}_summaries.md"

    # Sanitize filename (remove invalid characters)
    filename = filename.replace('/', '-').replace('\\', '-').replace(':', '-')

    # Full path
    output_path = os.path.join(vault_path, filename)

    try:
        # Read markdown content
        with open(md_file, 'r', encoding='utf-8') as f:
            markdown_content = f.read()

        # Write to Obsidian vault
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(markdown_content)

        logger.info(f"Successfully saved to Obsidian vault: {output_path}")

        return jsonify({
            'success': True,
            'filepath': output_path,
            'filename': filename
        })

    except PermissionError:
        logger.error(f"Permission denied writing to {output_path}")
        return jsonify({'error': f'Permission denied: Cannot write to {vault_path}'}), 403
    except Exception as exc:
        logger.error(f"Error saving to Obsidian vault: {exc}")
        return jsonify({'error': str(exc)}), 500


if __name__ == '__main__':
    logger.info("Starting improved PDF to Obsidian Flask application")
    print("\n" + "="*60)
    print("PDF to Obsidian Web Interface (Improved)")
    print("="*60)
    print("\nStarting server on http://localhost:5002")
    print("Press Ctrl+C to stop\n")

    try:
        app.run(debug=True, host='0.0.0.0', port=5002)
    except Exception as e:
        logger.error(f"Application startup failed: {e}")
        raise
