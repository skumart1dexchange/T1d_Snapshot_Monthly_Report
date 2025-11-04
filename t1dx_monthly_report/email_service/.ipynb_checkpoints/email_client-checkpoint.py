import boto3
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from config.settings import AWS_REGION
from logger.logger import ReportLogger
from io import BytesIO, BufferedReader
from pathlib import Path
from datetime import datetime

logger = ReportLogger(__name__).get_logger()


class SESEmailClient:
    """Wrapper for AWS SES to send emails with attachments (file paths or in-memory buffers)."""

    def __init__(self, region_name: str = AWS_REGION):
        self.client = boto3.client("ses", region_name=region_name)

    def send_email(
        self,
        sender: str,
        recipients: list[str],
        subject: str,
        html_body: str = None,
        text_body: str = None,
        attachments: list = None,
    ):
        if not recipients:
            raise ValueError("Recipients list cannot be empty")

        # Create MIME container
        msg = MIMEMultipart("mixed")
        msg["Subject"] = subject
        msg["From"] = sender
        msg["To"] = ", ".join(recipients)

        # Alternative part (text + html)
        msg_body = MIMEMultipart("alternative")
        if text_body:
            msg_body.attach(MIMEText(text_body, "plain", "utf-8"))
        if html_body:
            msg_body.attach(MIMEText(html_body, "html", "utf-8"))
        msg.attach(msg_body)

        # Attach files (paths, BytesIO, or dicts with buffers)
        if attachments:
            for attachment in attachments:
                try:
                    if isinstance(attachment, dict):
                        # dict with buffer
                        buffer = attachment.get("buffer")
                        file_name = attachment.get("filename", "attachment.xlsx")
                        if buffer and isinstance(buffer, (BytesIO, BufferedReader)):
                            buffer.seek(0)
                            part = MIMEApplication(buffer.read())
                            part.add_header(
                                "Content-Disposition",
                                f'attachment; filename="{file_name}"'
                            )
                            msg.attach(part)
                    elif isinstance(attachment, (BytesIO, BufferedReader)):
                        # raw buffer object
                        attachment.seek(0)
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M")
                        file_name = f"T1DX_Monthly_Report_{timestamp}.xlsx"
                        part = MIMEApplication(attachment.read())
                        part.add_header(
                            "Content-Disposition",
                            f'attachment; filename="{file_name}"'
                        )
                        msg.attach(part)
                    else:
                        # assume file path
                        path_obj = Path(attachment)
                        file_name = path_obj.name
                        with open(path_obj, "rb") as f:
                            part = MIMEApplication(f.read())
                            part.add_header(
                                "Content-Disposition",
                                f'attachment; filename="{file_name}"'
                            )
                            msg.attach(part)
                except Exception as e:
                    logger.error(f"Failed to attach {attachment}: {e}", exc_info=True)

        # Send via SES RawEmail
        try:
            response = self.client.send_raw_email(
                Source=sender,
                Destinations=recipients,
                RawMessage={"Data": msg.as_string()},
            )
            logger.info(f"Email with attachments sent successfully. MessageId: {response['MessageId']}")
            return response
        except Exception as e:
            logger.error(f"Failed to send email: {e}", exc_info=True)
            raise
