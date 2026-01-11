# Claude Code Skills for Aquinas Project

This directory contains specialized skills that help Claude provide better assistance for the Aquinas (PDF-to-Obsidian) project.

## What Are Skills?

Skills are context files that give Claude specialized expertise in specific domains. When you reference a skill, Claude gains deep knowledge about that topic and can provide more targeted, expert-level assistance.

## Available Skills

### 1. **pdf-analysis-expert.md**
**When to use**: Working with PDF extraction, parsing, or structure issues

**Topics covered**:
- Embedded TOC vs. OCR vs. text-based extraction
- Page numbering offsets and schemes
- PDF structure debugging
- PyMuPDF, pdfplumber, and other libraries

**Example prompts**:
- "The embedded TOC isn't extracting correctly from this PDF"
- "Why is the page numbering off by 15 pages?"
- "Should I use PyMuPDF or pdfplumber for table extraction?"

### 2. **academic-summarization-specialist.md**
**When to use**: Designing or refining summarization prompts, understanding different reading strategies

**Topics covered**:
- Discipline-specific reading strategies (history, philosophy, science, literature)
- Summary types (descriptive, analytical, synthesis, practical)
- Prompt design principles for LLMs
- Quality indicators for good summaries

**Example prompts**:
- "How should I adapt the prompt for a sociology textbook?"
- "I need a prompt for philosophical texts that tracks logical arguments"
- "The summaries are too generic - how do I make them more specific?"

### 3. **flask-web-app-debugger.md**
**When to use**: Troubleshooting web app issues, JavaScript errors, server problems

**Topics covered**:
- Systematic debugging approach (client vs. server)
- Common Flask issues and solutions
- file:// vs. http:// differences
- JavaScript debugging in Flask templates
- Network debugging with DevTools and curl

**Example prompts**:
- "Upload is failing with 'Failed to fetch'"
- "The changes I made aren't showing up in the browser"
- "How do I test if the server endpoint is working?"

### 4. **prompt-engineering-historical-analysis.md**
**When to use**: Creating or refining prompts for history books, understanding historical analysis

**Topics covered**:
- Types of historical writing (narrative, analytical, social, intellectual, etc.)
- Historical analysis framework (actors, events, causation, chronology)
- Prompt design patterns for history
- Handling historiographical debates
- Multi-factor causation analysis

**Example prompts**:
- "How should I structure a prompt for biographical history?"
- "The prompt isn't capturing causal chains properly"
- "I need to track historical debates in the summaries"

## How to Use These Skills

### In Claude Code (CLI)

Skills in the `.claude/skills/` directory are automatically available. Just reference the topic in your conversation:

```
You: "Using your PDF analysis expertise, can you help me debug
why the embedded TOC is showing the wrong page numbers?"
```

Claude will recognize the topic and apply the relevant skill context.

### In Claude.ai (Web Interface)

You can manually upload these skill files as "Projects" or reference them:

```
You: "I'm uploading the pdf-analysis-expert.md skill.
Please use this context to help me debug my PDF extraction issue."
```

### Saving Custom Skills

You can create your own skills for project-specific knowledge:

**Example: Create `.claude/skills/aquinas-architecture.md`**
```markdown
# Aquinas Application Architecture

## File Structure
- app_improved.py: Main Flask application
- pdf_to_obsidian.py: PDF processing and extraction
- templates/index_improved.html: Web interface

## Key Functions
- extract_embedded_toc(): Extracts TOC from PDF metadata
- summarize_chapters(): Generates AI summaries with Claude API
- [etc...]

## Design Patterns
- [Document your specific patterns and decisions]
```

Then reference it: "Using the Aquinas architecture skill, help me add a new feature..."

## When to Reference a Skill

**Use skills when**:
- ✓ You need specialized domain expertise
- ✓ You're troubleshooting complex issues
- ✓ You want Claude to follow specific methodologies
- ✓ You need consistent approaches across sessions

**Don't need skills for**:
- ✗ Simple questions with obvious answers
- ✗ General programming help
- ✗ One-off tasks that don't need deep expertise

## Combining Skills

You can reference multiple skills in one conversation:

```
You: "Using both the academic-summarization-specialist and
prompt-engineering-historical-analysis skills, help me design
a prompt for military history books that tracks battles,
commanders, and tactical decisions."
```

## Updating Skills

Skills are markdown files - you can edit them anytime:

1. Open the `.md` file in your editor
2. Add new sections, examples, or best practices
3. Save the file
4. The updated skill is immediately available

## Contributing Your Own Skills

As you work on Aquinas and discover patterns, create new skills:

**Good skill topics**:
- Domain expertise (e.g., "chemistry-textbook-analysis")
- Project-specific knowledge (e.g., "obsidian-vault-organization")
- Workflow patterns (e.g., "academic-note-taking-strategies")
- Tool expertise (e.g., "anthropic-api-optimization")

**Skill template**:
```markdown
# [Skill Name]

Brief description of what this skill covers.

## Core Expertise Areas

### 1. First Topic
Content...

### 2. Second Topic
Content...

## Best Practices

- List of key practices
- Patterns to follow
- Common pitfalls to avoid

## Examples

Concrete examples of applying this skill.
```

## Questions?

If you're unsure which skill to use, just describe your problem naturally. Claude will recognize relevant topics and apply appropriate expertise.

Happy summarizing! 📚
