# TOC Extraction Improvements

## What Was Improved

The TOC extraction now handles complex table of contents structures much better, specifically addressing the issues you encountered with "Gill_2022_Daring to Struggle.pdf".

### 1. **Multi-line Title Joining**

**Problem:** TOC entries that wrap across multiple lines were being split into separate entries.

Example from Gill PDF:
```
Introduction: Understanding China's Global Ambitions under Xi
Jinping
```

**Solution:** Added `_join_wrapped_toc_lines()` function that:
- Detects TOC entry start patterns (`1.`, `Introduction:`, etc.)
- Continues joining lines until it hits a new entry
- Recognizes standalone keywords (Notes, Index, Conclusion) to avoid incorrect joins

### 2. **Better Pattern Matching**

**Old patterns:**
- Only detected entries with page numbers on the same line
- Missed numbered chapters without page numbers
- Missed "Introduction:" and "Conclusion:" patterns

**New patterns:**
```python
# Pattern 1: With page numbers
"Title .... 123" or "Title    123"

# Pattern 2: Numbered chapters
"1. Opportunities: Seeking National Rejuvenation"

# Pattern 3: Introduction/Conclusion format
"Introduction: Understanding China's Global Ambitions"
```

### 3. **Improved Section Header Filtering**

Now skips common TOC metadata that shouldn't be chapter entries:
- "List of Illustrations"
- "Acknowledgments"
- "Figures"
- "Tables"
- "Contents" (the header itself)

### 4. **Smarter Title Search**

The `_search_title_in_document()` function now:
- Extracts key words from titles (ignores small words <4 chars)
- Searches in the first 10 lines of each page (chapter titles are usually near top)
- Uses fuzzy matching (finds most search terms, not all)
- Searches up to 100 pages from start point (was 50)

**Example:**
- Title: "3. Sovereignty: Achieving Territorial Integrity and Expanded Strategic Frontiers"
- Search terms extracted: ["3", "sovereignty", "achieving", "territorial", "integrity"]
- Looks for 2+ of these terms in top 10 lines of each page

## Results

### Gill PDF (page 6 TOC)

**Before:**
- 3-5 entries detected
- Many titles cut off or merged incorrectly
- "Introduction" split from "Understanding China's..."

**After:**
- All 10 main entries detected correctly:
  1. Introduction: Understanding China's Global Ambitions under Xi Jinping
  2. 1. Opportunities: Seeking National Rejuvenation
  3. 2. Legitimacy: Prioritizing the Party and Its Rule
  4. 3. Sovereignty: Achieving Territorial Integrity and Expanded "Strategic Frontiers"
  5. 4. Wealth: Pursuing National Development and Prosperity
  6. 5. Power: Leveraging China's Growing Economic and Military Might
  7. 6. Leadership: Gaining a Greater Say in How the World Works
  8. 7. Ideas: Competing for Hearts and Minds around the Globe
  9. 8. Challenges: Confronting Headwinds for the China Dream
  10. Conclusion: A Contested Future

## Usage in Web App

The improvements are automatically used when you:

1. Upload PDF
2. Specify TOC page range (e.g., "6" to "6")
3. Click "Extract TOC"

The web app will now show all detected chapters with editable titles and page ranges in Step 2.

---

## Next Feature: Interactive Section Detection

The next enhancement will add **visual PDF viewing with interactive section labeling** so you can:

1. View the PDF pages directly in the browser
2. Click to mark section and subsection boundaries
3. Label each section with a title
4. Automatically detect sections based on formatting (as a starting point)
5. Save the hierarchical structure for each chapter

This will solve the problem of missing sections and subsections that current automatic detection misses.
