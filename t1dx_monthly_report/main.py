from pathlib import Path
from datetime import datetime
from services.data_processor import DataProcessor
from services.storage_utils import StorageUtils
from services.report_generator import ReportGenerator
from email_service.email_service import EmailService
from config.settings import OUTPUT_DIR, T1D_BUCKET, T2D_BUCKET


class MonthlyReportJob:
    def __init__(self):
        self.processor = DataProcessor()
        self.storage = StorageUtils()
        self.report_gen = ReportGenerator(output_dir=OUTPUT_DIR)
        self.email_service = EmailService()

    def run(self):
        """Main entry point to generate and email the monthly report."""
        try:
            # Step 1: Collect metrics
            metrics = self._collect_metrics()

            # Step 2: Generate Excel report
            report_file = self.report_gen.generate_full_report(metrics)
            print(f"Monthly report generated successfully: {report_file}")

            # Step 3: Prepare email context
            context = self._build_email_context(metrics, report_file)

            # Step 4: Send success email with Excel attachment
            subject = f"Monthly Report Summary - {context['publish_date']}"
            self.email_service.send_success_report(
                subject=subject,
                context=context,
                attachments=[report_file]
            )

            print("Success email sent successfully with attachment.")

        except Exception as e:
            # On error, prepare and send validation error email
            print(f"Error while generating monthly report: {e}")
            error_context = {
                "publish_date": datetime.now().strftime("%m/%d/%Y"),
                "environment": "QI Production",
                "error_details_html": f"<p>{str(e)}</p>",
                "error_details_text": str(e),
            }
            subject = f"Monthly Report Generation Failed - {error_context['publish_date']}"
            self.email_service.send_validation_error_report(subject, error_context)
            print("Validation error email sent.")

    def _collect_metrics(self):
        """Collect summary and center-wise metrics for T1D and T2D."""
        metrics = {}
        all_summaries = self.processor.prepare_summary()
        all_center_data = self.processor.prepare_center_data()

        for diabetes_type, bucket in [("T1D", T1D_BUCKET), ("T2D", T2D_BUCKET)]:
            center_data_df = all_center_data[diabetes_type]
            summary_row = all_summaries[all_summaries["disease"] == diabetes_type].iloc[0]
            storage_stats = self._get_storage_stats(bucket)
            storage_gb = round(storage_stats["size"] / (1024 ** 3), 2)

            recent_df = self.processor.metrics.get_recent_data_sharing(diabetes_type)
            recent_data_shared_centers = recent_df.shape[0]

            merged_center_data = []
            for _, row in center_data_df.iterrows():
                org_id = row["organization_id"]
                month_flags = {m: None for m in ["m1", "m2", "m3", "m4", "m5", "m6"]}
                recent_row = recent_df[recent_df["center_id"] == org_id]
                if not recent_row.empty:
                    for m in month_flags.keys():
                        month_flags[m] = recent_row.iloc[0].get(m, None)

                merged_center_data.append({
                    "Center ID": org_id,
                    "Center Name": row.get("organization_name", org_id),
                    "Unique Patients": int(row["unique_patients"]),
                    "Current Patients": int(row["current_patients"]),
                    "Files": storage_stats["center_monthly"].get(org_id, {}).get("files", 0),
                    "Storage": f"{round(storage_stats['center_monthly'].get(org_id, {}).get('size', 0) / (1024**3), 2)} GB",
                    **month_flags
                })

            metrics[diabetes_type] = {
                "summary": {
                    "Total Patients": int(summary_row["unique_patients"]),
                    "Current Patients": int(summary_row["current_patients"]),
                    "Total Files": storage_stats["files"],
                    "Total Storage": f"{storage_gb} GB",
                    "Recent Data Shared Centers": recent_data_shared_centers
                },
                "center_data": merged_center_data
            }

        return metrics

    def _build_email_context(self, metrics, report_file):
        """Prepare dynamic context for email templates."""
        publish_date = datetime.now().strftime("%m/%d/%Y")
        return {
            "publish_date": publish_date,
            "environment": "QI Production",
            "production_centers_count": metrics["T1D"]["summary"]["Recent Data Shared Centers"] +
                                        metrics["T2D"]["summary"]["Recent Data Shared Centers"],
            "onboarding_centers_count": 0,  # Add dynamically if available
            "unique_t1d_patients": f"{metrics['T1D']['summary']['Total Patients']:,}",
            "unique_t2d_patients": f"{metrics['T2D']['summary']['Total Patients']:,}",
            "current_t1d_patients": f"{metrics['T1D']['summary']['Current Patients']:,}",
            "current_t2d_patients": f"{metrics['T2D']['summary']['Current Patients']:,}",
            "storage_t1d": metrics["T1D"]["summary"]["Total Storage"],
            "storage_t2d": metrics["T2D"]["summary"]["Total Storage"],
            "files_t1d": metrics["T1D"]["summary"]["Total Files"],
            "files_t2d": metrics["T2D"]["summary"]["Total Files"],
            "report_path": report_file
        }

    def _get_storage_stats(self, bucket):
        """Fetch total files, total size, and center-wise monthly presence from S3."""
        return {
            "files": self.storage.get_total_files(bucket),
            "size": self.storage.get_total_storage_used(bucket),
            "center_monthly": self.storage.get_center_monthly_file_presence(bucket),
        }


if __name__ == "__main__":
    MonthlyReportJob().run()
