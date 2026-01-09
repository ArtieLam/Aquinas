# 🎓 Aquinas - Intelligent Book Summarizer

> Transform academic PDFs into structured, hierarchical summaries powered by Claude AI

Aquinas is a sophisticated web application that extracts tables of contents from PDFs, intelligently identifies chapter structures and sections, and generates comprehensive summaries using Anthropic's Claude API. Perfect for researchers, students, and avid readers who need to quickly understand complex academic texts.

## ✨ Features

### 📚 Smart TOC Extraction
- **Embedded TOC Detection**: Automatically extracts table of contents from PDF metadata
- **Manual TOC Extraction**: Extract TOC from specified page ranges
- **Hierarchical Structure**: Preserves 3-level hierarchy (Chapters → Sections → Subsections)
- **Visual Hierarchy Display**: Color-coded entries with indentation
- **Intelligent Page Ranges**: Higher-level sections automatically span their children

### 🎯 Advanced Section Detection
- **Pre-populated Sections**: Sections from embedded TOC automatically loaded
- **Interactive PDF Viewer**: Mark sections visually on PDF pages
- **Text Selection**: Mark sections by selecting text directly
- **Auto-detection**: AI-powered section boundary detection
- **Multi-level Support**: Track subsections and sub-subsections

### 🤖 AI-Powered Summarization
- **Multiple Prompt Strategies**: Choose from hierarchical, thematic, adaptive, or critical approaches
- **Custom Prompts**: Create and save your own summarization templates
- **Signposting Preservation**: Maintains author's structural markers (First, Second, Third...)
- **Contextual Analysis**: Different treatment for conclusions vs. substantive sections
- **Subsection Coverage**: Ensures at least one bullet point per subsection

### 💰 Cost Transparency
- **Real-time Token Tracking**: See exact input/output token counts
- **Precise Cost Calculation**: Uses current Anthropic API pricing
- **API Activity Log**: Monitor all API calls with timestamps
- **Cost Breakdown**: Detailed input + output cost display

### 🎨 Beautiful Themes
- **Classic Blue**: Clean professional interface
- **Burgundy**: Elegant scholarly aesthetic
- **Dark Mode**: Easy on the eyes for long sessions
- **Theme Persistence**: Remembers your preference

### 📤 Export Options
- **Markdown Format**: Ready for Obsidian, Notion, or any markdown editor
- **JSON Format**: Structured data for further processing
- **Formatted View**: Beautiful in-browser display
- **Raw JSON View**: Inspect the complete data structure

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Anthropic API Key ([Get one here](https://console.anthropic.com/))

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/yourusername/aquinas.git
cd aquinas
```

2. **Create virtual environment**
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Run the application**
```bash
python app_improved.py
```

5. **Open in browser**
```
http://localhost:5002
```

## 📖 Usage Guide

### Step 1: Upload Your PDF
- Select an academic book or paper in PDF format
- Aquinas will detect if an embedded TOC exists

### Step 2: Extract Table of Contents
**Option A: Use Embedded TOC**
- If detected, click "Load Embedded TOC"
- Review all hierarchical levels (Parts, Chapters, Sections)
- Adjust levels as needed (some "Parts" might actually be chapters)
- Edit page ranges manually if needed

**Option B: Manual Extraction**
- Specify the page range where TOC appears
- Aquinas will parse chapter titles and page numbers
- Verify and adjust extracted entries

### Step 3: Select Chapters
- Choose which chapters to summarize
- See section counts for each chapter
- Chapters with pre-loaded sections show a ✓ indicator

### Step 3.5: Mark Sections (Optional)
- Load each chapter in the PDF viewer
- Pre-loaded sections appear automatically
- Add, edit, or remove section markers
- Use text selection or manual page specification

### Step 4: Review Cost & Generate
- See estimated token usage and cost
- Select a summarization prompt strategy
- Click "Show API Activity Log" to monitor progress
- Approve and generate summaries

### Step 5: View & Download
- Switch between Formatted, Markdown, and JSON views
- Download .md file for Obsidian
- Download .json for data processing

## 🛠️ Technical Details

### Architecture
- **Backend**: Flask (Python)
- **PDF Processing**: pdfplumber + PyMuPDF
- **AI**: Anthropic Claude API (Sonnet 4)
- **Frontend**: Vanilla JavaScript + PDF.js

### Key Files
```
aquinas/
├── app_improved.py              # Main Flask application
├── pdf_to_obsidian.py          # PDF processing & TOC extraction
├── templates/
│   └── index_improved.html     # Single-page web application
├── summaries/                  # Generated summaries saved here
├── uploads/                    # Temporary PDF storage
└── requirements.txt            # Python dependencies
```

### API Pricing (Approximate)
- Input tokens: $3 per million tokens
- Output tokens: $15 per million tokens
- Typical book chapter: $0.05 - $0.15 per summary
- 300-page book (15 chapters): ~$1.50 - $2.50 total

## 🎯 Advanced Features

### Custom Prompts
1. Navigate to Step 4
2. Expand "View/Edit Selected Prompt"
3. Modify the template
4. Click "Save as New Custom Prompt"
5. Your prompt appears in the dropdown for future use

### Section Treatment Guidelines
Aquinas intelligently adjusts detail level based on:
- **Sections with subsections**: At least 1 bullet per subsection
- **Short sections (< 2 pages)**: Brief treatment
- **Conclusions/Summaries**: Key takeaways only
- **Main sections**: Full detailed analysis

### Page Offset
If your PDF has preamble pages (copyright, dedication, etc.), set the page offset in Step 2 to align PDF pages with book page numbers.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request. For major changes, please open an issue first to discuss what you would like to change.

### Development Setup
```bash
# Install development dependencies
pip install -r requirements.txt

# Run in debug mode
FLASK_ENV=development python app_improved.py
```

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Built with [Anthropic Claude](https://www.anthropic.com/) API
- PDF processing powered by [pdfplumber](https://github.com/jsvine/pdfplumber) and [PyMuPDF](https://pymupdf.readthedocs.io/)
- PDF viewing with [PDF.js](https://mozilla.github.io/pdf.js/)
- Inspired by the need for efficient academic literature review

## 🗺️ Roadmap

- [ ] Batch processing for multiple books
- [ ] Integration with Zotero
- [ ] Support for other AI providers (OpenAI, Google)
- [ ] Compare summaries from different prompts
- [ ] Export to Anki flashcards
- [ ] Citation extraction and linking

---

**Made with ❤️ for researchers, by researchers**
