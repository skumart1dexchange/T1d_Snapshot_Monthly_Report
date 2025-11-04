import boto3
from botocore.exceptions import ClientError
from logger.logger import ReportLogger

logger = ReportLogger(__name__, level="INFO").get_logger()

class S3Actions:
    """
    Wrapper for common S3 operations like uploading content.
    """
    def __init__(self, bucket_name: str, region: str = "us-east-1"):
        self.bucket_name = bucket_name
        self.s3 = boto3.client("s3", region_name=region)

    def upload_string(self, key: str, content: str, content_type: str = "text/csv") -> bool:
        """
        Upload string content to S3.

        Args:
            key (str): S3 object key
            content (str): Content to upload
            content_type (str): MIME type (default: CSV)

        Returns:
            bool: True if upload succeeded, False otherwise
        """
        try:
            self.s3.put_object(
                Bucket=self.bucket_name,
                Key=key,
                Body=content,
                ContentType=content_type
            )
            logger.info(f"[S3Actions] Successfully uploaded {key} to {self.bucket_name}")
            return True
        except ClientError as e:
            logger.error(f"[S3Actions] Upload failed for {key}: {e}")
            return False
