import pymupdf4llm
import re

def extract_with_strict_sections(pdf_path, output_md_path):
    # 1. High-level extraction with specific margins
    # top=40, bottom=60 helps skip the "16", "17" page numbers and headers
    md_text = pymupdf4llm.to_markdown(
        pdf_path, 
        margins=(40, 0, 60, 0) 
    )

    # 2. Logic to handle Section Ambiguity
    lines = md_text.split('\n')
    cleaned_output = []
    seen_sections = set()

    # Pattern: Matches "**1. Title.—**" or "## 1. Title"
    # This prevents the notification dates from being treated as sections
    section_pattern = re.compile(r'^(\*\*|#+)\s*(\d+)\.\s+.*?—')

    for line in lines:
        match = section_pattern.match(line.strip())
        if match:
            section_num = match.group(2)
            if section_num in seen_sections:
                # If we've seen this section definition before, 
                # downgrade it to normal text so it doesn't break hierarchy
                cleaned_output.append(line.replace("**", "").replace("#", ""))
                continue
            else:
                seen_sections.add(section_num)
                cleaned_output.append(line)
        else:
            cleaned_output.append(line)

    # 3. Save the result
    final_md = "\n".join(cleaned_output)
    with open(output_md_path, "w", encoding="utf-8") as f:
        f.write(final_md)
    
    print(f"Extraction complete! Filtered {len(seen_sections)} unique sections.")

extract_with_strict_sections("CompaniesAct2013.pdf", "Strict_CompaniesAct.md")