from services.athena_queries import DiabetesMetrics
import pandas as pd


class DataProcessor:
    """
    Prepares summary and per-center patient metrics for T1D and T2D.
    Uses DiabetesMetrics (Athena queries) as backend.
    """

    def __init__(self):
        self.metrics = DiabetesMetrics()

    def prepare_summary(self) -> pd.DataFrame:
        """
        Returns combined T1D and T2D metrics as a DataFrame.
        Example:
            | disease | unique_patients | current_patients | recent_data_shared_centers |
            |---------|-----------------|-----------------|---------------------------|
            | T1D     | 5000            | 4800            | 12                        |
            | T2D     | 3000            | 2500            | 8                         |
        """
        return self.metrics.get_all_metrics()

    def prepare_center_data(self) -> dict[str, pd.DataFrame]:
        """
        Returns detailed per-center metrics for T1D and T2D.

        Example:
        {
            "T1D": DataFrame[
                organization_id | organization_name | unique_patients | current_patients
            ],
            "T2D": DataFrame[
                organization_id | organization_name | unique_patients | current_patients
            ]
        }
        """
        center_data = {}

        for disease in ["T1D", "T2D"]:
            # Fetch per-center unique patients
            df_unique = self.metrics.get_unique_patients(disease)

            # Fetch total current patients (to assign to each center)
            total_current = int(self.metrics.get_current_patients(disease)["current_patients"].sum())
            df_unique["current_patients"] = total_current

            center_data[disease] = df_unique

        return center_data
