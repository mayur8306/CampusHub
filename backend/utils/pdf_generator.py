import os
from reportlab.lib.pagesizes import landscape, A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from reportlab.lib import colors
from datetime import datetime

# Make sure directory exists
CERT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "certs")
try:
    os.makedirs(CERT_DIR, exist_ok=True)
except OSError:
    pass

def generate_certificate_pdf(
    certificate_number: str,
    student_name: str,
    event_name: str,
    committee_name: str,
    event_date: str,
    issue_date: datetime
) -> str:
    filename = f"{certificate_number}.pdf"
    filepath = os.path.join(CERT_DIR, filename)
    
    # Use BytesIO if on Vercel to avoid disk write, but reportlab can write to BytesIO
    import io
    pdf_buffer = io.BytesIO()
    
    # Create the PDF in Landscape A4
    c = canvas.Canvas(pdf_buffer, pagesize=landscape(A4))
    width, height = landscape(A4)

    # Draw Border
    c.setStrokeColor(colors.HexColor("#1e3a8a"))
    c.setLineWidth(10)
    c.rect(0.5 * inch, 0.5 * inch, width - 1 * inch, height - 1 * inch)
    
    # Draw Inner Border
    c.setStrokeColor(colors.HexColor("#3b82f6"))
    c.setLineWidth(2)
    c.rect(0.6 * inch, 0.6 * inch, width - 1.2 * inch, height - 1.2 * inch)
    
    # CampusHub Branding
    c.setFont("Helvetica-Bold", 36)
    c.setFillColor(colors.HexColor("#1e3a8a"))
    c.drawCentredString(width / 2.0, height - 1.5 * inch, "CampusHub")
    
    # Title
    c.setFont("Helvetica-Bold", 28)
    c.setFillColor(colors.HexColor("#334155"))
    c.drawCentredString(width / 2.0, height - 2.5 * inch, "CERTIFICATE OF PARTICIPATION")
    
    # Subtitle
    c.setFont("Helvetica", 14)
    c.setFillColor(colors.HexColor("#64748b"))
    c.drawCentredString(width / 2.0, height - 3.0 * inch, "This is to certify that")
    
    # Student Name
    c.setFont("Helvetica-Bold", 32)
    c.setFillColor(colors.HexColor("#0f172a"))
    c.drawCentredString(width / 2.0, height - 3.8 * inch, student_name)
    
    # Description
    c.setFont("Helvetica", 14)
    c.setFillColor(colors.HexColor("#475569"))
    c.drawCentredString(width / 2.0, height - 4.5 * inch, "has successfully participated in the event")
    
    # Event Name
    c.setFont("Helvetica-Bold", 20)
    c.setFillColor(colors.HexColor("#1d4ed8"))
    c.drawCentredString(width / 2.0, height - 5.0 * inch, event_name)
    
    # Committee & Date
    c.setFont("Helvetica", 14)
    c.setFillColor(colors.HexColor("#475569"))
    c.drawCentredString(width / 2.0, height - 5.5 * inch, f"organized by {committee_name} on {event_date}")
    
    # Footer Details (Left)
    c.setFont("Helvetica", 10)
    c.setFillColor(colors.HexColor("#94a3b8"))
    c.drawString(1.0 * inch, 1.2 * inch, f"Certificate No: {certificate_number}")
    c.drawString(1.0 * inch, 1.0 * inch, f"Issued On: {issue_date.strftime('%Y-%m-%d')}")
    
    # Signature (Right)
    c.setStrokeColor(colors.HexColor("#000000"))
    c.setLineWidth(1)
    c.line(width - 3.0 * inch, 1.4 * inch, width - 1.0 * inch, 1.4 * inch)
    c.setFont("Helvetica", 12)
    c.setFillColor(colors.HexColor("#000000"))
    c.drawCentredString(width - 2.0 * inch, 1.1 * inch, "Authorized Signatory")
    
    c.save()
    pdf_bytes = pdf_buffer.getvalue()
    
    try:
        import cloudinary
        import cloudinary.uploader
        
        cloud_name = os.getenv("CLOUDINARY_CLOUD_NAME")
        api_key = os.getenv("CLOUDINARY_API_KEY")
        api_secret = os.getenv("CLOUDINARY_API_SECRET")
        
        if cloud_name and api_key and api_secret:
            cloudinary.config(cloud_name=cloud_name, api_key=api_key, api_secret=api_secret)
            upload_result = cloudinary.uploader.upload(pdf_bytes, folder="campushub/certs", resource_type="raw", public_id=certificate_number)
            return upload_result.get('secure_url')
    except Exception:
        pass
        
    try:
        with open(filepath, 'wb') as f:
            f.write(pdf_bytes)
        return f"/static/certs/{filename}"
    except OSError:
        raise RuntimeError("Cloudinary not configured and local filesystem is read-only. Cannot generate certificates.")

