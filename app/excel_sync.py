from datetime import date, datetime
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from app.database import DB_PATH, DATA_DIR, connect


WORKBOOK_PATH = DATA_DIR / "job_applications.xlsx"
SHEET_NAME = "Vacancies"

SYSTEM_COLUMNS = [
    "Job ID",
    "External Job ID",
    "Date added",
    "Last updated",
    "Company",
    "Position",
    "Location",
    "Contract type",
    "Working hours",
    "Salary",
    "Description",
    "Requirements",
    "Match category",
    "Match explanation",
    "Vacancy URL",
]

USER_COLUMNS = [
    "Date applied",
    "CV path",
    "Application status",
    "Notes",
]

ALL_COLUMNS = SYSTEM_COLUMNS + USER_COLUMNS

COLUMN_WIDTHS = {
    "Job ID": 10,
    "External Job ID": 16,
    "Date added": 23,
    "Last updated": 22,
    "Company": 28,
    "Position": 38,
    "Location": 24,
    "Contract type": 18,
    "Working hours": 18,
    "Salary": 22,
    "Description": 65,
    "Requirements": 40,
    "Match category": 20,
    "Match explanation": 40,
    "Vacancy URL": 45,
    "Date applied": 16,
    "CV path": 40,
    "Application status": 22,
    "Notes": 40,
}


def _write_cell(cell, value):
    cell.value = value

    # Store external text as text, not as an Excel formula.
    if isinstance(value, str):
        cell.data_type = "s"


def _prepare_worksheet(workbook):
    if SHEET_NAME in workbook.sheetnames:
        ws = workbook[SHEET_NAME]
    else:
        ws = workbook.create_sheet(SHEET_NAME)

        if len(workbook.sheetnames) == 1:
            first = workbook.active
            if first.title == "Sheet" and first.max_row == 1:
                workbook.remove(first)

    existing_headers = [
        cell.value for cell in ws[1]
    ]

    if not any(value is not None for value in existing_headers):
        for column, header in enumerate(ALL_COLUMNS, start=1):
            _write_cell(ws.cell(row=1, column=column), header)
    else:
        header_map = {}

        for column, header in enumerate(existing_headers, start=1):
            if header is None:
                continue

            name = str(header).strip()

            if name in header_map:
                raise ValueError(
                    f"Duplicate Excel column header: {name}"
                )

            header_map[name] = column

        missing = [
            name for name in ALL_COLUMNS
            if name not in header_map
        ]

        if missing:
            raise ValueError(
                "Workbook is missing required columns: "
                + ", ".join(missing)
            )

    return ws


def _get_header_map(ws):
    return {
        str(cell.value).strip(): cell.column
        for cell in ws[1]
        if cell.value is not None
    }


def _style_worksheet(ws):
    header_fill = PatternFill(
        fill_type="solid",
        fgColor="263B5A",
    )

    for cell in ws[1]:
        cell.font = Font(
            bold=True,
            color="FFFFFF",
        )
        cell.fill = header_fill
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True,
        )

    ws.row_dimensions[1].height = 32
    ws.freeze_panes = "A2"

    for header, width in COLUMN_WIDTHS.items():
        column = get_column_letter(
            ws.cell(row=1, column=_get_header_map(ws)[header]).column
        )
        ws.column_dimensions[column].width = width

    header_map = _get_header_map(ws)

    for row in ws.iter_rows(min_row=2):
        for header in (
            "Description",
            "Requirements",
            "Match explanation",
            "CV path",
            "Notes",
        ):
            cell = row[header_map[header] - 1]
            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True,
            )

    ws.auto_filter.ref = ws.dimensions


def export_vacancies(
    db_path=DB_PATH,
    workbook_path=WORKBOOK_PATH,
):
    db_path = Path(db_path)
    workbook_path = Path(workbook_path)

    if not db_path.exists():
        raise FileNotFoundError(
            f"Database not found: {db_path}"
        )

    workbook_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with connect(db_path) as conn:
        jobs = conn.execute("""
            SELECT
                id,
                external_id,
                created_at,
                last_updated,
                company,
                title,
                location,
                contract_type,
                working_hours,
                payment,
                description,
                requirements,
                match_notes,
                date_applied,
                cv_path,
                application_status,
                application_notes,
                url
            FROM jobs
            ORDER BY id
        """).fetchall()

    if workbook_path.exists():
        workbook = load_workbook(workbook_path)
    else:
        workbook = Workbook()
        workbook.remove(workbook.active)

    ws = _prepare_worksheet(workbook)
    header_map = _get_header_map(ws)

    existing_rows = {}
    empty_rows = []

    for row_number in range(2, ws.max_row + 1):
        job_id = ws.cell(
            row=row_number,
            column=header_map["Job ID"],
        ).value

        if job_id is None or str(job_id).strip() == "":
            empty_rows.append(row_number)
            continue

        key = str(job_id)

        if key in existing_rows:
            raise ValueError(
                f"Duplicate Job ID in workbook: {key}"
            )

        existing_rows[key] = row_number

    added = 0
    updated = 0

    for job in jobs:
        key = str(job["id"])

        if key in existing_rows:
            row_number = existing_rows[key]
            updated += 1
        else:
            if empty_rows:
                row_number = empty_rows.pop(0)
            else:
                row_number = ws.max_row + 1

            added += 1

            # Populate application fields from SQLite
            # only when creating a new workbook row.
            for field, column in (
                ("date_applied", "Date applied"),
                ("cv_path", "CV path"),
                ("application_status", "Application status"),
                ("application_notes", "Notes"),
            ):
                _write_cell(
                    ws.cell(
                        row=row_number,
                        column=header_map[column],
                    ),
                    job[field],
                )

        system_values = {
            "Job ID": job["id"],
            "External Job ID": job["external_id"],
            "Date added": job["created_at"],
            "Last updated": job["last_updated"],
            "Company": job["company"],
            "Position": job["title"],
            "Location": job["location"],
            "Contract type": job["contract_type"],
            "Working hours": job["working_hours"],
            "Salary": job["payment"],
            "Description": job["description"],
            "Requirements": job["requirements"],
            "Match category": None,
            "Match explanation": job["match_notes"],
            "Vacancy URL": job["url"],
        }

        for column, value in system_values.items():
            _write_cell(
                ws.cell(
                    row=row_number,
                    column=header_map[column],
                ),
                value,
            )

    _style_worksheet(ws)

    temporary_path = workbook_path.with_name(
        f".{workbook_path.stem}.tmp{workbook_path.suffix}"
    )

    try:
        workbook.save(temporary_path)
        temporary_path.replace(workbook_path)
    finally:
        workbook.close()

        if temporary_path.exists():
            temporary_path.unlink()

    result = {
        "total": len(jobs),
        "added": added,
        "updated": updated,
        "workbook": str(workbook_path),
    }

    print(f"Excel export: {workbook_path}")
    print(f"Vacancies: {result['total']}")
    print(f"New rows: {result['added']}")
    print(f"Updated rows: {result['updated']}")

    return result


if __name__ == "__main__":
    export_vacancies()
