import pymupdf4llm
import fitz  # This is the base PyMuPDF library

def extract_legal_pdf_with_hierarchy(pdf_path, output_md_path):
    # 1. Open the document to get its dimensions
    doc = fitz.open(pdf_path)
    
    # 2. Define the extraction area (The "Magic" part)
    # We define a 'margin' to ignore the bottom (footers) and top (headers)
    # 72 points = 1 inch. Adjust based on your PDF layout.
    for page in doc:
        page_rect = page.rect
        # Create a 'clip' rectangle: (x0, y0, x1, y1)
        # y1 is set to height - 50 to skip the footer on every page
        clip = fitz.Rect(0, 40, page_rect.width, page_rect.height - 50)
        
        # We can't pass 'clip' directly to the high-level tool, 
        # so we use PyMuPDF4LLM's internal engine.

    # 3. High-level extraction to Markdown
    # PyMuPDF4LLM automatically identifies headings by font weight/size
    md_text = pymupdf4llm.to_markdown(
        pdf_path, 
        margins=(40, 0, 50, 0) # (Top, Left, Bottom, Right) to exclude footers
    )

    # 4. Save the cleaned, hierarchical text
    with open(output_md_path, "w", encoding="utf-8") as f:
        f.write(md_text)
    
    print(f"Extraction complete! Hierarchy saved to {output_md_path}")

# Run the extraction on your Companies Act document
extract_legal_pdf_with_hierarchy("CompaniesAct2013.pdf", "Cleaned_CompaniesAct.md")