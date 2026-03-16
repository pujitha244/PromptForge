import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()

class SMTPMailer: 
    def __init__(self):
        self.smtp_server = os.getenv('SMTP_SERVER')
        self.smtp_port = int(os.getenv('SMTP_PORT'))
        self.smtp_username = os.getenv('SMTP_USERNAME')
        self.smtp_password = os.getenv('SMTP_PASSWORD')
        self.from_email = os.getenv('EMAIL_FROM')

    def send_invitation(self, to_email, team_name, token):
        """Send invitation email with proper URL"""
        from config import Config
        accept_url = f"http://{Config.API_HOST}:{Config.API_PORT}/accept-invite?token={token}"
        msg = MIMEMultipart()
        msg['From'] = self.from_email
        msg['To'] = to_email
        msg['Subject'] = f"Invitation to join {team_name}"
        
        body = f"""
        <strong>You've been invited to join {team_name} on PromptForge!</strong>
        <p>Click the link below to accept the invitation:</p>
        <a href="{accept_url}">Accept Invitation</a>
        <p>This invitation will expire in 7 days.</p>
        """
        
        msg.attach(MIMEText(body, 'html'))
        
        try:
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_username, self.smtp_password)
                server.send_message(msg)
            return True
        except Exception as e:
            print(f"Error sending email: {e}")
            return False