import os

# AWS region for SSM
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")  # default region if not set
T1D_DATABASE = "udp_qi_staging"
T2D_DATABASE = "udp_qi_staging_t2"

# SES email configuration
SES_SENDER = "datareport@t1dexchange.org"   # Must be SES verified in sandbox
SES_RECIPIENTS = ["skumar@t1dexchange.org"]  # Initial recipients list


# -----------------------------
# Output directory for reports
# -----------------------------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")  # e.g., project_root/output

# -----------------------------
# S3 Buckets
# -----------------------------
T1D_BUCKET = "udp-qi-staging-data"   # T1d Bucket
T2D_BUCKET = "udp-qi-staging-data-t2"   # T2d Bucket
