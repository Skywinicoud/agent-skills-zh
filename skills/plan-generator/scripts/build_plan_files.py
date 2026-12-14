#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_plan_files.py — Plan Generator helper.

Reads a plan.json (see SKILL.md for schema) and produces:
  - plan.xlsx  : all-English daily task sheet (openpyxl)
  - plan.ics   : standard iCalendar 2.0 file importable by Google/Apple/Outlook

Usage:
  python build_plan_files.py plan.json [--outdir <dir>]

Dependencies: openpyxl  (ics is generated with the stdlib, no extra deps)
"""

import argparse
import json
import os
import sys
from datetime import date, datetime, timedelta, timezone

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
except ImportError as e:  # pragma: no cover
    sys.stderr.write("ERROR: openpyxl is required. Install it in the venv: pip install openpyxl\n")
    raise

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
COLUMNS = ["Date", "Weekday", "Start", "End", "Task", "Category", "Reference URL", "Notes"]

# Light fills per category family (goal / fixed / rest). Falls back to white.
CATEGORY_FILL = {
    "goal": "EAF2FB",   # light blue  -> Goal / *
    "fixed": "FDEFE2",  # light amber -> Fixed / Existing
    "rest": "EAF7EC",   # light green -> Rest / Buffer
}
HEADER_FILL = "305496"
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
THIN = Side(style="thin", color="D9D9D9")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP_TOP = Alignment(wrap_text=True, vertical="top")
CENTER = Alignment(horizontal="center", vertical="top")


def category_family(category: str) -> str:
    c = (category or "").lower()
    if c.startswith("fixed") or "existing" in c:
        return "fixed"
    if c.startswith("rest") or "buffer" in c:
        return "rest"
    if c.startswith("goal"):
        return "goal"
    return ""


def weekday_name(d: date) -> str:
    return d.strftime("%A")


def parse_date(s: str) -> date:
    return datetime.strptime(s.strip(), "%Y-%m-%d").date()


# ---------------------------------------------------------------------------
# ICS helpers (RFC 5545, minimal but correct)
# ---------------------------------------------------------------------------
def ics_escape(text: str) -> str:
    if text is None:
        return ""
    return text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def fold_line(line: str) -> str:
    """Fold long lines per RFC 5545 (75 octet soft limit, simple char count)."""
    if len(line) <= 75:
        return line
    out = line[:75]
    rest = line[75:]
    while rest:
        out += "\r\n " + rest[:74]
        rest = rest[74:]
    return out


def build_ics(data: dict, out_path: str) -> None:
    meta = data.get("meta", {})
    reminder = int(meta.get("reminder_minutes", 0) or 0)

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Plan Generator//Plan Generator//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
    ]

    for day in data.get("days", []):
        d = parse_date(day["date"])
        for item in day.get("items", []):
            task = item.get("task", "").strip()
            start = (item.get("start") or "").strip()
            end = (item.get("end") or "").strip()
            category = item.get("category", "").strip()
            url = (item.get("url") or "").strip()
            notes = (item.get("notes") or "").strip()

            desc_parts = []
            if category:
                desc_parts.append(f"Category: {category}")
            if notes:
                desc_parts.append(notes)
            if url:
                desc_parts.append(f"Reference: {url}")
            description = " | ".join(desc_parts)

            lines.append("BEGIN:VEVENT")

            if start and end:
                dt_start = d.strftime("%Y%m%d") + "T" + start.replace(":", "") + "00"
                dt_end = d.strftime("%Y%m%d") + "T" + end.replace(":", "") + "00"
                lines.append(f"DTSTART:{dt_start}")
                lines.append(f"DTEND:{dt_end}")
            else:
                # All-day event; DTEND is exclusive next day.
                lines.append(f"DTSTART;VALUE=DATE:{d.strftime('%Y%m%d')}")
                lines.append(f"DTEND;VALUE=DATE:{(d + timedelta(days=1)).strftime('%Y%m%d')}")

            lines.append(f"SUMMARY:{ics_escape(task)}")
            if description:
                lines.append(fold_line(f"DESCRIPTION:{ics_escape(description)}"))
            if url:
                lines.append(fold_line(f"URL:{url}"))
            lines.append(f"UID:{d.strftime('%Y%m%d')}-{abs(hash(task + start))}@plan-generator")
            lines.append(f"DTSTAMP:{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}")

            if reminder > 0 and start and end:
                lines.append("BEGIN:VALARM")
                lines.append("TRIGGER:-PT%dM" % reminder)
                lines.append("ACTION:DISPLAY")
                lines.append(f"DESCRIPTION:{ics_escape(task)}")
                lines.append("END:VALARM")

            lines.append("END:VEVENT")

    lines.append("END:VCALENDAR")

    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\r\n".join(lines) + "\r\n")


# ---------------------------------------------------------------------------
# XLSX builder
# ---------------------------------------------------------------------------
def build_xlsx(data: dict, out_path: str) -> int:
    wb = Workbook()
    ws = wb.active
    ws.title = "Plan"

    # Header
    ws.append(COLUMNS)
    for col_idx, _ in enumerate(COLUMNS, start=1):
        c = ws.cell(row=1, column=col_idx)
        c.font = HEADER_FONT
        c.fill = PatternFill("solid", fgColor=HEADER_FILL)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BORDER

    row_count = 0
    for day in data.get("days", []):
        d = parse_date(day["date"])
        wd = weekday_name(d)
        for item in day.get("items", []):
            start = (item.get("start") or "").strip()
            end = (item.get("end") or "").strip()
            url = (item.get("url") or "").strip()
            row = [
                d.strftime("%Y-%m-%d"),
                wd,
                start if start else "All day",
                end if end else "All day",
                item.get("task", ""),
                item.get("category", ""),
                url,
                item.get("notes", ""),
            ]
            ws.append(row)
            row_count += 1
            r = ws.max_row
            fam = category_family(item.get("category", ""))
            fill = PatternFill("solid", fgColor=CATEGORY_FILL[fam]) if fam else None
            for col_idx in range(1, len(COLUMNS) + 1):
                cell = ws.cell(row=r, column=col_idx)
                cell.border = BORDER
                cell.alignment = WRAP_TOP if col_idx in (5, 7, 8) else CENTER
                if fill:
                    cell.fill = fill
            # Hyperlink the URL cell
            if url:
                ucell = ws.cell(row=r, column=7)
                ucell.hyperlink = url
                ucell.font = Font(color="0563C1", underline="single")

    # Freeze header row
    ws.freeze_panes = "A2"

    # Column widths
    widths = [12, 10, 9, 9, 46, 18, 40, 40]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # Auto row height is left to the viewer; ensure wrap is on (done above).
    wb.save(out_path)
    return row_count


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser(description="Build plan.xlsx and plan.ics from plan.json")
    ap.add_argument("json_path", help="Path to plan.json")
    ap.add_argument("--outdir", default=None, help="Output directory (default: json file's dir)")
    args = ap.parse_args()

    if not os.path.isfile(args.json_path):
        sys.stderr.write(f"ERROR: plan.json not found: {args.json_path}\n")
        return 2

    with open(args.json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    outdir = args.outdir or os.path.dirname(os.path.abspath(args.json_path))
    os.makedirs(outdir, exist_ok=True)

    xlsx_path = os.path.join(outdir, "plan.xlsx")
    ics_path = os.path.join(outdir, "plan.ics")

    n = build_xlsx(data, xlsx_path)
    build_ics(data, ics_path)

    print(f"OK  plan.xlsx  -> {xlsx_path}  ({n} task rows)")
    print(f"OK  plan.ics   -> {ics_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
