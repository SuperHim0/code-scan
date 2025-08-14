#!/usr/bin/env python3
"""
Generate PDF from HTML report using WeasyPrint
"""
import argparse
import pathlib
from weasyprint import HTML, CSS
from weasyprint.text.fonts import FontConfiguration

def main():
    parser = argparse.ArgumentParser(description='Generate PDF from HTML report')
    parser.add_argument('--html', required=True, help='Input HTML file path')
    parser.add_argument('--pdf', required=True, help='Output PDF file path')
    args = parser.parse_args()
    
    html_path = pathlib.Path(args.html)
    pdf_path = pathlib.Path(args.pdf)
    
    if not html_path.exists():
        print(f"Error: HTML file not found: {html_path}")
        return 1
    
    try:
        # Create font configuration
        font_config = FontConfiguration()
        
        # Basic CSS for PDF generation
        css = CSS(string='''
            @page {
                size: A4;
                margin: 2cm;
            }
            body {
                font-family: Arial, sans-serif;
                font-size: 12px;
                line-height: 1.4;
            }
            .header {
                border-bottom: 2px solid #333;
                margin-bottom: 20px;
                padding-bottom: 10px;
            }
            .summary-card {
                border: 1px solid #ddd;
                padding: 15px;
                margin: 10px 0;
                border-radius: 5px;
            }
            table {
                width: 100%;
                border-collapse: collapse;
                margin: 10px 0;
                font-size: 10px;
            }
            th, td {
                border: 1px solid #ddd;
                padding: 8px;
                text-align: left;
            }
            th {
                background-color: #f5f5f5;
                font-weight: bold;
            }
            .severity-error { color: #d32f2f; font-weight: bold; }
            .severity-warning { color: #f57c00; font-weight: bold; }
            .severity-note { color: #1976d2; }
        ''', font_config=font_config)
        
        # Generate PDF
        html_doc = HTML(filename=str(html_path))
        html_doc.write_pdf(str(pdf_path), stylesheets=[css], font_config=font_config)
        
        print(f"✅ PDF generated successfully: {pdf_path}")
        return 0
        
    except Exception as e:
        print(f"❌ Error generating PDF: {e}")
        return 1

if __name__ == '__main__':
    exit(main())