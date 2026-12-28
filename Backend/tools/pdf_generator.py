
from xml.sax.saxutils import escape
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch

from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle
)

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    LongTable,
    TableStyle,
    PageBreak
)

from tools.output_manager import (
    prepare_output_file,
    get_generated_file_info
)


def create_pdf_styles():

    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            name="OmniTitle",
            fontName="Helvetica-Bold",
            fontSize=22,
            leading=28,
            textColor=colors.HexColor("#17365D"),
            spaceAfter=12
        )
    )

    styles.add(
        ParagraphStyle(
            name="OmniSubtitle",
            fontName="Helvetica",
            fontSize=11,
            leading=16,
            textColor=colors.HexColor("#64748B"),
            spaceAfter=18
        )
    )

    styles.add(
        ParagraphStyle(
            name="OmniHeading",
            fontName="Helvetica-Bold",
            fontSize=14,
            leading=19,
            textColor=colors.HexColor("#17365D"),
            spaceBefore=12,
            spaceAfter=8,
            keepWithNext=True
        )
    )

    styles.add(
        ParagraphStyle(
            name="OmniBody",
            fontName="Helvetica",
            fontSize=10,
            leading=15,
            textColor=colors.HexColor("#263238"),
            spaceAfter=8
        )
    )

    styles.add(
        ParagraphStyle(
            name="OmniBullet",
            parent=styles["OmniBody"],
            leftIndent=15,
            bulletIndent=3
        )
    )

    styles.add(
        ParagraphStyle(
            name="OmniTableHeader",
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=13,
            textColor=colors.white
        )
    )

    styles.add(
        ParagraphStyle(
            name="OmniTableCell",
            fontName="Helvetica",
            fontSize=9,
            leading=13,
            textColor=colors.HexColor("#263238")
        )
    )

    return styles


def create_safe_paragraph(text, style):

    safe_text = escape(str(text))

    safe_text = safe_text.replace(
        "\n",
        "<br/>"
    )

    return Paragraph(
        safe_text,
        style
    )


def create_pdf_table(
    headers: list,
    rows: list,
    styles,
    available_width: float
):

    if not isinstance(headers, list) or not headers:

        raise ValueError(
            "Table headers cannot be empty."
        )

    if not isinstance(rows, list):

        raise ValueError(
            "Table rows must be a list."
        )

    if len(headers) > 8:

        raise ValueError(
            "PDF tables support a maximum of 8 columns."
        )

    table_data = [
        [
            create_safe_paragraph(
                header,
                styles["OmniTableHeader"]
            )
            for header in headers
        ]
    ]

    for row in rows:

        if not isinstance(row, (list, tuple)):

            raise ValueError(
                "Each table row must be a list or tuple."
            )

        if len(row) != len(headers):

            raise ValueError(
                "Table row length must match headers."
            )

        table_data.append(
            [
                create_safe_paragraph(
                    value,
                    styles["OmniTableCell"]
                )
                for value in row
            ]
        )

    column_width = (
        available_width / len(headers)
    )

    table = LongTable(
        table_data,
        colWidths=[
            column_width
        ] * len(headers),
        repeatRows=1,
        hAlign="LEFT",
        splitByRow=1,
        splitInRow=1
    )

    table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.HexColor("#17365D")
            ),
            (
                "ROWBACKGROUNDS",
                (0, 1),
                (-1, -1),
                [
                    colors.white,
                    colors.HexColor("#F1F5F9")
                ]
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.4,
                colors.HexColor("#CBD5E1")
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "TOP"
            ),
            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                7
            ),
            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                7
            )
        ])
    )

    return table


def add_pdf_footer(canvas, document):

    canvas.saveState()

    page_width, page_height = (
        document.pagesize
    )

    canvas.setStrokeColor(
        colors.HexColor("#CBD5E1")
    )

    canvas.line(
        document.leftMargin,
        45,
        page_width - document.rightMargin,
        45
    )

    canvas.setFont(
        "Helvetica",
        8
    )

    canvas.setFillColor(
        colors.HexColor("#64748B")
    )

    canvas.drawString(
        document.leftMargin,
        30,
        "Generated by OmniAgent AI"
    )

    canvas.drawRightString(
        page_width - document.rightMargin,
        30,
        f"Page {document.page}"
    )

    canvas.restoreState()


def generate_pdf(
    filename: str,
    title: str,
    sections: list,
    subtitle: str = "",
    author: str = "OmniAgent AI"
):

    if not isinstance(title, str) or not title.strip():

        raise ValueError(
            "PDF title cannot be empty."
        )

    if not isinstance(sections, list) or not sections:

        raise ValueError(
            "PDF sections cannot be empty."
        )

    if not isinstance(subtitle, str):

        raise ValueError(
            "Subtitle must be a string."
        )

    if not isinstance(author, str):

        raise ValueError(
            "Author must be a string."
        )

    output = prepare_output_file(
        filename,
        "pdf"
    )

    styles = create_pdf_styles()

    document = SimpleDocTemplate(
        output["file_path"],
        pagesize=A4,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.85 * inch,
        title=title,
        author=author
    )

    story = []

    story.append(
        create_safe_paragraph(
            title,
            styles["OmniTitle"]
        )
    )

    if subtitle.strip():

        story.append(
            create_safe_paragraph(
                subtitle,
                styles["OmniSubtitle"]
            )
        )

    for section in sections:

        if not isinstance(section, dict):

            raise ValueError(
                "Each section must be a dictionary."
            )

        section_type = section.get(
            "type",
            "paragraph"
        )

        if section_type == "heading":

            story.append(
                create_safe_paragraph(
                    section.get("text", ""),
                    styles["OmniHeading"]
                )
            )

        elif section_type == "paragraph":

            story.append(
                create_safe_paragraph(
                    section.get("text", ""),
                    styles["OmniBody"]
                )
            )

        elif section_type == "bullets":

            items = section.get("items", [])

            if not isinstance(items, list):

                raise ValueError(
                    "Bullet items must be a list."
                )

            for item in items:

                story.append(
                    Paragraph(
                        escape(str(item)).replace(
                            "\n", "<br/>"
                        ),
                        styles["OmniBullet"],
                        bulletText="\u2022"
                    )
                )

        elif section_type == "table":

            table = create_pdf_table(
                headers=section.get("headers", []),
                rows=section.get("rows", []),
                styles=styles,
                available_width=document.width - 12
            )

            story.append(table)

            story.append(Spacer(1, 12))

        elif section_type == "page_break":

            story.append(PageBreak())

        else:

            raise ValueError(
                f"Unsupported section type: {section_type}"
            )

    try:

        document.build(
            story,
            onFirstPage=add_pdf_footer,
            onLaterPages=add_pdf_footer
        )

        file_info = get_generated_file_info(
            output["filename"]
        )

    except Exception:

        Path(output["file_path"]).unlink(
            missing_ok=True
        )

        raise

    return {
        **file_info,
        "document_title": title,
        "author": author,
        "total_sections": len(sections),
        "message": "PDF generated successfully."
    }
