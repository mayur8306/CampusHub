import os
import smtplib
from email.message import EmailMessage

def send_certificate_email(student_email: str, student_name: str, event_name: str, file_path: str):
    smtp_host = os.getenv("SMTP_HOST")
    smtp_port = os.getenv("SMTP_PORT", 587)
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASS")
    
    if not smtp_host:
        print(f"Warning: SMTP_HOST not configured. Skipping email to {student_email}")
        return False
        
    try:
        msg = EmailMessage()
        msg["Subject"] = f"Your Certificate for {event_name}"
        msg["From"] = smtp_user or "noreply@campushub.edu"
        msg["To"] = student_email
        
        msg.set_content(
            f"Dear {student_name},\n\n"
            f"Congratulations on attending {event_name}!\n"
            f"Please find your certificate attached.\n\n"
            f"Best regards,\nCampusHub Team"
        )
        
        with open(file_path, "rb") as f:
            pdf_data = f.read()
            
        msg.add_attachment(pdf_data, maintype="application", subtype="pdf", filename=os.path.basename(file_path))
        
        with smtplib.SMTP(smtp_host, int(smtp_port)) as server:
            server.starttls()
            if smtp_user and smtp_pass:
                server.login(smtp_user, smtp_pass)
            server.send_message(msg)
            
        print(f"Successfully sent certificate email to {student_email}")
        return True
    except Exception as e:
        print(f"Failed to send certificate email to {student_email}: {str(e)}")
        return False

