from typing import Dict
import boto3
from s3_utils.s3_metadata import S3Manager


class StorageUtils:
    """
    Utility class to interact with S3 storage for file counts, storage size, 
    and center-wise monthly file presence.
    """

    def __init__(self, region: str = "us-east-1"):
        self.s3_manager = S3Manager(region_name=region)
        self.s3_client = boto3.client("s3", region_name=region)

    def get_total_files(self, bucket_name: str) -> int:
        """
        Returns the total number of files in the specified S3 bucket.
        """
        paginator = self.s3_client.get_paginator("list_objects_v2")
        total_files = 0
        for page in paginator.paginate(Bucket=bucket_name):
            total_files += len(page.get("Contents", []))
        return total_files

    def get_total_storage_used(self, bucket_name: str) -> int:
        """
        Returns the total storage used by files in the S3 bucket (in bytes).
        """
        paginator = self.s3_client.get_paginator("list_objects_v2")
        total_size = 0
        for page in paginator.paginate(Bucket=bucket_name):
            for obj in page.get("Contents", []):
                total_size += obj.get("Size", 0)
        return total_size

    def get_center_monthly_file_presence(self, bucket_name: str) -> Dict[str, Dict[str, str]]:
        """
        Returns a dictionary with center-wise monthly file presence for the given bucket.

        Output format:
        {
            "center_id": {"Jan": "Yes", "Feb": "", ...},
            ...
        }
        """
        return self.s3_manager.get_center_monthly_files(bucket_name)
