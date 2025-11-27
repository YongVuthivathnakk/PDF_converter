from docx import Document
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
import os

class DocToPDFConverter:
    def __init__(self):
        self.supported_formats = ['.docx', '.doc']
    
    def convert_docx_to_pdf(self, docx_path, pdf_path):
        """Convert DOCX file to PDF"""
        try:
            # Read DOCX file
            doc = Document(docx_path)
            
            # Create PDF document
            pdf = SimpleDocTemplate(
                pdf_path,
                pagesize=letter,
                rightMargin=72,
                leftMargin=72,
                topMargin=72,
                bottomMargin=18
            )
            
            # Prepare styles
            styles = getSampleStyleSheet()
            styles.add(ParagraphStyle(
                name='Normal_Center',
                parent=styles['Normal'],
                alignment=1,  # Center alignment
                spaceAfter=12
            ))
            
            # Build content
            content = []
            
            # Add title if exists
            if doc.paragraphs:
                title = doc.paragraphs[0].text.strip()
                if title:
                    content.append(Paragraph(title, styles['Heading1']))
                    content.append(Spacer(1, 0.2*inch))
            
            # Add all paragraphs
            for paragraph in doc.paragraphs:
                text = paragraph.text.strip()
                if text and text != title:
                    content.append(Paragraph(text, styles['Normal']))
                    content.append(Spacer(1, 0.1*inch))
            
            # Add tables if any
            for table in doc.tables:
                table_data = []
                for row in table.rows:
                    row_data = []
                    for cell in row.cells:
                        row_data.append(cell.text)
                    table_data.append(row_data)
                
                # Simple table representation
                if table_data:
                    table_text = "Table: " + " | ".join(table_data[0])
                    content.append(Paragraph(table_text, styles['Normal']))
                    content.append(Spacer(1, 0.1*inch))
            
            # Build PDF
            pdf.build(content)
            return True, "Conversion successful!"
            
        except Exception as e:
            return False, f"Conversion failed: {str(e)}"
    
    def is_supported_format(self, file_path):
        """Check if file format is supported"""
        _, ext = os.path.splitext(file_path)
        return ext.lower() in self.supported_formats
    
    def get_file_info(self, file_path):
        """Get basic file information for educational purposes"""
        try:
            file_stats = os.stat(file_path)
            return {
                'file_name': os.path.basename(file_path),
                'file_size': f"{file_stats.st_size / 1024:.2f} KB",
                'file_path': file_path,
                'supported_format': self.is_supported_format(file_path)
            }
        except Exception as e:
            return {'error': str(e)}