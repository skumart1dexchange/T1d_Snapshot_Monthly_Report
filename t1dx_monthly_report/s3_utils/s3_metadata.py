import boto3
from collections import defaultdict
from datetime import datetime
from dateutil.relativedelta import relativedelta
from typing import Dict
from logger.logger import ReportLogger

logger = ReportLogger(__name__, level="INFO").get_logger()

class S3Manager:
    """
    Center-wise S3 file manager for fetching file presence per month.
    """
    def __init__(self, region_name: str = "us-east-1"):
        self.s3_client = boto3.client("s3", region_name=region_name)

    def get_center_monthly_files(
        self, 
        bucket_name: str, 
        prefix: str = "", 
        months_back: int = 6
    ) -> Dict[str, Dict[str, str]]:
        """
        Returns a dictionary of center-wise file presence for the past N months.

        Args:
            bucket_name (str): S3 bucket name
            prefix (str): Optional prefix in bucket to filter objects
            months_back (int): Number of months to check (default=6)

        Returns:
            dict: {center_id: {month_abbr: 'Yes' or ''}}
        """
        today = datetime.today()
        months = [(today - relativedelta(months=i)).strftime("%b") for i in reversed(range(months_back))]

        paginator = self.s3_client.get_paginator("list_objects_v2")
        page_iterator = paginator.paginate(Bucket=bucket_name, Prefix=prefix)
    
        center_monthly = defaultdict(lambda: {m: "" for m in months})

        for page in page_iterator:
            for obj in page.get("Contents", []):
                parts = obj["Key"].split("/")
                if len(parts) > 1:
                    center_id = parts[1]  # Adjust if folder structure is different
                    last_modified = obj["LastModified"]
                    month_str = last_modified.strftime("%b")
                    if month_str in months:
                        center_monthly[center_id][month_str] = "Yes"

        logger.info(f"Fetched monthly file presence for {len(center_monthly)} centers from {bucket_name}")
        return center_monthly
