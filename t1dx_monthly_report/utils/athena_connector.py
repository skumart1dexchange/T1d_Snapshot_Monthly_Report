import logging
import pandas as pd
from pyathena import connect
from pyathena.error import DatabaseError, OperationalError
from config.settings import AWS_REGION, T1D_DATABASE, T2D_DATABASE
from logger.logger import ReportLogger
from boto3 import client
import time

# -----------------
# Singleton pattern
# -----------------
class Singleton(type):
    _instances = {}
    def __call__(cls, *args, **kwargs):
        key = (cls, kwargs.get("database"))
        if key not in cls._instances:
            cls._instances[key] = super(Singleton, cls).__call__(*args, **kwargs)
        return cls._instances[key]


# -----------------
# Logger
# -----------------
logger = ReportLogger(__name__, level="INFO").get_logger()


# -----------------
# AthenaConnect
# -----------------
class AthenaConnect(metaclass=Singleton):
    def __init__(self, database: str = "T1D"):
        """
        Initialize Athena connection using settings.py values.
        :param database: 'T1D' or 'T2D'
        """
        self.region_name = AWS_REGION
        self.database_name = T1D_DATABASE if database.upper() == "T1D" else T2D_DATABASE
        self.s3_output = self.get_results_bucket()
        self.conn = None
        self.logger = logger

        self.logger.info(f"Athena Connection initialized for {database.upper()}.")
        try:
            self.conn = self._connect()
            self.logger.info(
                f"Athena connection established to database '{self.database_name}' in region '{self.region_name}'."
            )
        except Exception as e:
            self.logger.exception(f"Failed to connect to Athena: {e}")
            raise

    def get_results_bucket(self) -> str:
        """Build S3 path for Athena query results"""
        sts = client("sts")
        account_id = sts.get_caller_identity()["Account"]
        return f"s3://aws-athena-query-results-{account_id}-{self.region_name}/"

    def _connect(self):
        return connect(
            s3_staging_dir=self.s3_output,
            region_name=self.region_name,
            schema_name=self.database_name
        )

    def execute(self, query: str) -> pd.DataFrame:
        """Run Athena query and return results as DataFrame"""
        self.logger.info(f"Executing Athena query on database '{self.database_name}'...")
        try:
            start_time = time.time()
            cursor = self.conn.cursor()
            cursor.execute(query)
            rows = cursor.fetchall()
            df = pd.DataFrame(rows, columns=[d[0] for d in cursor.description])
            cursor.close()
            end_time = time.time()
            elapsed = end_time - start_time
            time_str = f"{elapsed:.2f} seconds" if elapsed < 60 else f"{int(elapsed // 60)} min {elapsed % 60:.2f} sec"
            self.logger.info(f"Query executed successfully in {time_str}. Returned {len(df)} rows.")
            return df
        except (DatabaseError, OperationalError) as db_err:
            self.logger.error(f"Athena database/operational error: {db_err}")
            raise
        except Exception as e:
            self.logger.exception(f"Unexpected error executing Athena query: {e}")
            raise
