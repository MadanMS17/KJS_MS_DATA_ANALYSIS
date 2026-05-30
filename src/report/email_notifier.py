import os
import re
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

def send_executive_email(pdf_path, ai_summary, recipient_emails=None):
    """
    Sends an automated email to the C-suite with the AI summary in the body
    and the PDF performance report attached.
    """
    smtp_server = os.environ.get("SMTP_SERVER", "smtp.gmail.com")
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
    sender_email = os.environ.get("SENDER_EMAIL")
    sender_password = os.environ.get("SENDER_PASSWORD")
    
    if not recipient_emails:
        recipient_emails = os.environ.get("RECEIVER_EMAILS", "ceo@jewellerybrand.com,cfo@jewellerybrand.com").split(",")
        
    subject = "KJS Jewellery Brand - Business Operations & Sales Report"
    
    # Render rich HTML body for the email including the AI summary
    formatted_summary_html = ""
    for line in ai_summary.split("\n"):
        line = line.strip()
        if not line:
            continue
        clean_line = line.lstrip("•-* ")
        # Convert **bold** to HTML strong tags robustly using regex
        clean_line = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', clean_line)
        formatted_summary_html += f"<li style='margin-bottom: 8px; color: #2d3748;'>{clean_line}</li>"

    html_content = f"""
    <html>
      <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #e2e8f0; border-radius: 8px;">
        <h2 style="color: #1a365d; border-bottom: 2px solid #744210; padding-bottom: 8px;">KJS JEWELLERY GROUP</h2>
        <p>Dear Executive Team,</p>
        <p>Please find attached the latest daily sales and operations report. Here is the automated AI summary of business performance for your immediate review:</p>
        
        <div style="background-color: #fefcbf; border-left: 4px solid #d69e2e; padding: 15px; border-radius: 4px; margin: 20px 0;">
          <h4 style="margin: 0 0 10px 0; color: #744210;">AI Analytical Insights:</h4>
          <ul style="margin: 0; padding-left: 20px;">
            {formatted_summary_html}
          </ul>
        </div>
        
        <p>Detailed performance tables and category analytics are attached in the PDF report.</p>
        <p style="font-size: 0.9em; color: #718096;">Regards,<br>Operations & Data Analytics Engine</p>
      </body>
    </html>
    """
    
    # Fallback dry-run behavior if credentials are missing
    if not sender_email or not sender_password:
        print("\n=== DRY RUN / MOCK EMAIL DISPATCH ===")
        print(f"Subject: {subject}")
        print(f"To: {', '.join(recipient_emails)}")
        print("Body Content (HTML preview):")
        print(html_content)
        print(f"Attachment file successfully prepared: {pdf_path}")
        print("======================================\n")
        return True
        
    try:
        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = ", ".join(recipient_emails)
        msg['Subject'] = subject
        
        msg.attach(MIMEText(html_content, 'html'))
        
        # Attach the PDF file
        with open(pdf_path, 'rb') as attachment:
            part = MIMEBase('application', 'octet-stream')
            part.set_payload(attachment.read())
            encoders.encode_base64(part)
            part.add_header(
                'Content-Disposition',
                f"attachment; filename= {os.path.basename(pdf_path)}",
            )
            msg.attach(part)
            
        # Secure SMTP setup and login
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, recipient_emails, msg.as_string())
        server.quit()
        
        print(f"Executive report email successfully sent to: {recipient_emails}")
        return True
        
    except Exception as e:
        print(f"Failed to send email: {e}")
        return False

if __name__ == "__main__":
    from src.data.gsheet_connector import get_sales_data
    from src.analysis.sales_metrics import compute_sales_metrics
    from src.ai.insights_generator import generate_ai_executive_summary
    from src.report.pdf_generator import generate_pdf_report
    
    df = get_sales_data()
    metrics = compute_sales_metrics(df)
    summary = generate_ai_executive_summary(metrics)
    pdf = generate_pdf_report(metrics, summary)
    send_executive_email(pdf, summary)
