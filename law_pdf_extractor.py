import pdfplumber
import re
import json

class LawPDFExtractor:
    def __init__(self):
        self.data = []
        
    def clean_line(self, line):
        """Clean a single line"""
        if not line:
            return ""
        line = line.replace("�", "").replace("\n", " ").replace("\t", " ")
        line = re.sub(r'\s+', ' ', line)
        return line.strip()
    
    def extract_from_pdf(self, pdf_path):
        """Main extraction method - line by line processing"""
        print(f"Extracting from: {pdf_path}")
        
        # Read PDF line by line
        lines = []
        
        with pdfplumber.open(pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages, 1):
                print(f"Reading page {page_num}/{len(pdf.pages)}")
                text = page.extract_text()
                if text:
                    # Split into lines and clean each
                    page_lines = text.split('\n')
                    for line in page_lines:
                        cleaned = self.clean_line(line)
                        if cleaned and len(cleaned) > 3:  # Skip very short lines
                            lines.append(cleaned)
        
        # Determine document type
        full_text = " ".join(lines)
        doc_type = self._detect_document_type(full_text)
        
        # Extract based on type
        if doc_type == 'constitution':
            return self._extract_constitution(lines)
        elif doc_type == 'it_act':
            return self._extract_it_act(lines)
        else:
            return self._extract_generic(lines)
    
    def _detect_document_type(self, text):
        """Detect document type from text"""
        text_upper = text.upper()
        
        if "CONSTITUTION OF INDIA" in text_upper:
            return 'constitution'
        elif "INFORMATION TECHNOLOGY ACT" in text_upper:
            return 'it_act'
        elif "ACT NO" in text_upper or "AN ACT TO" in text_upper:
            return 'act'
        else:
            return 'generic'
    
    def _extract_constitution(self, lines):
        """Extract Constitution format"""
        print("Extracting: Constitution (Parts & Articles)")
        
        result = []
        current_part = None
        current_article = None
        current_text = []
        
        for line in lines:
            # Check for PART
            part_match = re.match(r'^PART\s+([IVXLC]+|\d+|[A-Z])\b', line, re.IGNORECASE)
            if part_match:
                # Save previous article
                if current_article and current_text:
                    current_article['text'] = ' '.join(current_text)
                    if current_part:
                        current_part['articles'].append(current_article)
                    else:
                        result.append(current_article)
                    current_text = []
                
                # Create new part
                title = line.replace(f"PART {part_match.group(1)}", "").strip(" .-")
                current_part = {
                    'type': 'part',
                    'number': part_match.group(1),
                    'title': title,
                    'articles': []
                }
                result.append(current_part)
                current_article = None
                continue
            
            # Check for ARTICLE with dash separator
            article_match = re.match(r'^(\d+[A-Z]?)\.\s+([^—]+)—(.+)', line)
            if article_match:
                # Save previous article
                if current_article and current_text:
                    current_article['text'] = ' '.join(current_text)
                    if current_part:
                        current_part['articles'].append(current_article)
                    else:
                        result.append(current_article)
                    current_text = []
                
                # Extract article
                art_num = article_match.group(1)
                title = article_match.group(2).strip()
                text_start = article_match.group(3).strip()
                
                current_article = {
                    'type': 'article',
                    'number': art_num,
                    'title': title,
                    'text': text_start
                }
                
                if text_start:
                    current_text = [text_start]
                continue
            
            # Check for ARTICLE without dash (simple)
            article_simple = re.match(r'^(\d+[A-Z]?)\.\s+(.+)', line)
            if article_simple:
                # Save previous article
                if current_article and current_text:
                    current_article['text'] = ' '.join(current_text)
                    if current_part:
                        current_part['articles'].append(current_article)
                    else:
                        result.append(current_article)
                    current_text = []
                
                # Extract article
                art_num = article_simple.group(1)
                rest = article_simple.group(2)
                
                # Try to split title and text
                title = rest
                text_start = ""
                
                if '—' in rest:
                    parts = rest.split('—', 1)
                    title = parts[0].strip()
                    text_start = parts[1].strip()
                elif '-' in rest:
                    parts = rest.split('-', 1)
                    title = parts[0].strip()
                    text_start = parts[1].strip()
                elif ':' in rest:
                    parts = rest.split(':', 1)
                    title = parts[0].strip()
                    text_start = parts[1].strip()
                
                current_article = {
                    'type': 'article',
                    'number': art_num,
                    'title': title,
                    'text': text_start
                }
                
                if text_start:
                    current_text = [text_start]
                continue
            
            # Add to current article text
            if current_article:
                current_text.append(line)
        
        # Save last article
        if current_article and current_text:
            current_article['text'] = ' '.join(current_text)
            if current_part:
                current_part['articles'].append(current_article)
            else:
                result.append(current_article)
        
        return result
    
    def _extract_it_act(self, lines):
        """Extract IT Act format"""
        print("Extracting: IT Act (Chapters & Sections)")
        
        result = []
        current_chapter = None
        current_section = None
        current_text = []
        
        for line in lines:
            # Check for CHAPTER
            chapter_match = re.match(r'^CHAPTER\s+([IVXLC]+|\d+|[A-Z])\b', line, re.IGNORECASE)
            if chapter_match:
                # Save previous section
                if current_section and current_text:
                    current_section['text'] = ' '.join(current_text)
                    if current_chapter:
                        current_chapter['sections'].append(current_section)
                    else:
                        result.append(current_section)
                    current_text = []
                
                # Create new chapter
                title = line.replace(f"CHAPTER {chapter_match.group(1)}", "").strip(" .-")
                current_chapter = {
                    'type': 'chapter',
                    'number': chapter_match.group(1),
                    'title': title,
                    'sections': []
                }
                result.append(current_chapter)
                current_section = None
                continue
            
            # Check for SECTION with dash separator
            section_match = re.match(r'^(\d+[A-Z]?)\.\s+([^—]+)—(.+)', line)
            if section_match:
                # Save previous section
                if current_section and current_text:
                    current_section['text'] = ' '.join(current_text)
                    if current_chapter:
                        current_chapter['sections'].append(current_section)
                    else:
                        result.append(current_section)
                    current_text = []
                
                # Extract section
                sec_num = section_match.group(1)
                title = section_match.group(2).strip()
                text_start = section_match.group(3).strip()
                
                current_section = {
                    'type': 'section',
                    'number': sec_num,
                    'title': title,
                    'text': text_start
                }
                
                if text_start:
                    current_text = [text_start]
                continue
            
            # Check for SECTION without dash (simple)
            section_simple = re.match(r'^(\d+[A-Z]?)\.\s+(.+)', line)
            if section_simple:
                # Save previous section
                if current_section and current_text:
                    current_section['text'] = ' '.join(current_text)
                    if current_chapter:
                        current_chapter['sections'].append(current_section)
                    else:
                        result.append(current_section)
                    current_text = []
                
                # Extract section
                sec_num = section_simple.group(1)
                rest = section_simple.group(2)
                
                # Try to split title and text
                title = rest
                text_start = ""
                
                if '—' in rest:
                    parts = rest.split('—', 1)
                    title = parts[0].strip()
                    text_start = parts[1].strip()
                elif '-' in rest:
                    parts = rest.split('-', 1)
                    title = parts[0].strip()
                    text_start = parts[1].strip()
                elif ':' in rest:
                    parts = rest.split(':', 1)
                    title = parts[0].strip()
                    text_start = parts[1].strip()
                
                current_section = {
                    'type': 'section',
                    'number': sec_num,
                    'title': title,
                    'text': text_start
                }
                
                if text_start:
                    current_text = [text_start]
                continue
            
            # Add to current section text
            if current_section:
                current_text.append(line)
        
        # Save last section
        if current_section and current_text:
            current_section['text'] = ' '.join(current_text)
            if current_chapter:
                current_chapter['sections'].append(current_section)
            else:
                result.append(current_section)
        
        return result
    
    def _extract_generic(self, lines):
        """Extract generic Act format"""
        print("Extracting: Generic Act")
        
        result = []
        current_section = None
        current_text = []
        
        for line in lines:
            if len(line) < 3 or line.isdigit() or re.match(r'^[_\-\*\.\s]+$', line):
                continue
            
            # Look for numbered sections
            section_match = re.match(r'^(\d+[A-Z]?)\.\s+(.+)', line)
            if section_match:
                # Save previous section
                if current_section and current_text:
                    current_section['text'] = ' '.join(current_text)
                    result.append(current_section)
                    current_text = []
                
                # Extract section
                sec_num = section_match.group(1)
                rest = section_match.group(2)
                
                # Try to split title and text
                title = rest
                text_start = ""
                
                if '—' in rest:
                    parts = rest.split('—', 1)
                    title = parts[0].strip()
                    text_start = parts[1].strip()
                elif '-' in rest:
                    parts = rest.split('-', 1)
                    title = parts[0].strip()
                    text_start = parts[1].strip()
                elif ':' in rest:
                    parts = rest.split(':', 1)
                    title = parts[0].strip()
                    text_start = parts[1].strip()
                
                current_section = {
                    'type': 'section',
                    'number': sec_num,
                    'title': title,
                    'text': text_start
                }
                
                if text_start:
                    current_text = [text_start]
                continue
            
            # Add to current section text
            if current_section:
                current_text.append(line)
        
        # Save last section
        if current_section and current_text:
            current_section['text'] = ' '.join(current_text)
            result.append(current_section)
        
        return result
    
    def save_json(self, data, output_path):
        """Save to JSON file"""
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    def print_stats(self, data):
        """Print statistics"""
        sections = 0
        articles = 0
        chapters = 0
        parts = 0
        
        for item in data:
            if item['type'] == 'section':
                sections += 1
            elif item['type'] == 'article':
                articles += 1
            elif item['type'] == 'chapter':
                chapters += 1
                sections += len(item.get('sections', []))
            elif item['type'] == 'part':
                parts += 1
                articles += len(item.get('articles', []))
        
        print(f"\n=== STATISTICS ===")
        if chapters > 0:
            print(f"Chapters: {chapters}")
        if parts > 0:
            print(f"Parts: {parts}")
        if sections > 0:
            print(f"Sections: {sections}")
        if articles > 0:
            print(f"Articles: {articles}")
        print(f"Total top-level items: {len(data)}")
        print(f"Total all items: {sections + articles}")

def main():
    extractor = LawPDFExtractor()
    
    # Get PDF file
    pdf_file = input("Enter PDF file path: ").strip()
    if not pdf_file:
        pdf_file = "it_act.pdf"
    
    # Extract
    data = extractor.extract_from_pdf(pdf_file)
    
    # Save
    output_file = pdf_file.replace('.pdf', '_output.json')
    extractor.save_json(data, output_file)
    
    # Print statistics
    extractor.print_stats(data)
    
    print(f"\n✓ Saved to: {output_file}")
    
    # Show sample
    if data:
        print("\nFirst 3 items:")
        for i, item in enumerate(data[:3]):
            print(f"\n{i+1}. {item['type'].upper()} {item.get('number', '')}")
            if item.get('title'):
                print(f"   Title: {item['title'][:60]}...")
            if item.get('text'):
                print(f"   Text: {item['text'][:80]}...")
            if 'sections' in item:
                print(f"   Contains {len(item['sections'])} sections")
            if 'articles' in item:
                print(f"   Contains {len(item['articles'])} articles")

if __name__ == "__main__":
    main()