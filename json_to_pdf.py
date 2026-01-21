import json
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    PageBreak
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import inch


def json_to_pdf(json_path: str, output_pdf: str):
    # Load JSON
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # PDF setup
    doc = SimpleDocTemplate(
        output_pdf,
        pagesize=A4,
        leftMargin=50,
        rightMargin=50,
        topMargin=50,
        bottomMargin=50
    )

    styles = getSampleStyleSheet()

    # Styles
    structure_style = ParagraphStyle(
        "Structure",
        parent=styles["Normal"],
        fontSize=14,
        leading=18,
        alignment=TA_CENTER,
        spaceAfter=20,
        fontName="Helvetica-Bold"
    )

    item_title_style = ParagraphStyle(
        "ItemTitle",
        parent=styles["Normal"],
        fontSize=11.5,
        leading=15,
        spaceBefore=12,
        spaceAfter=6,
        fontName="Helvetica-Bold"
    )

    text_style = ParagraphStyle(
        "Text",
        parent=styles["Normal"],
        fontSize=10.5,
        leading=14,
        spaceAfter=6
    )

    elements = []

    def render_item(item):
        """Render section / article"""
        header = f"{item['type'].capitalize()} {item.get('number', '')}"
        if item.get("title"):
            header += f" — {item['title']}"

        elements.append(Paragraph(header, item_title_style))

        if item.get("text"):
            for para in item["text"].split("\n"):
                elements.append(Paragraph(para.strip(), text_style))

    # Iterate JSON
    for block in data:

        # CASE 1: Chapter
        if block["type"] == "chapter":
            elements.append(PageBreak())
            title = f"CHAPTER {block['number']}"
            if block.get("title"):
                title += f": {block['title']}"
            elements.append(Paragraph(title, structure_style))

            for sec in block.get("sections", []):
                render_item(sec)

        # CASE 2: Part
        elif block["type"] == "part":
            elements.append(PageBreak())
            title = f"PART {block['number']}"
            if block.get("title"):
                title += f": {block['title']}"
            elements.append(Paragraph(title, structure_style))

            for art in block.get("articles", []):
                render_item(art)

        # CASE 3: Standalone Section / Article
        else:
            render_item(block)

    doc.build(elements)
    print(f"✓ PDF created: {output_pdf}")


def main():
    json_file = input("Enter JSON file path: ").strip()
    if not json_file:
        print("No JSON file provided.")
        return

    output_pdf = json_file.replace(".json", ".pdf")
    json_to_pdf(json_file, output_pdf)


if __name__ == "__main__":
    main()
