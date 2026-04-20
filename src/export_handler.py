from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from io import BytesIO
from datetime import datetime


def generate_export_document(file_name, question, response):
    """
    Generate a Word document with the chat details
    
    Args:
        file_name: Name of the uploaded file
        question: User's question
        response: Bot's response
    
    Returns:
        BytesIO object containing the Word document
    """
    doc = Document()
    
    # Add title
    title = doc.add_heading("Chat Export Report", 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # Add timestamp
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    timestamp_para = doc.add_paragraph(f"Generated on: {timestamp}")
    timestamp_para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    
    # Add separator
    doc.add_paragraph("_" * 80)
    
    # Add Document/File Name section
    doc.add_heading("📄 Document Information", level=1)
    file_para = doc.add_paragraph()
    file_run = file_para.add_run(f"File Name: ")
    file_run.bold = True
    file_run.font.size = Pt(12)
    file_para.add_run(file_name)
    
    doc.add_paragraph()
    
    # Add Question section
    doc.add_heading("❓ Question", level=1)
    question_para = doc.add_paragraph(question)
    question_para.paragraph_format.left_indent = Inches(0.25)
    
    doc.add_paragraph()
    
    # Add Response section
    doc.add_heading("🤖 Bot Response", level=1)
    response_para = doc.add_paragraph(response)
    response_para.paragraph_format.left_indent = Inches(0.25)
    
    doc.add_paragraph()
    
    # Add footer
    doc.add_paragraph("_" * 80)
    footer_para = doc.add_paragraph("Document Assistant Bot - RAG System")
    footer_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer_run = footer_para.runs[0]
    footer_run.font.size = Pt(10)
    footer_run.font.color.rgb = RGBColor(128, 128, 128)
    
    # Save to BytesIO object
    output = BytesIO()
    doc.save(output)
    output.seek(0)
    
    return output
