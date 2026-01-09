#!/usr/bin/env python3
"""
Flask web interface for PDF to Obsidian
"""

from flask import Flask, render_template, request, jsonify, send_file
import os
import json
import logging
from pdf_to_obsidian import (
    PDFProcessor, TOCExtractor, TOCEnhancer,
    TOCEntry, print_toc_tree
)

# Configure logging
logging.basicConfig(
    filename='app.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

# Also log to console
console = logging.StreamHandler()
console.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
console.setFormatter(formatter)
logging.getLogger('').addHandler(console)

logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = '/tmp/uploads'
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Store processing state
processing_state = {}


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/upload', methods=['POST'])
def upload_pdf():
    """Handle PDF upload and initial analysis"""
    logger.info("PDF upload request received")
    
    if 'pdf' not in request.files:
        logger.warning("No file uploaded in request")
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['pdf']
    if file.filename == '':
        logger.warning("Empty filename in upload")
        return jsonify({'error': 'No file selected'}), 400
    
    if not file.filename.endswith('.pdf'):
        logger.warning(f"Invalid file type uploaded: {file.filename}")
        return jsonify({'error': 'File must be a PDF'}), 400
    
    # Save file
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
    file.save(filepath)
    logger.info(f"PDF saved to: {filepath}")
    
    # Initialize PDF processor
    pdf = PDFProcessor(filepath)
    pdf.open()
    logger.info(f"PDF opened successfully: {file.filename} ({pdf.total_pages} pages)")
    
    # Store in state
    session_id = file.filename
    processing_state[session_id] = {
        'pdf': pdf,
        'filepath': filepath,
        'total_pages': pdf.total_pages
    }
    
    logger.info(f"Session created: {session_id}")
    return jsonify({
        'session_id': session_id,
        'total_pages': pdf.total_pages,
        'filename': file.filename
    })


@app.route('/extract_toc', methods=['POST'])
def extract_toc():
    """Extract basic TOC from specified pages"""
    data = request.json
    session_id = data.get('session_id')
    toc_start = int(data.get('toc_start'))
    toc_end = int(data.get('toc_end'))
    
    logger.info(f"TOC extraction request: session={session_id}, pages={toc_start}-{toc_end}")
    
    if session_id not in processing_state:
        logger.error(f"Session not found: {session_id}")
        return jsonify({'error': 'Session not found'}), 404
    
    pdf = processing_state[session_id]['pdf']
    
    try:
        extractor = TOCExtractor(pdf)
        basic_toc = extractor.extract_basic_toc(toc_start, toc_end)
        logger.info(f"Basic TOC extracted: {len(basic_toc)} entries")
        
        # Find page numbers for entries that don't have them
        if basic_toc:
            basic_toc = extractor.find_title_pages(basic_toc, toc_start + 1)
            logger.info(f"Page numbers found for TOC entries")
        
        processing_state[session_id]['basic_toc'] = basic_toc
        
        logger.info(f"TOC processing completed for session {session_id}")
        return jsonify({
            'toc_entries': len(basic_toc),
            'toc': basic_toc
        })
    
    except Exception as e:
        logger.error(f"Error in extract_toc for session {session_id}: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/enhance_structure', methods=['POST'])
def enhance_structure():
    """Enhance TOC with hierarchical structure for selected chapters"""
    data = request.json
    session_id = data.get('session_id')
    api_key = data.get('api_key')
    selected_chapters = data.get('selected_chapters', [])

    logger.info(f"Structure enhancement request: session={session_id}, chapters={len(selected_chapters)}")

    if session_id not in processing_state:
        logger.error(f"Session not found: {session_id}")
        return jsonify({'error': 'Session not found'}), 404

    if not selected_chapters:
        logger.warning(f"No chapters selected for session {session_id}")
        return jsonify({'error': 'No chapters selected'}), 400

    state = processing_state[session_id]
    pdf = state['pdf']

    try:
        logger.info(f"Initializing TOCEnhancer for session {session_id}")
        enhancer = TOCEnhancer(api_key=api_key)

        # Process each selected chapter
        structure = []
        for chapter_data in selected_chapters:
            title = chapter_data['title']
            page_start = chapter_data['page_start']
            page_end = chapter_data['page_end']

            logger.info(f"Processing chapter: {title} (pages {page_start}-{page_end})")

            # Create chapter entry
            chapter = TOCEntry(
                title=title,
                level=0,
                page_start=page_start,
                page_end=page_end
            )

            # Extract chapter text
            try:
                chapter_text = pdf.extract_text_range(page_start, page_end)

                # Enhance with Claude
                sections = enhancer.enhance_chapter_structure(title, chapter_text)
                chapter.children = sections
                logger.info(f"  Found {len(sections)} sections in '{title}'")

            except Exception as e:
                logger.error(f"  Error processing chapter '{title}': {e}")

            structure.append(chapter)

        # Store structure
        processing_state[session_id]['structure'] = structure
        logger.info(f"Structure enhancement completed: {len(structure)} chapters processed")

        # Convert to dict for JSON
        structure_dict = [entry.to_dict() for entry in structure]

        return jsonify({
            'chapters_processed': len(structure),
            'structure': structure_dict
        })

    except Exception as e:
        logger.error(f"Error in enhance_structure for session {session_id}: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/download_json', methods=['GET'])
def download_json():
    """Download structure as JSON"""
    session_id = request.args.get('session_id')
    
    logger.info(f"JSON download request: session={session_id}")
    
    if session_id not in processing_state:
        logger.error(f"Session not found for download: {session_id}")
        return jsonify({'error': 'Session not found'}), 404
    
    structure = processing_state[session_id].get('structure')
    if not structure:
        logger.warning(f"No structure available for download: session {session_id}")
        return jsonify({'error': 'No structure available'}), 400
    
    # Save to temp file
    output_path = f"/tmp/{session_id}_structure.json"
    with open(output_path, 'w') as f:
        json.dump([entry.to_dict() for entry in structure], f, indent=2)
    
    logger.info(f"JSON file created for download: {output_path}")
    return send_file(output_path, as_attachment=True, download_name=f"{session_id}_structure.json")


if __name__ == '__main__':
    logger.info("Starting PDF to Obsidian Flask application")
    print("\n" + "="*60)
    print("PDF to Obsidian Web Interface")
    print("="*60)
    print("\nStarting server on http://localhost:5002")
    print("Press Ctrl+C to stop\n")
    
    try:
        app.run(debug=True, host='0.0.0.0', port=5002)
    except Exception as e:
        logger.error(f"Application startup failed: {str(e)}")
        raise
