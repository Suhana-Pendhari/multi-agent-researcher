import re
from datetime import datetime
from io import BytesIO
from pathlib import Path

from fpdf import FPDF

FONT_REGULAR = [
    Path(r"C:\Windows\Fonts\arial.ttf"),
    Path(r"C:\Windows\Fonts\calibri.ttf"),
    Path(r"C:\Windows\Fonts\segoeui.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"),
    Path("/Library/Fonts/Arial.ttf"),
    Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
]
FONT_BOLD = [
    Path(r"C:\Windows\Fonts\arialbd.ttf"),
    Path(r"C:\Windows\Fonts\calibrib.ttf"),
    Path(r"C:\Windows\Fonts\segoeuib.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
    Path("/Library/Fonts/Arial Bold.ttf"),
    Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
]


def _first_existing(paths):
    for path in paths:
        if path.exists():
            return str(path)
    return None


def _clean_text(text: str, is_unicode_font: bool = True) -> str:
    text = str(text or "")
    # Format markdown links [Text](URL) -> Text (URL)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", text)
    # Strip markdown styling asterisks, underscores, backticks, hashes
    text = re.sub(r"[*_`]+", "", text)
    text = text.replace("\u00a0", " ")

    if not is_unicode_font:
        replacements = {
            "\u201c": '"',
            "\u201d": '"',
            "\u2018": "'",
            "\u2019": "'",
            "\u2014": "-",
            "\u2013": "-",
            "\u2022": "-",
            "\u2026": "...",
            "\u00b7": "-",
        }
        for k, v in replacements.items():
            text = text.replace(k, v)
        text = text.encode("latin-1", "replace").decode("latin-1")

    return text.strip()


class ReportPDF(FPDF):
    def __init__(self, font_family="Helvetica", *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.font_family_name = font_family

    def header(self):
        self.set_font(self.font_family_name, "B", 8)
        self.set_text_color(255, 140, 50)
        self.cell(0, 6, "ResearchMind  ·  AI Research Report  ·  Built by Suhana Pendhari", align="L", new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(255, 140, 50)
        self.set_line_width(0.3)
        self.line(self.l_margin, 14, self.w - self.r_margin, 14)
        self.ln(6)

    def footer(self):
        self.set_y(-14)
        self.set_font(self.font_family_name, size=8)
        self.set_text_color(130, 126, 120)
        self.cell(0, 8, f"Page {self.page_no()}  |  ResearchMind · Built by Suhana Pendhari  |  Multi-Agent Research System", align="C")


def build_report_pdf(topic: str, report: str, feedback: str | None = None) -> bytes:
    regular = _first_existing(FONT_REGULAR)
    bold = _first_existing(FONT_BOLD) or regular

    font_name = "Report" if regular else "Helvetica"
    is_unicode = regular is not None

    pdf = ReportPDF(font_family=font_name, format="A4")
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.set_margins(16, 18, 16)

    if regular:
        pdf.add_font("Report", "", regular)
        pdf.add_font("Report", "B", bold)

    pdf.add_page()

    # Topic Title
    pdf.set_font(font_name, "B", 18)
    pdf.set_text_color(24, 24, 28)
    clean_topic = _clean_text(topic, is_unicode) or "Research Report"
    pdf.multi_cell(0, 9, clean_topic, new_x="LMARGIN", new_y="NEXT")

    # Subtitle / Metadata timestamp
    pdf.ln(1)
    pdf.set_font(font_name, "", 9)
    pdf.set_text_color(120, 115, 110)
    timestamp = datetime.now().strftime("%B %d, %Y · %H:%M")
    pdf.cell(0, 5, f"Generated on {timestamp}  |  ResearchMind · Built by Suhana Pendhari", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    # Accent divider under title
    pdf.set_draw_color(230, 225, 220)
    pdf.set_line_width(0.2)
    pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
    pdf.ln(4)

    # Main Report Body
    pdf.set_font(font_name, "", 10.5)
    pdf.set_text_color(40, 38, 36)
    _write_markdown(pdf, font_name, report, is_unicode)

    # Critic Feedback Section (if provided)
    if feedback and str(feedback).strip():
        pdf.ln(4)
        pdf.set_draw_color(80, 200, 120)
        pdf.set_line_width(0.4)
        pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
        pdf.ln(4)

        pdf.set_font(font_name, "B", 13)
        pdf.set_text_color(40, 150, 80)
        pdf.cell(0, 8, "Critic Review & Quality Assessment", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

        pdf.set_font(font_name, "", 10)
        pdf.set_text_color(45, 43, 40)
        _write_markdown(pdf, font_name, feedback, is_unicode)

    return bytes(pdf.output())


def _render_table(pdf: FPDF, font_name: str, table_lines: list, is_unicode: bool) -> None:
    """Render a markdown table as a formatted grid in the PDF."""
    # Parse all rows, skip the separator row (---|---|---)
    rows = []
    for line in table_lines:
        if re.match(r"^\|[\s\-|:]+\|$", line.strip()):
            continue  # skip divider row
        cells = [_clean_text(c.strip(), is_unicode) for c in line.strip().strip("|").split("|")]
        if cells:
            rows.append(cells)

    if not rows:
        return

    # Determine column count and widths
    col_count = max(len(r) for r in rows)
    usable_w = pdf.epw
    col_w = usable_w / col_count

    pdf.ln(2)
    pdf.set_line_width(0.2)
    pdf.set_draw_color(180, 170, 160)

    for i, row in enumerate(rows):
        # Pad row to col_count
        while len(row) < col_count:
            row.append("")

        is_header = (i == 0)
        if is_header:
            pdf.set_font(font_name, "B", 9.5)
            pdf.set_fill_color(240, 235, 225)
            pdf.set_text_color(24, 24, 28)
        else:
            pdf.set_font(font_name, "", 9)
            fill = i % 2 == 0
            pdf.set_fill_color(250, 248, 245) if fill else pdf.set_fill_color(255, 255, 255)
            pdf.set_text_color(50, 48, 46)

        # Calculate max height needed for this row
        row_height = 6.5
        for cell in row:
            lines_needed = max(1, len(cell) // max(1, int(col_w / 2.2)) + 1)
            row_height = max(row_height, lines_needed * 5.5)
        row_height = min(row_height, 20)  # cap height

        x_start = pdf.l_margin
        y_start = pdf.get_y()

        for j, cell in enumerate(row):
            pdf.set_xy(x_start + j * col_w, y_start)
            pdf.multi_cell(
                col_w,
                row_height / max(1, cell.count("\n") + 1),
                cell,
                border=1,
                fill=True,
                new_x="RIGHT",
                new_y="TOP",
                align="L",
            )

        pdf.set_xy(pdf.l_margin, y_start + row_height)

    pdf.ln(3)
    pdf.set_font(font_name, "", 10.5)
    pdf.set_text_color(40, 38, 36)
    pdf.set_draw_color(230, 225, 220)


def _write_markdown(pdf: FPDF, font_name: str, text: str, is_unicode: bool = True) -> None:
    bullet_char = "•" if is_unicode else "-"
    lines = str(text or "").splitlines()
    table_buffer: list[str] = []

    def flush_table():
        if table_buffer:
            _render_table(pdf, font_name, table_buffer, is_unicode)
            table_buffer.clear()

    for raw in lines:
        line = raw.rstrip()

        # Detect table rows (lines that start and end with |)
        if re.match(r"^\|.+\|$", line.strip()):
            table_buffer.append(line.strip())
            continue
        else:
            flush_table()

        if not line.strip():
            pdf.ln(2.5)
            continue

        heading = re.match(r"^(#{1,4})\s+(.*)$", line)
        bullet = re.match(r"^[-*]\s+(.*)$", line)
        numbered = re.match(r"^(\d+[\.\)])\s+(.*)$", line)

        if heading:
            level = len(heading.group(1))
            size = {1: 14, 2: 12.5, 3: 11.5, 4: 10.5}.get(level, 11)
            pdf.ln(2.5)
            pdf.set_font(font_name, "B", size)
            pdf.set_text_color(24, 24, 28)
            pdf.multi_cell(0, 7.5, _clean_text(heading.group(2), is_unicode), new_x="LMARGIN", new_y="NEXT")
            pdf.set_font(font_name, "", 10.5)
            pdf.set_text_color(40, 38, 36)
            continue

        if bullet:
            pdf.set_x(pdf.l_margin + 4)
            pdf.multi_cell(
                pdf.epw - 4,
                6.0,
                f"{bullet_char}  {_clean_text(bullet.group(1), is_unicode)}",
                new_x="LMARGIN",
                new_y="NEXT",
            )
            continue

        if numbered:
            num_tag = numbered.group(1)
            pdf.set_x(pdf.l_margin + 4)
            pdf.multi_cell(
                pdf.epw - 4,
                6.0,
                f"{num_tag} {_clean_text(numbered.group(2), is_unicode)}",
                new_x="LMARGIN",
                new_y="NEXT",
            )
            continue

        pdf.multi_cell(0, 6.0, _clean_text(line, is_unicode), new_x="LMARGIN", new_y="NEXT")

    flush_table()  # flush any trailing table
