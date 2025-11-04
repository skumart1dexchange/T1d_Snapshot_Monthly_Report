from utils.athena_connector import AthenaConnect
import pandas as pd
from config.settings import T1D_DATABASE, T2D_DATABASE


class DiabetesMetrics:
    """
    Fetches unique and current patient metrics for T1D and T2D
    from Athena and returns them in a standardized format.
    """

    def __init__(self):
        # Athena database configurations
        self.db_t1d = T1D_DATABASE
        self.db_t2d = T2D_DATABASE

        # Connections
        self.athena_t1d = AthenaConnect(database=self.db_t1d)
        self.athena_t2d = AthenaConnect(database=self.db_t2d)

    # -------------------------
    # Unique Patients
    # -------------------------
    def get_unique_patients(self, disease: str) -> pd.DataFrame:
        if disease.upper() == "T1D":
            athena = self.athena_t1d
            db = self.db_t1d
            query = f"""
                SELECT
                    organization_id,
                    organization_name,
                    COUNT(DISTINCT patient_id) AS unique_patients
                FROM "{db}"."qi_reporting_v3"
                GROUP BY organization_id, organization_name
                ORDER BY unique_patients DESC
            """
        elif disease.upper() == "T2D":
            athena = self.athena_t2d
            db = self.db_t2d
            query = f"""
                SELECT 
                    organization_id,
                    COUNT(DISTINCT patient_id) AS unique_patients
                FROM "{db}"."emr_land_patients"
                GROUP BY organization_id
                ORDER BY unique_patients DESC
            """
        else:
            raise ValueError("Invalid disease type. Use 'T1D' or 'T2D'.")

        df = athena.execute(query=query)
        df["disease"] = disease.upper()
        if disease.upper() == "T2D":
            df["organization_name"] = None  # Keep schema consistent
        return df

    # -------------------------
    # Current Patients
    # -------------------------
    def get_current_patients(self, disease: str) -> pd.DataFrame:
        if disease.upper() == "T1D":
            athena = self.athena_t1d
            db = self.db_t1d
            query = f"""
                SELECT 
                    COUNT(DISTINCT patient_id) AS current_patients
                FROM "{db}"."qi_reporting_v3"
                WHERE encounter_most_recent_date >= DATE_ADD('year', -1, CURRENT_DATE)
            """
        elif disease.upper() == "T2D":
            athena = self.athena_t2d
            db = self.db_t2d
            query = f"""
                WITH t2d_patients AS (
                    SELECT DISTINCT
                        patient_id,
                        organization_id
                    FROM "{db}"."emr_land_conditions"
                    WHERE code LIKE 'E11%'
                ),
                recent_encounters AS (
                    SELECT
                        e.patient_id,
                        e.organization_id,
                        MAX(e.encounter_date) AS last_encounter_date
                    FROM "{db}"."emr_land_encounters" e
                    INNER JOIN t2d_patients t
                        ON e.patient_id = t.patient_id
                       AND e.organization_id = t.organization_id
                    WHERE e.status = 'finished'
                    GROUP BY e.patient_id, e.organization_id
                )
                SELECT
                    COUNT(DISTINCT patient_id) AS current_patients
                FROM recent_encounters
                WHERE last_encounter_date >= DATE_ADD('year', -2, CURRENT_DATE)
            """
        else:
            raise ValueError("Invalid disease type. Use 'T1D' or 'T2D'.")

        df = athena.execute(query=query)
        df["disease"] = disease.upper()
        return df

    # -------------------------
    # Data Sharing (Last 6 Months)
    # -------------------------
    def get_recent_data_sharing(self, disease: str) -> pd.DataFrame:
        if disease.upper() == "T1D":
            athena = self.athena_t1d
            db = self.db_t1d
        elif disease.upper() == "T2D":
            athena = self.athena_t2d
            db = self.db_t2d
        else:
            raise ValueError("Invalid disease type. Use 'T1D' or 'T2D'.")

        table = f"{db}.emr_land_patients"
        # breakpoint()

        query = f"""
            WITH last_6_months AS (
                SELECT date_trunc('month', date_add('month', -i, current_date)) AS month_start
                FROM UNNEST(sequence(0, 5)) AS t(i)
            ),
            recent_data AS (
                SELECT
                    partition_clinic_id AS center_id,
                    date_format(partition_date, '%Y-%m') AS year_month,
                    COUNT(DISTINCT patient_id) AS patient_count
                FROM {table}
                WHERE partition_date >= date_add('month', -6, current_date)
                GROUP BY 1, 2
            ),
            month_flags AS (
                SELECT
                    r.partition_clinic_id AS center_id,
                    l.month_start,
                    MAX(
                        CASE
                            WHEN date_format(r.partition_date, '%Y-%m') = date_format(l.month_start, '%Y-%m')
                            THEN 'Yes'
                        END
                    ) AS shared_flag
                FROM {table} r
                JOIN last_6_months l
                    ON r.partition_date >= l.month_start
                   AND r.partition_date < date_add('month', 1, l.month_start)
                GROUP BY 1, 2
            )
            SELECT
                m.center_id,
                MAX(CASE WHEN date_format(m.month_start, '%Y-%m') = date_format(date_add('month', -5, current_date), '%Y-%m') THEN m.shared_flag END) AS m1,
                MAX(CASE WHEN date_format(m.month_start, '%Y-%m') = date_format(date_add('month', -4, current_date), '%Y-%m') THEN m.shared_flag END) AS m2,
                MAX(CASE WHEN date_format(m.month_start, '%Y-%m') = date_format(date_add('month', -3, current_date), '%Y-%m') THEN m.shared_flag END) AS m3,
                MAX(CASE WHEN date_format(m.month_start, '%Y-%m') = date_format(date_add('month', -2, current_date), '%Y-%m') THEN m.shared_flag END) AS m4,
                MAX(CASE WHEN date_format(m.month_start, '%Y-%m') = date_format(date_add('month', -1, current_date), '%Y-%m') THEN m.shared_flag END) AS m5,
                MAX(CASE WHEN date_format(m.month_start, '%Y-%m') = date_format(current_date, '%Y-%m') THEN m.shared_flag END) AS m6,
                COUNT(DISTINCT r.patient_id) AS total_patient_count
            FROM month_flags m
            LEFT JOIN {table} r ON r.partition_clinic_id = m.center_id
            WHERE r.partition_date >= date_add('month', -6, current_date)
            GROUP BY 1
            ORDER BY m.center_id
        """

        df = athena.execute(query=query)
        df["disease"] = disease.upper()
        return df

    # -------------------------
    # Combine metrics for reporting
    # -------------------------
    def get_all_metrics(self) -> pd.DataFrame:
        """Return combined metrics for both T1D and T2D."""
        t1d_unique = self.get_unique_patients("T1D")
        t2d_unique = self.get_unique_patients("T2D")

        t1d_current = self.get_current_patients("T1D")
        t2d_current = self.get_current_patients("T2D")

        t1d_recent = self.get_recent_data_sharing("T1D")
        t2d_recent = self.get_recent_data_sharing("T2D")

        metrics = pd.DataFrame([
            {
                "disease": "T1D",
                "unique_patients": int(t1d_unique["unique_patients"].sum()),
                "current_patients": int(t1d_current["current_patients"].sum()),
                "recent_data_shared_centers": t1d_recent
            },
            {
                "disease": "T2D",
                "unique_patients": int(t2d_unique["unique_patients"].sum()),
                "current_patients": int(t2d_current["current_patients"].sum()),
                "recent_data_shared_centers": t2d_recent
            }
        ])
        # breakpoint()
        return metrics
