import logging
from .email_client import SESEmailClient
from .email_builder import EmailBuilder
from config.settings import SES_SENDER, SES_RECIPIENTS

logger = logging.getLogger(__name__)

class EmailService:
    """High-level orchestration for sending reports."""

    def __init__(self, region_name="us-east-1"):
        self.sender = SES_SENDER
        self.recipients = SES_RECIPIENTS
        self.client = SESEmailClient(region_name=region_name)
        self.builder = EmailBuilder()

    def send_validation_error_report(self, subject, context):
        html_body, text_body = self.builder.build_validation_error(context)
        return self.client.send_email(self.sender, self.recipients, subject, html_body, text_body)

    def send_success_report(self, subject, context, attachments=None):
        """Send success email with optional attachments (e.g., Excel file)."""
        html_body, text_body = self.builder.build_success_report(context)
        return self.client.send_email(
            sender=self.sender,
            recipients=self.recipients,
            subject=subject,
            html_body=html_body,
            text_body=text_body,
            attachments=attachments
        )

    def send_health_check_report(self, subject, context):
        html_body, text_body = self.builder.build_health_check(context)
        return self.client.send_email(self.sender, self.recipients, subject, html_body, text_body)
