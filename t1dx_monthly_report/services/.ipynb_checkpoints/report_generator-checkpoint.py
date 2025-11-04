import pandas as pd
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.formatting.rule import CellIsRule
from logger.logger import ReportLogger
from datetime import datetime
from dateutil.relativedelta import relativedelta
from io import BytesIO
import re

logger = ReportLogger(__name__, level="INFO").get_logger()


class ReportGenerator:
    """
    Generates Excel reports showing monthly data sharing status
    for T1D and T2D centers with summary metrics and conditional formatting.
    """

    def __init__(self, output_dir: str):
        self.output_path = Path(output_dir)
        self.wb = Workbook()
        # Remove the default empty sheet
        default_sheet = self.wb.active
        self.wb.remove(default_sheet)

    # -------------------------------------------------------------------------
    # Add center-level monthly contribution sheet
    # -------------------------------------------------------------------------
    def add_center_monthly_sheet(self, sheet_name: str, data: list):
        """
        Adds a center-level monthly summary sheet.
    
        - Cleans 'Center Name' column.
        - Adds last 6 months dynamically.
        - Applies alignment: header centered, 'Center Name' left-aligned.
        """
        if not data:
            raise ValueError("`data` must be provided and non-empty.")
    
        df = pd.DataFrame(data)
    
        # Determine center column name
        center_col = "Center Name" if "Center Name" in df.columns else "Center"
        if center_col not in df.columns:
            raise ValueError("Missing required column: 'Center Name' or 'Center'.")
    
        # --- Clean Center Names ---
        df[center_col] = (
            df[center_col]
            .astype(str)
            .str.strip()
            .str.strip('"')
            .str.strip("'")
        )
    
        # Remove invalid or placeholder rows
        df = df[~df[center_col].str.match(r"^\s*organization_id\s*$", case=False)]
    
        # Remove prefixes like 't2d_123:' only for T2D
        if sheet_name.upper() == "T2D":
            df[center_col] = df[center_col].apply(
                lambda x: re.sub(r'^(t2d)?\s*\d+[_:\-\s]*', '', x.strip(), flags=re.IGNORECASE)
            )
    
        # --- Add Total_Patient column ---
        if "Unique Patients" in df.columns:
            df["Total_Patient"] = df["Unique Patients"]
        elif "Total_Patient" not in df.columns:
            df["Total_Patient"] = 0
    
        # --- Compute last 6 months dynamically ---
        today = datetime.today()
        last_6_months = [(today - relativedelta(months=i)).strftime("%b-%y") for i in reversed(range(6))]
    
        # Initialize month columns
        for month in last_6_months:
            df[month] = ""
    
        # Populate month columns from m1..m6
        for idx, row in df.iterrows():
            for i, month in enumerate(last_6_months, start=1):
                if f"m{i}" in row and str(row[f"m{i}"]).strip().lower() == "yes":
                    df.at[idx, month] = "Yes"
    
        # --- Reorder and sort ---
        ordered_cols = [center_col, "Total_Patient"] + last_6_months
        df = df[[col for col in ordered_cols if col in df.columns]]
        df = df.sort_values(by=center_col, key=lambda s: s.str.lower()).reset_index(drop=True)
    
        # --- Write Excel Sheet ---
        ws = self.wb.create_sheet(title=sheet_name)
        start_row = 1
    
        self._write_headers(ws, df.columns.tolist(), start_row=start_row)
        self._write_table(ws, df.to_dict(orient="records"), start_row=start_row + 1)
        self._apply_formatting(ws, df.columns.tolist(), data_start_row=start_row + 1)
    
        # --- Header alignment ---
        for cell in ws[start_row]:
            cell.alignment = Alignment(horizontal="center", vertical="center")
    
        # --- Adjust column widths ---
        ws.column_dimensions["A"].width = 55
    
        # --- Force alignments (override any previous styles) ---
        for row in ws.iter_rows(min_row=start_row + 1, max_row=ws.max_row):
            center_name_cell = row[0]  # first column
            center_name_cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=False)
            # Other columns center-aligned
            for cell in row[1:]:
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    
        logger.info(f"✅ Added sheet '{sheet_name}' with {len(df)} centers after cleaning.")
    # -------------------------------------------------------------------------
    # Excel helper functions
    # -------------------------------------------------------------------------
    def _write_summary(self, ws, metrics: dict):
        """Writes summary metrics at the top of the sheet."""
        for row_idx, (key, value) in enumerate(metrics.items(), start=1):
            ws.cell(row=row_idx, column=1, value=key).font = Font(bold=True)
            ws.cell(row=row_idx, column=2, value=value).font = Font(bold=True)

    def _write_headers(self, ws, headers: list, start_row: int = 1):
        """Writes header row with styles."""
        bold_font = Font(bold=True, color="FFFFFF")
        fill = PatternFill("solid", fgColor="4F81BD")
        align = Alignment(horizontal="center", vertical="center")
        border = Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin"),
        )

        for col_idx, header in enumerate(headers, start=1):
            cell = ws.cell(row=start_row, column=col_idx, value=header)
            cell.font = bold_font
            cell.fill = fill
            cell.alignment = align
            cell.border = border

    def _write_table(self, ws, data: list, start_row: int = 1):
        """Writes data rows under headers."""
        for r_idx, row in enumerate(data, start=start_row):
            for c_idx, key in enumerate(row.keys(), start=1):
                ws.cell(row=r_idx, column=c_idx, value=row[key])

    def _apply_formatting(self, ws, headers: list, data_start_row: int = 1):
        """Applies alignment, width, and conditional formatting."""
        # Adjust column widths dynamically
        for i, header in enumerate(headers, start=1):
            max_len = max(
                len(str(header)),
                *(len(str(ws.cell(row=r, column=i).value or "")) for r in range(data_start_row, ws.max_row + 1))
            )
            ws.column_dimensions[get_column_letter(i)].width = min(max_len + 2, 40)

        # Center align all data cells
        for row in ws.iter_rows(min_row=data_start_row, max_row=ws.max_row):
            for cell in row:
                cell.alignment = Alignment(horizontal="center", vertical="center")

        # Apply conditional formatting for "Yes"
        month_start_col = headers.index("Total_Patient") + 2
        yes_col_range = f"{get_column_letter(month_start_col)}{data_start_row}:{get_column_letter(len(headers))}{ws.max_row}"
        fill_yes = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
        ws.conditional_formatting.add(
            yes_col_range,
            CellIsRule(operator="equal", formula=['"Yes"'], fill=fill_yes),
        )

        # Freeze header rows
        ws.freeze_panes = ws[f"A{data_start_row}"]

    # -------------------------------------------------------------------------
    # Save the workbook
    # -------------------------------------------------------------------------
    def save(self, file_name: str = None, to_buffer: bool = False):
        """
        Saves the workbook to disk or returns it as an in-memory BytesIO buffer.
        
        Args:
            file_name (str, optional): Custom filename. Defaults to timestamped name.
            to_buffer (bool, optional): If True, return workbook as BytesIO object instead of saving to disk.
        
        Returns:
            Path | BytesIO: File path if saved locally, or BytesIO object if to_buffer=True.
        """
        # Ensure output directory exists
        self.output_path.mkdir(parents=True, exist_ok=True)
    
        # Create filename with timestamp if not provided
        if not file_name:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M")
            file_name = f"T1DX_Monthly_Report_{timestamp}.xlsx"
    
        # If returning as buffer (for S3/Lambda use)
        if to_buffer:
            buffer = BytesIO()
            self.wb.save(buffer)
            buffer.seek(0)
            logger.info("Workbook saved to memory buffer (not written to disk).")
            return buffer
    
        # If saving to disk
        full_path = self.output_path / file_name
        self.wb.save(full_path)
        logger.info(f"Workbook saved to disk: {full_path}")
        return full_path

    # -------------------------------------------------------------------------
    # Generate full report for T1D and T2D
    # -------------------------------------------------------------------------
    # def generate_full_report(self, metrics: dict) -> Path:
    #     """
    #     Generates Excel report for T1D and T2D centers.

    #     Expected input structure:
    #     metrics = {
    #         "T1D": {"summary": {...}, "center_data": [...]},
    #         "T2D": {"summary": {...}, "center_data": [...]}
    #     }
    #     """
    #     for diabetes_type in ["T1D", "T2D"]:
    #         if diabetes_type not in metrics:
    #             logger.warning(f"No data provided for {diabetes_type}, skipping.")
    #             continue

    #         self.add_center_monthly_sheet(
    #             sheet_name=diabetes_type,
    #             data=metrics[diabetes_type].get("center_data", []),
    #             summary_metrics=metrics[diabetes_type].get("summary", {}),
    #         )

    #     return self.save()

    def generate_full_report(self, metrics: dict) -> Path:
        """
        Generates Excel report for T1D and T2D centers.
    
        Expected input structure:
        metrics = {
            "T1D": {"summary": {...}, "center_data": [...]},
            "T2D": {"summary": {...}, "center_data": [...]}
        }
        """
        # --- Step 1: Fix missing T2D center names using T1D mapping ---
        if "T1D" in metrics and "T2D" in metrics:
            breakpoint()
            t1d_df = pd.DataFrame(metrics["T1D"].get("center_data", []))
            t2d_df = pd.DataFrame(metrics["T2D"].get("center_data", []))
    
            if not t1d_df.empty and not t2d_df.empty:
                if "Center ID" in t1d_df.columns and "Center Name" in t1d_df.columns:
                    org_name_map = dict(
                        zip(
                            t1d_df["Center ID"].astype(str),
                            t1d_df["Center Name"],
                        )
                    )
    
                    if "Center ID" in t2d_df.columns:
                        t2d_df["clean_org_id"] = (
                            t2d_df["Center ID"]
                            .astype(str)
                            .str.replace(r"^t2d", "", case=False, regex=True)
                        )
                        t2d_df["Center Name"] = t2d_df["clean_org_id"].map(org_name_map)
                        t2d_df["Center Name"].fillna(t2d_df["Center ID"], inplace=True)
                        t2d_df.drop(columns=["clean_org_id"], inplace=True)
    
                        metrics["T2D"]["center_data"] = t2d_df.to_dict(orient="records")
                        logger.info("Mapped T2D center names using T1D organization IDs.")
                else:
                    logger.warning("T1D data missing 'organization_id' or 'Center Name' columns.")
            else:
                logger.warning("T1D or T2D data is empty — skipping center name mapping.")
        # breakpoint()
        # --- Step 2: Generate sheets for both T1D and T2D ---
        for diabetes_type in ["T1D", "T2D"]:
            if diabetes_type not in metrics:
                logger.warning(f"No data provided for {diabetes_type}, skipping.")
                continue
    
            self.add_center_monthly_sheet(
                sheet_name=diabetes_type,
                data=metrics[diabetes_type].get("center_data", [])
            )
    
        # --- Step 3: Save the final workbook with timestamped filename ---
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"T1DX_Monthly_Report_{timestamp}.xlsx"
        return self.save(filename, to_buffer=True)
