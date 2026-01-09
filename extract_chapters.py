#!/usr/bin/env python3
"""
Extract specific chapters from Wang_2025_Breakneck.pdf
Chapter 1: pages 5-11
Chapter 2: pages 13-29
"""

import pdfplumber
from pathlib import Path

def extract_chapter(pdf_path: str, chapter_num: int, start_page: int, end_page: int, output_dir: str = "chapters"):
    """
    Extract a chapter from PDF and save as separate text file

    Args:
        pdf_path: Path to the PDF file
        chapter_num: Chapter number for naming
        start_page: Starting page (1-indexed)
        end_page: Ending page (1-indexed, inclusive)
        output_dir: Directory to save extracted chapters
    """
    # Create output directory if it doesn't exist
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True)

    # Open PDF and extract text
    with pdfplumber.open(pdf_path) as pdf:
        total_pages = len(pdf.pages)
        print(f"PDF has {total_pages} pages total")

        # Validate page range
        if start_page < 1 or end_page > total_pages:
            raise ValueError(f"Page range {start_page}-{end_page} out of bounds (1-{total_pages})")

        # Extract text from each page in range
        chapter_texts = []
        print(f"\nExtracting Chapter {chapter_num} (pages {start_page}-{end_page})...")

        for page_num in range(start_page - 1, end_page):  # Convert to 0-indexed
            page = pdf.pages[page_num]
            text = page.extract_text()

            if text:
                # Add page marker
                page_header = f"{'='*60}\nPage {page_num + 1}\n{'='*60}\n"
                chapter_texts.append(page_header + text)
                print(f"  ✓ Extracted page {page_num + 1}")
            else:
                print(f"  ⚠ Warning: Page {page_num + 1} has no text")

        # Combine all page texts
        full_chapter_text = "\n\n".join(chapter_texts)

        # Save to file
        output_file = output_path / f"chapter_{chapter_num}.txt"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(full_chapter_text)

        print(f"  ✓ Saved to {output_file}")
        print(f"  Total characters: {len(full_chapter_text):,}\n")

        return output_file


def main():
    """Extract chapters 1 and 2 from Wang_2025_Breakneck.pdf"""
    pdf_path = "Wang_2025_Breakneck.pdf"

    # Check if PDF exists
    if not Path(pdf_path).exists():
        print(f"Error: PDF file not found: {pdf_path}")
        print("Make sure you're running this script from the directory containing the PDF")
        return

    print("="*60)
    print("Extracting Chapters from Wang_2025_Breakneck.pdf")
    print("="*60)

    try:
        # Extract Chapter 1 (pages 5-11)
        chapter1_file = extract_chapter(
            pdf_path=pdf_path,
            chapter_num=1,
            start_page=5,
            end_page=11
        )

        # Extract Chapter 2 (pages 13-29)
        chapter2_file = extract_chapter(
            pdf_path=pdf_path,
            chapter_num=2,
            start_page=13,
            end_page=29
        )

        print("="*60)
        print("✓ Extraction complete!")
        print("="*60)
        print(f"Chapter 1: {chapter1_file}")
        print(f"Chapter 2: {chapter2_file}")

    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
