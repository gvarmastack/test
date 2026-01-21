import pdfplumber
import re
import json

# -----------------------------
# REGEX DEFINITIONS
# -----------------------------

CHAPTER_RE = re.compile(r'^CHAPTER\s+([IVXLC]+)\b', re.IGNORECASE)
PART_RE = re.compile(r'^PART\s+([IVXLC]+|[A-Z])\b', re.IGNORECASE)

SECTION_RE = re.compile(r'^(\d+[A-Z]?(?:-[A-Z])?)\.\s*(.*)')
SUBSECTION_RE = re.compile(r'^\((\d+)\)\s*(.*)')
NUMBERED_LINE_RE = re.compile(r'^\d+\.\s+')

# -----------------------------
# HELPERS
# -----------------------------

def clean_line(line: str) -> str:
    line = line.replace("�", "")
    return re.sub(r'\s+', ' ', line).strip()

def normalize_line(line: str) -> str:
    line = re.sub(r'^\d+\s*\[', '', line)
    line = re.sub(r'^\d+\s*\(', '', line)
    return line.strip()

def split_title_body(text: str):
    """
    Split section title and inline body using — / – / -
    """
    parts = re.split(r'\s*[—–-]\s*', text, maxsplit=1)
    title = parts[0].strip()
    body = parts[1].strip() if len(parts) > 1 else ""
    return title, body

def is_year_line(line: str) -> bool:
    m = re.fullmatch(r'(\d{4})\.', line)
    return bool(m and 1700 <= int(m.group(1)) <= 2100)

def is_year_line(line: str) -> bool:
    """
    Detects standalone year lines like '1932.' or '1988.'
    """
    m = re.match(r'^(\d{4})\.$', line)
    if not m:
        return False

    year = int(m.group(1))
    return 1700 <= year <= 2100

def is_editorial_footer(line: str) -> bool:
    return bool(re.match(
        r'''
        ^\d+\.\s+(
            Subs\.|
            Ins\.|
            substituted|
            inserted|
            omitted|
            proviso\s+ins\.|
            Explanation|
            Vide|
            by\s+Act\s+\d+|
            Act\s+\d+\s+of\s+\d{4}|
            ibid|
            Schedule|
            Gazette|
            Notification|
            S\.O\.|
            w\.e\.f\.
        )
        ''',
        line,
        re.IGNORECASE | re.VERBOSE
    ))

# -----------------------------
# MAIN EXTRACTOR
# -----------------------------

def extract_companies_act(pdf_path: str):
    data = []

    current_chapter = None
    current_part = None
    current_section = None
    current_subsection = None
    chapter_title_pending = False
    law_started = False

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if not text:
                continue

            text_upper = text.upper()

            # ---- START ONLY AFTER ACT BODY ----
            if not law_started:
                if re.search(r'^\s*CHAPTER\s+I\b', text_upper, re.MULTILINE):
                    law_started = True
                else:
                    continue

            for raw in text.split("\n"):
                line = clean_line(raw)
                if not line:
                    continue

                line = normalize_line(line)

                # 🚫 Drop footnotes early
                if is_editorial_footer(line):
                    continue

                # -------- CHAPTER --------
                ch = CHAPTER_RE.match(line)
                if ch:
                    current_chapter = {
                        "chapter_number": ch.group(1),
                        "chapter_title": "",
                        "parts": [],
                        "sections": []
                    }
                    data.append(current_chapter)
                    current_part = None
                    current_section = None
                    current_subsection = None
                    chapter_title_pending = True
                    continue

                # -------- CHAPTER TITLE --------
                if chapter_title_pending and current_chapter:
                    if not SECTION_RE.match(line) and not PART_RE.match(line):
                        current_chapter["chapter_title"] = line
                        chapter_title_pending = False
                        continue
                    chapter_title_pending = False

                # -------- PART --------
                pt = PART_RE.match(line)
                if pt and current_chapter:
                    current_part = {
                        "part_number": pt.group(1),
                        "part_title": "",
                        "sections": []
                    }
                    current_chapter["parts"].append(current_part)
                    current_section = None
                    current_subsection = None
                    continue
                # 🚫 Prevent years like '1988.' from becoming sections
                if current_section and is_year_line(line):
                    current_section["text"] += " " + line
                    continue

                # -------- SECTION --------
                sec = SECTION_RE.match(line)
                if sec and current_chapter:
                    title, body = split_title_body(sec.group(2))

                    current_section = {
                        "section_number": sec.group(1),
                        "section_title": title,
                        "text": body,
                        "subsections": []
                    }

                    if current_part:
                        current_part["sections"].append(current_section)
                    else:
                        current_chapter["sections"].append(current_section)

                    current_subsection = None
                    continue

                # -------- SUBSECTION --------
                sub = SUBSECTION_RE.match(line)
                if sub and current_section:
                    current_subsection = {
                        "subsection_number": sub.group(1),
                        "text": sub.group(2)
                    }
                    current_section["subsections"].append(current_subsection)
                    continue

                # -------- YEAR LINE --------
                if current_section and is_year_line(line):
                    current_section["text"] += " " + line
                    continue

                # -------- DROP NUMBERED AMENDMENTS --------
                if NUMBERED_LINE_RE.match(line):
                    continue

                # -------- CONTINUATION --------
                if current_subsection:
                    current_subsection["text"] += " " + line
                elif current_section:
                    current_section["text"] += " " + line

    return data

# -----------------------------
# SAVE JSON
# -----------------------------

def save_json(data, output_path):
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

# -----------------------------
# ENTRY POINT
# -----------------------------

if __name__ == "__main__":
    pdf_file = "indian_partnership_act_1932.pdf"
    output_file = "indian_partnership_act_1932_2.json"

    result = extract_companies_act(pdf_file)
    save_json(result, output_file)

    print("Extraction completed successfully.")
