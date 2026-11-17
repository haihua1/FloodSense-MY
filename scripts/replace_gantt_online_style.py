from datetime import datetime, timedelta
from pathlib import Path
from textwrap import shorten

from docx import Document
from docx.oxml.ns import qn
from openpyxl import load_workbook
from PIL import Image, ImageDraw, ImageFont


SOURCE = Path("/Users/macbook/Downloads/Fong_Hai_Hua_TP070408_FYP_Complete_Chapter_1-6_Final_OnlineGantt.docx")
SCHEDULE = Path("/Users/macbook/Downloads/FloodSense_MY_FYP_Gantt_Chart.xlsx")
CHART = Path("/Users/macbook/Downloads/FloodSense_MY_FYP_Gantt_Chart_OnlineGantt_Neutral.png")
OUTPUT = Path("/Users/macbook/Downloads/Fong_Hai_Hua_TP070408_FYP_Complete_Chapter_1-6_Final_OnlineGantt_Neutral.docx")


def font(name, size):
    return ImageFont.truetype(f"/System/Library/Fonts/Supplemental/{name}.ttf", size)


def load_items():
    rows = load_workbook(SCHEDULE, data_only=True, read_only=True)["Schedule Data"]
    return [
        {"task": str(task), "start": start, "end": end, "status": str(status)}
        for task, start, end, status, _ in rows.iter_rows(min_row=2, values_only=True)
        if task and isinstance(start, datetime) and isinstance(end, datetime)
    ]


def build_chart(items):
    width, height = 2400, 3100
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    regular, small = font("Arial", 30), font("Arial", 25)
    bold, title = font("Arial Bold", 31), font("Arial Bold", 48)

    blue = "#0B70D1"
    grid, minor, header, text = "#CFD5DC", "#EEF1F4", "#F0F0F0", "#20252B"
    left, id_right, task_right, right = 55, 145, 1040, 2345
    chart_top, year_h, month_h, week_h, row_h = 260, 48, 70, 58, 69
    body_top = chart_top + year_h + month_h + week_h
    start_date, end_date = datetime(2026, 1, 26), datetime(2026, 9, 6)
    total_days = (end_date - start_date).days + 1

    draw.text((55, 45), "FloodSense MY Final Year Project Timeline", font=title, fill="#17365D")
    draw.text((60, 142), "Schedule view: bars represent task duration, not completion status.", font=small, fill="#4B5563")

    # OnlineGantt-style left task list and compact year/month/week timeline headers.
    draw.rectangle((left, chart_top, right, body_top + len(items) * row_h), outline=grid, width=3)
    draw.rectangle((left, chart_top, task_right, body_top), fill=header, outline=grid, width=2)
    draw.text((left + 24, chart_top + 104), "ID", font=bold, fill=text)
    draw.text((id_right + 20, chart_top + 104), "Task Name", font=bold, fill=text)
    draw.line((id_right, chart_top, id_right, body_top + len(items) * row_h), fill=grid, width=2)
    draw.line((task_right, chart_top, task_right, body_top + len(items) * row_h), fill=grid, width=3)

    timeline_width = right - task_right

    def xpos(day):
        return task_right + int(((day - start_date).days / total_days) * timeline_width)

    draw.rectangle((task_right, chart_top, right, chart_top + year_h), fill=header, outline=grid, width=2)
    draw.text(((task_right + right) // 2 - 42, chart_top + 8), "2026", font=bold, fill=text)

    cursor = datetime(start_date.year, start_date.month, 1)
    while cursor <= end_date:
        next_month = datetime(cursor.year + (cursor.month == 12), 1 if cursor.month == 12 else cursor.month + 1, 1)
        a, b = max(cursor, start_date), min(next_month, end_date + timedelta(days=1))
        x1, x2 = xpos(a), xpos(b)
        draw.rectangle((x1, chart_top + year_h, x2, chart_top + year_h + month_h), fill=header, outline=grid, width=2)
        label = cursor.strftime("%b")
        box = draw.textbbox((0, 0), label, font=bold)
        draw.text(((x1 + x2 - box[2] + box[0]) / 2, chart_top + year_h + 18), label, font=bold, fill=text)
        cursor = next_month

    week = start_date
    while week <= end_date:
        x1 = xpos(week)
        draw.line((x1, chart_top + year_h + month_h, x1, body_top + len(items) * row_h), fill=grid, width=2)
        draw.text((x1 + 6, chart_top + year_h + month_h + 13), week.strftime("%d"), font=small, fill=text)
        for day in range(1, 7):
            x_minor = xpos(week + timedelta(days=day))
            draw.line((x_minor, body_top, x_minor, body_top + len(items) * row_h), fill=minor, width=1)
        week += timedelta(days=7)
    draw.line((left, body_top, right, body_top), fill=grid, width=2)

    for index, item in enumerate(items, 1):
        y1, y2 = body_top + (index - 1) * row_h, body_top + index * row_h
        task = item["task"]
        is_part = task.startswith("PART ")
        is_chapter = task.startswith("CHAPTER ")
        if is_part:
            draw.rectangle((left, y1, right, y2), fill="#F2F4F6")
        elif is_chapter:
            draw.rectangle((left, y1, right, y2), fill="#F8FAFC")
        draw.line((left, y2, right, y2), fill=grid, width=1)
        draw.text((left + 27, y1 + 18), str(index), font=regular, fill=text)
        label_x = id_right + 18
        if is_part:
            draw.polygon([(label_x, y1 + 28), (label_x + 14, y1 + 28), (label_x + 7, y1 + 37)], fill="#58616B")
            label_x += 26
        elif not is_chapter:
            label_x += 30
        label = shorten(task, width=47 if is_part else 51, placeholder="...")
        draw.text((label_x, y1 + 17), label, font=bold if is_part or is_chapter else regular, fill=text)

        x1 = xpos(max(item["start"], start_date))
        x2 = max(x1 + 11, xpos(min(item["end"] + timedelta(days=1), end_date + timedelta(days=1))))
        y_bar1, y_bar2 = y1 + 17, y2 - 17
        draw.rounded_rectangle((x1, y_bar1, x2, y_bar2), radius=5, fill=blue)

    footer_y = body_top + len(items) * row_h + 35
    draw.text((55, footer_y), "All bars use one neutral colour and indicate scheduled duration only.", font=small, fill="#4B5563")
    draw.text((55, footer_y + 42), "The figure does not claim that every task has been completed.", font=small, fill="#4B5563")
    image.save(CHART, optimize=True)


def replace_chart():
    doc = Document(SOURCE)
    paragraph = doc.paragraphs[703]
    blips = paragraph._p.xpath(".//a:blip")
    if len(blips) != 1 or blips[0].get(qn("r:embed")) != "rId107":
        raise RuntimeError("Appendix F Gantt image was not found at the expected location")
    doc.part.related_parts["rId107"]._blob = CHART.read_bytes()
    doc.save(OUTPUT)


if __name__ == "__main__":
    items = load_items()
    assert len(items) == 35 and min(item["start"] for item in items) == datetime(2026, 1, 30)
    build_chart(items)
    replace_chart()
    print(OUTPUT)
