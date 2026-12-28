
import re
import math

from pathlib import Path
from datetime import date, datetime

from openpyxl import Workbook

from openpyxl.styles import (
    Font,
    PatternFill,
    Alignment,
    Border,
    Side
)

from openpyxl.utils import get_column_letter

from openpyxl.chart import (
    BarChart,
    LineChart,
    PieChart,
    Reference
)

from tools.output_manager import (
    prepare_output_file,
    get_generated_file_info
)


MAX_ROWS = 10000
MAX_COLUMNS = 100
MAX_SHEETS = 20

SUPPORTED_CHART_TYPES = {
    "bar",
    "line",
    "pie"
}


def validate_sheet_name(sheet_name: str):

    if not isinstance(sheet_name, str):

        raise ValueError(
            "Sheet name must be a string."
        )

    sheet_name = sheet_name.strip()

    if not sheet_name:

        raise ValueError(
            "Sheet name cannot be empty."
        )

    if len(sheet_name) > 31:

        raise ValueError(
            "Sheet name cannot exceed 31 characters."
        )

    if re.search(r"[\[\]:*?/\\]", sheet_name):

        raise ValueError(
            "Sheet name contains invalid characters."
        )

    if sheet_name.startswith("'") or sheet_name.endswith("'"):

        raise ValueError(
            "Sheet name cannot start or end with an apostrophe."
        )

    return sheet_name


def validate_cell_value(value):

    if value is None:

        return None

    if isinstance(value, float):

        if not math.isfinite(value):

            return None

    if isinstance(value, str):

        if len(value) > 32767:

            raise ValueError(
                "Excel cell text exceeds maximum length."
            )

        if re.search(
            r"[\x00-\x08\x0B\x0C\x0E-\x1F]",
            value
        ):

            raise ValueError(
                "Cell contains invalid control characters."
            )

        return value

    if isinstance(value, datetime):

        if value.tzinfo is not None:

            raise ValueError(
                "Excel does not support timezone-aware datetimes."
            )

    if isinstance(
        value,
        (int, float, bool, date, datetime)
    ):

        return value

    raise ValueError(
        f"Unsupported cell value type: {type(value).__name__}"
    )


def set_safe_cell_value(cell, value):

    value = validate_cell_value(value)

    cell.value = value

    if isinstance(value, str):

        cell.data_type = "s"

    return cell


def format_excel_worksheet(
    worksheet,
    total_columns: int
):

    header_fill = PatternFill(
        fill_type="solid",
        fgColor="17365D"
    )

    alternate_fill = PatternFill(
        fill_type="solid",
        fgColor="F1F5F9"
    )

    thin_side = Side(
        style="thin",
        color="CBD5E1"
    )

    cell_border = Border(
        left=thin_side,
        right=thin_side,
        top=thin_side,
        bottom=thin_side
    )

    for cell in worksheet[1]:

        cell.font = Font(
            name="Calibri",
            bold=True,
            color="FFFFFF",
            size=11
        )

        cell.fill = header_fill

        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True
        )

        cell.border = cell_border

    worksheet.row_dimensions[1].height = 28

    for row in worksheet.iter_rows(
        min_row=2,
        max_row=worksheet.max_row,
        max_col=total_columns
    ):

        for cell in row:

            cell.font = Font(
                name="Calibri",
                size=11,
                color="263238"
            )

            cell.border = cell_border

            cell.alignment = Alignment(
                vertical="center"
            )

            if cell.row % 2 == 0:

                cell.fill = alternate_fill

    worksheet.freeze_panes = "A2"

    worksheet.auto_filter.ref = (
        worksheet.dimensions
    )

    return worksheet


def adjust_excel_column_widths(worksheet):

    for column in worksheet.columns:

        maximum_length = 0

        column_number = column[0].column

        column_letter = get_column_letter(
            column_number
        )

        for cell in column:

            if cell.value is not None:

                value_length = len(
                    str(cell.value)
                )

                maximum_length = max(
                    maximum_length,
                    value_length
                )

        adjusted_width = min(
            max(maximum_length + 3, 12),
            50
        )

        worksheet.column_dimensions[
            column_letter
        ].width = adjusted_width

    return worksheet


def add_excel_summary_formulas(
    worksheet,
    summaries: list,
    total_columns: int,
    last_data_row: int
):

    supported_operations = {
        "sum": "SUM",
        "average": "AVERAGE",
        "minimum": "MIN",
        "maximum": "MAX",
        "count": "COUNT"
    }

    if not isinstance(summaries, list):

        raise ValueError(
            "Summaries must be a list."
        )

    if summaries and last_data_row < 2:

        raise ValueError(
            "Summary formulas require data rows."
        )

    if summaries and total_columns < 2:

        raise ValueError(
            "Summaries require at least two columns."
        )

    for summary in summaries:

        if not isinstance(summary, dict):

            raise ValueError(
                "Each summary must be a dictionary."
            )

        operation = summary.get("operation")

        column = summary.get("column")

        if operation not in supported_operations:

            raise ValueError(
                "Unsupported summary operation."
            )

        if type(column) is not int or not 1 <= column <= total_columns:

            raise ValueError(
                "Invalid summary column."
            )

        column_letter = get_column_letter(
            column
        )

        summary_row = worksheet.max_row + 1

        label_column = 1 if column != 1 else 2

        label = summary.get(
            "label",
            operation.title()
        )

        label_cell = worksheet.cell(
            row=summary_row,
            column=label_column
        )

        set_safe_cell_value(
            label_cell,
            label
        )

        formula_cell = worksheet.cell(
            row=summary_row,
            column=column
        )

        excel_function = supported_operations[
            operation
        ]

        formula_cell.value = (
            f"={excel_function}("
            f"{column_letter}2:"
            f"{column_letter}{last_data_row})"
        )

        label_cell.font = Font(bold=True)

        formula_cell.font = Font(bold=True)

    return worksheet


def add_excel_chart(
    worksheet,
    chart_config: dict,
    total_columns: int,
    last_data_row: int
):

    if not isinstance(chart_config, dict):

        raise ValueError(
            "Chart configuration must be a dictionary."
        )

    chart_type = chart_config.get(
        "type",
        "bar"
    )

    if chart_type not in SUPPORTED_CHART_TYPES:

        raise ValueError(
            "Unsupported Excel chart type."
        )

    if last_data_row < 2:

        raise ValueError(
            "Chart requires data rows."
        )

    category_column = chart_config.get(
        "category_column",
        1
    )

    value_column = chart_config.get(
        "value_column",
        2
    )

    for column in [
        category_column,
        value_column
    ]:

        if type(column) is not int or not 1 <= column <= total_columns:

            raise ValueError(
                "Invalid chart column."
            )

    if category_column == value_column:

        raise ValueError(
            "Category and value columns must be different."
        )

    if chart_type == "bar":

        chart = BarChart()

        chart.type = "col"

    elif chart_type == "line":

        chart = LineChart()

    else:

        chart = PieChart()

    chart.title = str(
        chart_config.get(
            "title",
            "Data Analysis Chart"
        )
    )

    data = Reference(
        worksheet,
        min_col=value_column,
        min_row=1,
        max_row=last_data_row
    )

    categories = Reference(
        worksheet,
        min_col=category_column,
        min_row=2,
        max_row=last_data_row
    )

    chart.add_data(
        data,
        titles_from_data=True
    )

    chart.set_categories(
        categories
    )

    chart.width = 18

    chart.height = 10

    if chart_type != "pie":

        chart.x_axis.title = str(
            chart_config.get(
                "x_axis_title",
                "Category"
            )
        )

        chart.y_axis.title = str(
            chart_config.get(
                "y_axis_title",
                "Value"
            )
        )

    anchor_column = get_column_letter(
        total_columns + 2
    )

    anchor = f"{anchor_column}2"

    worksheet.add_chart(
        chart,
        anchor
    )

    return chart


def create_excel_worksheet(
    workbook,
    sheet_config: dict
):

    if not isinstance(sheet_config, dict):

        raise ValueError(
            "Sheet configuration must be a dictionary."
        )

    sheet_name = validate_sheet_name(
        sheet_config.get("name", "Report")
    )

    existing_names = {
        name.casefold()
        for name in workbook.sheetnames
    }

    if sheet_name.casefold() in existing_names:

        raise ValueError(
            "Duplicate worksheet name."
        )

    headers = sheet_config.get(
        "headers",
        []
    )

    rows = sheet_config.get(
        "rows",
        []
    )

    if not isinstance(headers, list) or not headers:

        raise ValueError(
            "Worksheet headers cannot be empty."
        )

    if len(headers) > MAX_COLUMNS:

        raise ValueError(
            "Maximum column limit exceeded."
        )

    if not isinstance(rows, list):

        raise ValueError(
            "Worksheet rows must be a list."
        )

    if len(rows) > MAX_ROWS:

        raise ValueError(
            "Maximum row limit exceeded."
        )

    worksheet = workbook.create_sheet(
        title=sheet_name
    )

    for index, header in enumerate(
        headers,
        start=1
    ):

        set_safe_cell_value(
            worksheet.cell(
                row=1,
                column=index
            ),
            str(header)
        )

    for row_number, row in enumerate(
        rows,
        start=2
    ):

        if not isinstance(row, (list, tuple)):

            raise ValueError(
                "Each row must be a list or tuple."
            )

        if len(row) != len(headers):

            raise ValueError(
                "Row length must match headers."
            )

        for column_number, value in enumerate(
            row,
            start=1
        ):

            cell = worksheet.cell(
                row=row_number,
                column=column_number
            )

            set_safe_cell_value(
                cell,
                value
            )

    last_data_row = len(rows) + 1

    format_excel_worksheet(
        worksheet,
        len(headers)
    )

    add_excel_summary_formulas(
        worksheet,
        sheet_config.get("summaries", []),
        len(headers),
        last_data_row
    )

    number_formats = sheet_config.get(
        "number_formats",
        {}
    )

    if not isinstance(number_formats, dict):

        raise ValueError(
            "Number formats must be a dictionary."
        )

    for column, number_format in number_formats.items():

        if not str(column).isdigit():

            raise ValueError(
                "Invalid number format column."
            )

        column = int(column)

        if not 1 <= column <= len(headers):

            raise ValueError(
                "Invalid number format column."
            )

        if not isinstance(number_format, str):

            raise ValueError(
                "Number format must be a string."
            )

        for row_number in range(
            2,
            worksheet.max_row + 1
        ):

            worksheet.cell(
                row=row_number,
                column=column
            ).number_format = number_format

    adjust_excel_column_widths(
        worksheet
    )

    chart_config = sheet_config.get(
        "chart"
    )

    if chart_config is not None:

        add_excel_chart(
            worksheet,
            chart_config,
            len(headers),
            last_data_row
        )

    return worksheet


def generate_excel(
    filename: str,
    sheets: list,
    title: str = "Excel Report",
    author: str = "OmniAgent AI"
):

    if not isinstance(title, str) or not title.strip():

        raise ValueError(
            "Workbook title cannot be empty."
        )

    if not isinstance(author, str):

        raise ValueError(
            "Author must be a string."
        )

    if not isinstance(sheets, list) or not sheets:

        raise ValueError(
            "Workbook sheets cannot be empty."
        )

    if len(sheets) > MAX_SHEETS:

        raise ValueError(
            "Maximum worksheet limit exceeded."
        )

    output = prepare_output_file(
        filename,
        "xlsx"
    )

    workbook = Workbook()

    workbook.remove(
        workbook.active
    )

    workbook.properties.title = title

    workbook.properties.creator = author

    sheet_details = []

    try:

        for sheet_config in sheets:

            worksheet = create_excel_worksheet(
                workbook,
                sheet_config
            )

            sheet_details.append({
                "sheet_name": worksheet.title,
                "data_rows": len(
                    sheet_config.get("rows", [])
                ),
                "columns": worksheet.max_column,
                "chart_included": (
                    sheet_config.get("chart")
                    is not None
                )
            })

        workbook.save(
            output["file_path"]
        )

        file_info = get_generated_file_info(
            output["filename"]
        )

    except Exception:

        Path(output["file_path"]).unlink(
            missing_ok=True
        )

        raise

    finally:

        workbook.close()

    return {
        **file_info,
        "workbook_title": title,
        "author": author,
        "total_sheets": len(sheet_details),
        "sheets": sheet_details,
        "message": "Excel workbook generated successfully."
    }
