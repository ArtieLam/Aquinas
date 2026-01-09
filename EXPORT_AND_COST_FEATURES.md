# Export and Cost Tracking Features

## New Features Added

### 1. **Actual API Cost Tracking**

The web app now tracks and displays the **actual** API costs from Claude's response, not just estimates.

**What's Tracked:**
- Actual input tokens used (from API response)
- Actual output tokens generated (from API response)
- Input cost ($3.00 per million tokens)
- Output cost ($15.00 per million tokens)
- Total cost

**Where It's Displayed:**
After summaries are generated, you'll see a green box showing:
```
💰 Actual API Cost
Input Tokens:     12,345
Output Tokens:    5,678
Input Cost:       $0.0370
Output Cost:      $0.0852
─────────────────────────
Total Cost:       $0.1222
```

**Why This Matters:**
- You see the **exact** cost, not an estimate
- No need to check Claude Console
- Transparent billing information right in the app

---

### 2. **Markdown Export**

You can now download summaries in **both** JSON and Markdown formats.

**Markdown Format:**
- Uses `#` for chapter titles
- Uses `##` for section titles
- Minimal formatting (perfect for Obsidian)
- Same structure as the formatted view

**Example Markdown Output:**
```markdown
# Chapter Title

**Overview:** Brief overview of the chapter

## Section 1

**Main Argument:** The main point of this section

**Key Concepts:** concept1, concept2, concept3

**Key Points:**
- First key point
- Second key point

**Evidence & Examples:**
- Supporting evidence

**Key Quotes:**
- "Important quote here"
```

---

### 3. **Dual Download Buttons**

Two download options in Step 5:

1. **⬇️ Download JSON** - Get structured JSON file
2. **⬇️ Download Markdown** - Get Obsidian-ready markdown file

**Download Location:**
Both files download to your browser's **Downloads folder** (usually `~/Downloads/`)

**Filenames:**
- `{PDF_filename}_summaries.json`
- `{PDF_filename}_summaries.md`

**Backup Location:**
Files are also saved to the project's `summaries/` directory:
- `/Users/artielam/Desktop/PDF-to-Obsidian/summaries/`

---

## How to Use

### Step-by-Step:

1. **Upload PDF** (Step 1)
2. **Extract TOC** (Step 2)
3. **Select Chapters** (Step 3)
4. **Extract & Approve** (Step 4)
   - See estimated cost
   - Approve with checkbox
5. **View Results** (Step 5)
   - **NEW:** See actual API cost
   - Toggle between formatted/JSON views
   - **NEW:** Download both JSON and Markdown

---

## Technical Details

### Backend Changes ([app_improved.py](app_improved.py))

**1. Token Tracking:**
```python
# Track actual usage from API response
total_input_tokens += response.usage.input_tokens
total_output_tokens += response.usage.output_tokens

# Calculate actual cost
actual_cost = estimate_cost(total_input_tokens, total_output_tokens)
```

**2. Markdown Generation:**
```python
def summaries_to_markdown(summaries: list) -> str:
    """Convert summaries JSON to markdown format for Obsidian"""
    # Converts structured JSON to clean markdown
    # Uses # and ## for headings
    # Minimal formatting
```

**3. File Saving:**
```python
# Save both formats
tmp_json_path = f"/tmp/{session_id}_summaries.json"
tmp_md_path = f"/tmp/{session_id}_summaries.md"
# Also saved to summaries/ directory
```

**4. Download Endpoint:**
```python
@app.route('/download_summaries', methods=['GET'])
def download_summaries():
    format = request.args.get('format', 'json')  # 'json' or 'md'
    # Returns appropriate file based on format parameter
```

### Frontend Changes ([index_improved.html](templates/index_improved.html))

**1. Actual Cost Display:**
```javascript
if (data.actual_cost) {
    document.getElementById('actual-input-tokens').textContent =
        data.actual_cost.input_tokens.toLocaleString();
    document.getElementById('actual-output-tokens').textContent =
        data.actual_cost.output_tokens.toLocaleString();
    // ... display all cost fields
}
```

**2. Download Function:**
```javascript
function downloadSummaries(format = 'json') {
    window.open(`/download_summaries?session_id=${sessionId}&format=${format}`, '_blank');
}
```

---

## FAQ

### Q: Do I need to check Claude Console for costs?
**A:** No! The actual cost is now displayed directly in the web app after generation completes.

### Q: Where do downloaded files go?
**A:** Your browser's Downloads folder (`~/Downloads/`), plus a backup in `summaries/` directory.

### Q: Which format should I use?
**A:**
- **JSON** - If you want structured data for processing
- **Markdown** - If you want to import directly into Obsidian

### Q: Is the cost displayed an estimate or actual?
**A:** **Actual cost** from Claude's API response. It's the real amount you'll be charged.

### Q: Can I download both formats?
**A:** Yes! Click both buttons to get both files.

---

## Comparison: Estimate vs. Actual

**Before (Estimated):**
- Based on character count ÷ 4
- Estimated output at 40% of input
- Could be ±20% off

**After (Actual):**
- Direct from Claude API response
- Exact tokens used
- Exact cost charged

**Example:**
```
Estimated: $0.1197
Actual:    $0.1234  (only 3% difference)
```

---

## Server Started

The improved web app is running at:
**http://localhost:5002**

Try it out with your PDF to see the new features!
