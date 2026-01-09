# Interactive Section Detection - Design Document

## Problem Statement

Current automatic section detection misses many sections and cannot detect subsections because:
1. Section headings use varied formatting (font size, bold, italics, spacing)
2. Some sections have no explicit headings - just paragraph breaks
3. Subsections are even harder to detect automatically
4. Different books use different formatting conventions

## Proposed Solution: Visual PDF Viewer with Interactive Labeling

### Overview

Add a new step between "Select Chapters" and "Extract & Approve" that lets users:
1. View PDF pages in the browser using PDF.js
2. See automatic section detection as a starting point
3. Click on the PDF to mark section boundaries
4. Label each section with title and level (Section vs. Subsection)
5. Save the hierarchical structure for summarization

### User Workflow

```
Step 1: Upload PDF
Step 2: Extract TOC (chapters)
Step 3: Select Chapters
Step 3.5: MARK SECTIONS (NEW) ← Interactive section labeling
Step 4: Extract & Approve
Step 5: Generate Summaries
```

### Technical Architecture

#### Frontend (HTML/JavaScript)

**PDF Viewer:**
- Use [PDF.js](https://mozilla.github.io/pdf.js/) (Mozilla's PDF renderer)
- Render each page as canvas in browser
- Add click handlers to mark section breaks

**UI Components:**
1. **PDF Viewer Panel** (left side, 70% width)
   - Scrollable PDF pages
   - Page navigation
   - Zoom controls
   - Clickable overlay to mark sections

2. **Section Editor Panel** (right side, 30% width)
   - List of detected sections
   - Add/Edit/Delete section buttons
   - Section properties:
     - Title (editable text input)
     - Page number (auto-filled from click)
     - Level (dropdown: Section, Subsection, Sub-subsection)
   - Drag-to-reorder sections

**Interaction Flow:**
```
1. User selects a chapter (e.g., "Chapter 1: Opportunities")
2. App displays pages 11-30 in PDF viewer
3. Auto-detection shows initial sections (highlighted)
4. User clicks on page 15 → "Add section here"
5. User enters title: "Economic Growth in the Reform Era"
6. User selects level: "Section"
7. Section added to list with page 15
8. Repeat for all sections
9. Click "Save Sections" → proceed to extraction
```

#### Backend (Python/Flask)

**New Endpoints:**

```python
@app.route('/render_pdf_page', methods=['GET'])
def render_pdf_page():
    """
    Render a single PDF page as image
    Args: session_id, page_number
    Returns: PNG image of page
    """

@app.route('/auto_detect_sections', methods=['POST'])
def auto_detect_sections():
    """
    Automatically detect sections in a chapter
    Args: session_id, chapter_start_page, chapter_end_page
    Returns: List of detected sections with titles and pages
    """

@app.route('/save_chapter_sections', methods=['POST'])
def save_chapter_sections():
    """
    Save user-defined section structure for a chapter
    Args: session_id, chapter_id, sections[]
    Returns: Success confirmation
    """
```

**Auto-Detection Algorithm:**

```python
def detect_sections_in_chapter(pdf, start_page, end_page):
    """
    Heuristic-based section detection
    """
    sections = []

    for page_num in range(start_page, end_page + 1):
        page_text = extract_page_with_formatting(page_num)

        # Look for section markers:
        # 1. Lines in larger font than body text
        # 2. Lines in bold
        # 3. Lines with numbering (1.1, 1.2, etc.)
        # 4. Lines followed by significant whitespace
        # 5. Lines with ALL CAPS
        # 6. Short lines (<50 chars) that aren't mid-sentence

        candidates = find_heading_candidates(page_text)

        for candidate in candidates:
            # Score based on formatting signals
            score = calculate_heading_score(candidate)
            if score > THRESHOLD:
                sections.append({
                    'title': candidate.text,
                    'page': page_num,
                    'level': infer_level(candidate),  # Section vs. Subsection
                    'confidence': score
                })

    return sections
```

### UI Mockup (HTML Structure)

```html
<div id="step3.5" class="step hidden">
    <h2>Step 3.5: Define Chapter Sections</h2>

    <div class="section-labeling-container">
        <!-- Left: PDF Viewer -->
        <div class="pdf-viewer-panel">
            <div class="pdf-controls">
                <button onclick="zoomIn()">🔍+</button>
                <button onclick="zoomOut()">🔍-</button>
                <span>Page <span id="current-page"></span> of <span id="total-chapter-pages"></span></span>
            </div>

            <div id="pdf-canvas-container">
                <!-- PDF.js canvas will be rendered here -->
                <canvas id="pdf-canvas"></canvas>

                <!-- Overlay for section markers -->
                <div id="section-markers-overlay">
                    <!-- Colored lines showing section boundaries -->
                </div>
            </div>
        </div>

        <!-- Right: Section Editor -->
        <div class="section-editor-panel">
            <h3>Sections in: <span id="current-chapter-title"></span></h3>

            <button onclick="autoDetectSections()">🤖 Auto-Detect Sections</button>
            <button onclick="addSectionManually()">➕ Add Section Manually</button>

            <div id="sections-list">
                <!-- List of sections -->
                <div class="section-item" data-section-id="1">
                    <div class="section-header">
                        <span class="section-level-badge">Section</span>
                        <span class="section-page">Page 15</span>
                        <button onclick="editSection(1)">✏️</button>
                        <button onclick="deleteSection(1)">🗑️</button>
                    </div>
                    <div class="section-title">Economic Growth in the Reform Era</div>

                    <!-- Subsections (indented) -->
                    <div class="subsection-item" data-section-id="1.1">
                        <span class="section-level-badge">Subsection</span>
                        <span class="section-page">Page 17</span>
                        <div class="section-title">Agricultural Reforms</div>
                    </div>
                </div>
            </div>

            <button class="success" onclick="saveSectionsAndProceed()">
                Save Sections & Continue
            </button>
        </div>
    </div>
</div>
```

### Implementation Steps

#### Phase 1: PDF Viewer (Simple)
1. Add PDF.js library to project
2. Create endpoint to serve PDF pages as images
3. Display PDF in web app with basic navigation

#### Phase 2: Manual Section Marking
1. Add click handler on PDF to mark section breaks
2. Show modal to input section title and level
3. Display section markers on PDF
4. Store sections in processing_state

#### Phase 3: Auto-Detection
1. Implement heuristic section detection
2. Add "Auto-Detect" button that pre-populates sections
3. Allow user to refine auto-detected sections

#### Phase 4: Integration with Summarization
1. Pass section structure to summarization endpoint
2. Update prompt to use section boundaries
3. Generate per-section summaries instead of full-chapter

### Alternative: Simpler Text-Based Approach

If full PDF rendering is too complex, we could use a text-based approach:

**Simplified UI:**
```
Chapter 1 (pages 11-30)

Detected potential sections:
[ ] Page 11: "Opportunities" (Confidence: 95%)
[ ] Page 15: "Historical Context" (Confidence: 80%)
[ ] Page 18: "Modern Implications" (Confidence: 75%)

Add manual section:
Page: [__] Title: [_________________] Level: [Section v]
[Add Section]
```

This avoids PDF.js complexity but loses visual context.

### Recommendation

**Start with Phase 1-2 (PDF viewer + manual marking)**

This provides immediate value without complex auto-detection. Auto-detection (Phase 3) can be added later as an enhancement.

Benefits:
- Visual context helps users find section breaks
- Works for any formatting style
- User has full control
- Can still auto-detect later

### Data Structure

```python
# Stored in processing_state
{
    'session_id': 'book.pdf',
    'chapters': [
        {
            'title': 'Chapter 1: Opportunities',
            'page_start': 11,
            'page_end': 30,
            'sections': [
                {
                    'title': 'Historical Context',
                    'page': 15,
                    'level': 1,  # 1 = section, 2 = subsection, 3 = sub-subsection
                    'subsections': [
                        {
                            'title': 'Pre-Reform Era',
                            'page': 16,
                            'level': 2
                        }
                    ]
                },
                {
                    'title': 'Modern Implications',
                    'page': 18,
                    'level': 1
                }
            ]
        }
    ]
}
```

### Next Steps

1. ✅ Improve TOC extraction (DONE)
2. ⏳ Add PDF.js library to project
3. ⏳ Create `/render_pdf_page` endpoint
4. ⏳ Build PDF viewer UI
5. ⏳ Add section marking functionality
6. ⏳ Integrate with summarization

Would you like me to start implementing the PDF viewer feature?
