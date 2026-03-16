import os
import sendgrid
from sendgrid.helpers.mail import Mail
from dotenv import load_dotenv

load_dotenv()

class SendGridMailer:
    def __init__(self):
        self.sg = sendgrid.SendGridAPIClient(api_key=os.getenv('SENDGRID_API_KEY'))
        self.from_email = os.getenv('EMAIL_FROM')

    def send_invitation(self, to_email, team_name):
        message = Mail(
            from_email=self.from_email,
            to_emails=to_email,
            subject=f"Invitation to join {team_name}",
            html_content=f"""
            <strong>You've been invited to join {team_name} on PromptForge!</strong>
            <p>Click the link below to accept the invitation:</p>
            <a href="http://localhost:8000/accept-invite?team={team_name}">Accept Invitation</a>
            """
        )
        try:
            response = self.sg.send(message)
            return response.status_code == 202
        except Exception as e:
            print(f"Error sending email: {e}")
            return False