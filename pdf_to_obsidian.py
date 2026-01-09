#!/usr/bin/env python3
"""
PDF to Obsidian Book Summarizer
Steps 1-2: PDF Processing and TOC Enhancement
"""

import pdfplumber
import fitz  # PyMuPDF for embedded TOC extraction
import json
import re
import logging
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass, asdict
import anthropic
import os

logger = logging.getLogger(__name__)


@dataclass
class TOCEntry:
    """Represents a table of contents entry"""
    title: str
    level: int  # 0=chapter, 1=section, 2=subsection
    page_start: int
    page_end: Optional[int] = None
    children: List['TOCEntry'] = None
    
    def __post_init__(self):
        if self.children is None:
            self.children = []
    
    def to_dict(self):
        """Convert to dictionary for JSON serialization"""
        result = {
            'title': self.title,
            'level': self.level,
            'page_start': self.page_start,
            'page_end': self.page_end,
        }
        if self.children:
            result['children'] = [child.to_dict() for child in self.children]
        return result


class PDFProcessor:
    """Handles PDF text extraction and page management"""
    
    def __init__(self, pdf_path: str):
        self.pdf_path = pdf_path
        self.pdf = None
        self.total_pages = 0
        self.page_texts = {}
        
    def open(self):
        """Open the PDF and cache basic info"""
        self.pdf = pdfplumber.open(self.pdf_path)
        self.total_pages = len(self.pdf.pages)
        logger.info(f"Opened PDF: {self.total_pages} pages")
        
    def close(self):
        """Close the PDF"""
        if self.pdf:
            self.pdf.close()
            
    def extract_text_range(self, start_page: int, end_page: int) -> str:
        """
        Extract text from a page range (1-indexed)
        Returns combined text from all pages in range
        """
        if start_page < 1 or end_page > self.total_pages:
            raise ValueError(f"Page range {start_page}-{end_page} out of bounds (1-{self.total_pages})")
        
        texts = []
        for page_num in range(start_page - 1, end_page):  # Convert to 0-indexed
            if page_num not in self.page_texts:
                # Cache page text
                page = self.pdf.pages[page_num]
                self.page_texts[page_num] = page.extract_text() or ""
            
            texts.append(f"--- Page {page_num + 1} ---\n{self.page_texts[page_num]}")
        
        return "\n\n".join(texts)
    
    def extract_page(self, page_num: int) -> str:
        """Extract text from a single page (1-indexed)"""
        return self.extract_text_range(page_num, page_num)

    def extract_embedded_toc(self) -> Dict:
        """
        Extract embedded TOC from PDF metadata using PyMuPDF
        Returns dict with 'chapters' (list of chapter dicts with sections) and 'raw_toc' (all entries)

        Structure:
        {
            'chapters': [
                {
                    'title': 'Chapter 1',
                    'page_start': 10,
                    'page_end': 25,
                    'sections': [
                        {'title': 'Section 1.1', 'page': 12},
                        {'title': 'Section 1.2', 'page': 18}
                    ]
                }
            ],
            'raw_toc': [all entries for manual editing]
        }
        """
        try:
            # Open with PyMuPDF to get TOC
            doc = fitz.open(self.pdf_path)
            toc = doc.get_toc()
            doc.close()

            if not toc:
                return {'chapters': [], 'raw_toc': []}

            # Filter out front matter
            filtered_toc = []
            for level, title, page in toc:
                title_lower = title.lower()
                if any(skip in title_lower for skip in ['half title', 'title page', 'copyright',
                                                          'dedication', 'contents', 'list of tables',
                                                          'list of figures', 'list of boxes']):
                    continue
                filtered_toc.append({'title': title, 'level': level, 'page': page})

            if not filtered_toc:
                return {'chapters': [], 'raw_toc': []}

            # Find the chapter level (usually level 1 or 2, whichever appears most frequently at top level)
            level_counts = {}
            for entry in filtered_toc:
                level_counts[entry['level']] = level_counts.get(entry['level'], 0) + 1

            # Use the most common level as chapter level
            chapter_level = min(level_counts.keys())  # Start with lowest level

            # Build hierarchical structure: chapters with their sections
            chapters = []
            current_chapter = None

            for i, entry in enumerate(filtered_toc):
                if entry['level'] == chapter_level:
                    # This is a chapter-level entry
                    # Close previous chapter if exists
                    if current_chapter:
                        chapters.append(current_chapter)

                    # Start new chapter
                    current_chapter = {
                        'title': entry['title'],
                        'page_start': entry['page'],
                        'page_end': None,  # Will be set later
                        'sections': []
                    }
                elif current_chapter and entry['level'] > chapter_level:
                    # This is a section/subsection under current chapter
                    current_chapter['sections'].append({
                        'title': entry['title'],
                        'page': entry['page'],
                        'level': entry['level'] - chapter_level  # Relative level (1, 2, 3...)
                    })

            # Add last chapter
            if current_chapter:
                chapters.append(current_chapter)

            # Calculate page_end for each chapter (= start of next chapter, or total pages)
            for i, chapter in enumerate(chapters):
                if i < len(chapters) - 1:
                    chapter['page_end'] = chapters[i + 1]['page_start'] - 1
                else:
                    # Last chapter goes to end of book
                    chapter['page_end'] = self.total_pages if self.total_pages else chapter['page_start'] + 50

            logger.info(f"Extracted {len(chapters)} chapters with sections from embedded TOC")

            return {
                'chapters': chapters,
                'raw_toc': [{'title': e['title'], 'level': e['level'], 'page': e['page'],
                            'id': f"toc_{i}"} for i, e in enumerate(filtered_toc)]
            }

        except Exception as exc:
            logger.warning(f"Could not extract embedded TOC: {exc}")
            return {'chapters': [], 'raw_toc': []}


class TOCExtractor:
    """Extracts and parses table of contents from PDF"""
    
    def __init__(self, pdf_processor: PDFProcessor):
        self.pdf = pdf_processor
        
    def extract_basic_toc(self, toc_start: int, toc_end: int) -> List[Dict]:
        """
        Extract basic TOC from specified page range
        Returns list of dicts with title and page number
        """
        toc_text = self.pdf.extract_text_range(toc_start, toc_end)

        entries = []
        raw_lines = toc_text.split('\n')

        # Pre-process: Join wrapped lines
        lines = self._join_wrapped_toc_lines(raw_lines)

        # Skip non-content lines (common TOC headers to ignore)
        skip_patterns = [
            r'^contents?$',
            r'^table\s+of\s+contents?$',
            r'^list\s+of\s+(illustrations|figures|tables)',
            r'^acknowledgments?$',
            r'^preface$',
            r'^index$',
            r'^notes$',
            r'^bibliography$',
            r'^figures?$',
            r'^tables?$',
        ]

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Skip common TOC section headers
            if any(re.match(pattern, line, re.IGNORECASE) for pattern in skip_patterns):
                continue

            # Pattern 1: "Title .... 123" or "Title    123" (page number on same line)
            match_with_page = re.search(r'^(.+?)[\s\.…-]+(\d+)\s*$', line)

            if match_with_page:
                title = match_with_page.group(1).strip()
                page = int(match_with_page.group(2))

                # Clean up title
                title = self._clean_toc_title(title)

                if len(title) > 3:  # Avoid headers/footers
                    entries.append({
                        'title': title,
                        'page': page
                    })
            else:
                # Pattern 2: Numbered chapters without page numbers (e.g., "1. Chapter Title")
                chapter_match = re.match(r'^(\d+)\.\s+(.+)$', line)
                if chapter_match:
                    chapter_num = chapter_match.group(1)
                    title = chapter_match.group(2).strip()
                    entries.append({
                        'title': f"{chapter_num}. {title}",
                        'page': None  # Will search for it later
                    })
                    continue

                # Pattern 3: "Introduction:" or "Conclusion:" style entries
                intro_conclusion_match = re.match(r'^(Introduction|Conclusion):?\s+(.+)$', line, re.IGNORECASE)
                if intro_conclusion_match:
                    section_type = intro_conclusion_match.group(1)
                    subtitle = intro_conclusion_match.group(2).strip()
                    entries.append({
                        'title': f"{section_type}: {subtitle}",
                        'page': None
                    })
                    continue

        print(f"Extracted {len(entries)} TOC entries")
        logger.info(f"Extracted {len(entries)} TOC entries")
        return entries

    def _join_wrapped_toc_lines(self, lines: List[str]) -> List[str]:
        """Join TOC lines that wrapped to next line"""
        joined = []
        i = 0

        # Keywords that mark standalone TOC entries (shouldn't be joined)
        standalone_keywords = [
            'Introduction', 'Conclusion', 'Chapter', 'List', 'Acknowledgments',
            'Preface', 'Index', 'Notes', 'Bibliography', 'Appendix', 'References',
            'Glossary', 'Contents', 'Foreword', 'Afterword'
        ]

        while i < len(lines):
            current = lines[i].strip()

            if not current:
                i += 1
                continue

            # Check if this is a standalone keyword (don't join continuation)
            is_standalone = any(
                re.match(f'^{keyword}$', current, re.IGNORECASE)
                for keyword in standalone_keywords
            )

            if is_standalone:
                # Don't join - it's a standalone section header
                joined.append(current)
                i += 1
                continue

            # Check if this looks like a TOC entry start
            is_toc_entry = (
                re.match(r'^\d+\.', current) or  # "1. Title"
                re.match(r'^(Introduction|Conclusion|Chapter|Appendix):', current, re.IGNORECASE) or
                re.search(r'[\s\.…-]+\d+\s*$', current)  # Has page number at end
            )

            if is_toc_entry:
                # Check if next line is a continuation
                combined = current
                j = i + 1

                while j < len(lines):
                    next_line = lines[j].strip()

                    if not next_line:
                        j += 1
                        continue

                    # Check if this is a continuation or a new entry
                    is_new_entry = (
                        re.match(r'^\d+\.', next_line) or
                        re.match(r'^(Introduction|Conclusion|Chapter|List|Acknowledgments|Preface|Index|Notes|Bibliography):', next_line, re.IGNORECASE) or
                        re.search(r'[\s\.…-]+\d+\s*$', next_line) or
                        any(re.match(f'^{kw}$', next_line, re.IGNORECASE) for kw in standalone_keywords)
                    )

                    if is_new_entry:
                        break

                    # Continuation line - add it with a space
                    combined += ' ' + next_line
                    j += 1

                joined.append(combined)
                i = j
            else:
                joined.append(current)
                i += 1

        return joined

    def _clean_toc_title(self, title: str) -> str:
        """Clean up TOC title by removing numbering artifacts"""
        # Remove leading roman numerals
        title = re.sub(r'^[IVX]+\.?\s+', '', title)
        # Remove leading arabic numbers (but keep if part of "1. Title" format)
        if not re.match(r'^\d+\.', title):
            title = re.sub(r'^\d+\s+', '', title)
        # Remove standalone "Chapter" prefix
        title = re.sub(r'^\s*Chapter\s+(?=\d+\.)', '', title, flags=re.IGNORECASE)

        return title.strip()
    
    def find_title_pages(self, toc_entries: List[Dict], start_page: int = 1) -> List[Dict]:
        """
        Find page numbers for TOC entries that don't have them
        """
        updated_entries = []
        
        for entry in toc_entries:
            if entry['page'] is not None:
                # Already has page number
                updated_entries.append(entry)
                continue
            
            title = entry['title']
            found_page = self._search_title_in_document(title, start_page)
            
            updated_entries.append({
                'title': title,
                'page': found_page
            })
        
        return updated_entries
    
    def _search_title_in_document(self, title: str, start_page: int) -> int:
        """Search for a title in the document starting from a page"""
        # Clean search title
        search_title = title.lower().strip()

        # Parse different title formats
        search_terms = []

        # Format 1: "1. Title" or "Chapter 1: Title"
        if ': ' in search_title:
            parts = search_title.split(':', 1)
            prefix = parts[0].strip()
            subtitle = parts[1].strip()

            # Extract chapter/section number if present
            num_match = re.search(r'\d+', prefix)
            if num_match:
                search_terms.append(num_match.group())  # Just the number

            # Add key words from subtitle (first 3-5 meaningful words)
            subtitle_words = [w for w in subtitle.split() if len(w) > 3][:5]
            search_terms.extend(subtitle_words)
        elif re.match(r'^\d+\.', search_title):
            # Format: "1. Some Title"
            parts = search_title.split('.', 1)
            number = parts[0].strip()
            title_part = parts[1].strip() if len(parts) > 1 else ''

            search_terms.append(number)
            title_words = [w for w in title_part.split() if len(w) > 3][:5]
            search_terms.extend(title_words)
        else:
            # Just use key words from title
            words = [w for w in search_title.split() if len(w) > 3]
            search_terms = words[:5]  # Use first 5 significant words

        if not search_terms:
            # Fallback: use full title
            search_terms = [search_title]

        # Search through pages
        for page_num in range(start_page, min(start_page + 100, self.pdf.total_pages + 1)):
            try:
                page_text = self.pdf.extract_page(page_num).lower()

                # Check if this looks like a chapter start page
                # (usually has the title near the top and less dense text)
                lines = page_text.split('\n')
                top_lines = ' '.join(lines[:10])  # Check first 10 lines

                # Count how many search terms appear in the top of the page
                matches = sum(1 for term in search_terms if term in top_lines)

                # If we find most of our search terms near the top, it's likely the chapter start
                if matches >= max(2, len(search_terms) // 2):
                    return page_num

            except Exception:
                continue

        # Not found - return None
        return None
    
    def _detect_heading_level(self, text_sample: str, heading_text: str) -> int:
        """
        Analyze formatting patterns to detect heading level
        Returns 0 for chapter, 1 for section, 2 for subsection
        """
        # Look for common heading patterns
        lines = text_sample.split('\n')
        
        for i, line in enumerate(lines):
            if heading_text.lower() in line.lower():
                # Check for numbering patterns
                # Chapter level: "Chapter 1", "1.", "I."
                if re.match(r'^(Chapter\s+\d+|[IVX]+\.|\d+\.)\s', line, re.IGNORECASE):
                    return 0
                # Section level: "1.1", "1.2", indentation
                elif re.match(r'^\s{2,4}\d+\.\d+\s', line) or re.match(r'^\d+\.\d+\s', line):
                    return 1
                # Subsection: "1.1.1", more indentation
                elif re.match(r'^\s{4,}\d+\.\d+\.\d+\s', line) or re.match(r'^\d+\.\d+\.\d+\s', line):
                    return 2
                # Default to section if we can't determine
                return 1
        
        return 1  # Default to section level


class TOCEnhancer:
    """Uses Claude API to enhance TOC with hierarchical structure"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("Anthropic API key required. Set ANTHROPIC_API_KEY env var or pass api_key parameter")
        self.client = anthropic.Anthropic(api_key=self.api_key)
    
    def enhance_chapter_structure(self, 
                                  chapter_title: str, 
                                  chapter_text: str, 
                                  max_tokens: int = 4000) -> List[TOCEntry]:
        """
        Analyze chapter text to identify sections and subsections
        Returns hierarchical structure of the chapter
        """
        # Limit text length to avoid token limits
        if len(chapter_text) > 20000:
            chapter_text = chapter_text[:20000] + "\n\n[... text truncated ...]"
        
        prompt = f"""Analyze this book chapter and identify its hierarchical structure of sections and subsections.

Chapter Title: {chapter_title}

Chapter Text:
{chapter_text}

Instructions:
1. Identify all section headings (major subdivisions of the chapter)
2. Identify subsection headings (subdivisions within sections)
3. Return ONLY a JSON array with this structure:

[
  {{
    "title": "Section Title",
    "level": 1,
    "children": [
      {{
        "title": "Subsection Title",
        "level": 2,
        "children": []
      }}
    ]
  }}
]

Rules:
- level 1 = major section within chapter
- level 2 = subsection within a section  
- Only include actual headings, not regular paragraphs
- Preserve the original heading text
- If no clear structure exists, return empty array []

Return ONLY the JSON array, no other text."""

        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=max_tokens,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )
        
        result_text = response.content[0].text.strip()
        
        # Clean up markdown code blocks if present
        if result_text.startswith('```'):
            result_text = re.sub(r'^```json?\s*', '', result_text)
            result_text = re.sub(r'\s*```$', '', result_text)
        
        try:
            structure = json.loads(result_text)
            
            # Convert to TOCEntry objects
            entries = []
            for item in structure:
                entry = self._dict_to_toc_entry(item)
                entries.append(entry)
            
            print(f"  Found {len(entries)} sections in '{chapter_title}'")
            return entries
            
        except json.JSONDecodeError as e:
            print(f"  Warning: Could not parse structure for '{chapter_title}': {e}")
            print(f"  Response was: {result_text[:200]}")
            return []
    
    def _dict_to_toc_entry(self, data: dict) -> TOCEntry:
        """Recursively convert dict to TOCEntry"""
        children = []
        if 'children' in data and data['children']:
            children = [self._dict_to_toc_entry(child) for child in data['children']]
        
        return TOCEntry(
            title=data['title'],
            level=data['level'],
            page_start=data.get('page_start', 0),
            page_end=data.get('page_end'),
            children=children
        )


class BookStructureBuilder:
    """Builds complete hierarchical structure of the book"""
    
    def __init__(self, pdf_processor: PDFProcessor, toc_enhancer: TOCEnhancer):
        self.pdf = pdf_processor
        self.enhancer = toc_enhancer
    
    def build_structure(self, basic_toc: List[Dict]) -> List[TOCEntry]:
        """
        Build complete hierarchical structure from basic TOC
        Enhances each chapter with its internal structure
        """
        chapters = []
        
        for i, entry in enumerate(basic_toc):
            # Determine chapter page range
            page_start = entry['page']
            page_end = basic_toc[i + 1]['page'] - 1 if i + 1 < len(basic_toc) else self.pdf.total_pages
            
            chapter = TOCEntry(
                title=entry['title'],
                level=0,  # Chapter level
                page_start=page_start,
                page_end=page_end
            )
            
            print(f"\nProcessing chapter: {chapter.title} (pages {page_start}-{page_end})")
            
            # Extract chapter text
            try:
                chapter_text = self.pdf.extract_text_range(page_start, page_end)
                
                # Enhance with Claude
                sections = self.enhancer.enhance_chapter_structure(chapter.title, chapter_text)
                chapter.children = sections
                
            except Exception as e:
                print(f"  Error processing chapter: {e}")
            
            chapters.append(chapter)
        
        return chapters


def print_toc_tree(entries: List[TOCEntry], indent: int = 0):
    """Pretty print the TOC tree structure"""
    for entry in entries:
        prefix = "  " * indent
        page_info = f"(p.{entry.page_start}" + (f"-{entry.page_end})" if entry.page_end else ")")
        print(f"{prefix}- {entry.title} {page_info}")
        if entry.children:
            print_toc_tree(entry.children, indent + 1)


def main():
    """Main execution function for testing"""
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python pdf_to_obsidian.py <pdf_file> [toc_start_page] [toc_end_page]")
        sys.exit(1)
    
    pdf_file = sys.argv[1]
    toc_start = int(sys.argv[2]) if len(sys.argv) > 2 else None
    toc_end = int(sys.argv[3]) if len(sys.argv) > 3 else None
    
    # Initialize components
    pdf = PDFProcessor(pdf_file)
    pdf.open()
    
    try:
        # Step 1: Extract basic TOC
        if toc_start is None or toc_end is None:
            print("\nPlease specify TOC page range:")
            toc_start = int(input("TOC start page: "))
            toc_end = int(input("TOC end page: "))
        
        toc_extractor = TOCExtractor(pdf)
        basic_toc = toc_extractor.extract_basic_toc(toc_start, toc_end)
        
        print("\nBasic TOC extracted:")
        for entry in basic_toc[:5]:  # Show first 5
            print(f"  - {entry['title']} (page {entry['page']})")
        if len(basic_toc) > 5:
            print(f"  ... and {len(basic_toc) - 5} more")
        
        # Step 2: Enhance with hierarchical structure
        print("\nEnhancing TOC with hierarchical structure...")
        print("(This will use Claude API - may take a few minutes)")
        
        enhancer = TOCEnhancer()
        builder = BookStructureBuilder(pdf, enhancer)
        
        # For testing, process only first 2 chapters
        test_toc = basic_toc[:2]
        structure = builder.build_structure(test_toc)
        
        print("\n" + "="*60)
        print("ENHANCED BOOK STRUCTURE")
        print("="*60)
        print_toc_tree(structure)
        
        # Save structure to JSON
        output_file = pdf_file.replace('.pdf', '_structure.json')
        with open(output_file, 'w') as f:
            json.dump([entry.to_dict() for entry in structure], f, indent=2)
        
        print(f"\nStructure saved to: {output_file}")
        
    finally:
        pdf.close()


if __name__ == "__main__":
    main()
