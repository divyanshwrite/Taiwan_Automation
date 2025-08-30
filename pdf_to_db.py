import os
import json
import psycopg2
from psycopg2.extras import RealDictCursor
import PyPDF2
import fitz  # PyMuPDF - better for text extraction
from datetime import datetime
import re
from pathlib import Path

# Database configuration
DB_CONFIG = {
    'host': 'localhost',
    'database': 'quriousri',
    'user': os.getenv('PGUSER', 'fda_user'),
    'password': os.getenv('PGPASSWORD', ''),  # Set your password here or via env
    'port': 5432,
}

# Superuser credentials for granting privileges (if needed)
SUPERUSER = os.getenv('PGSU', 'postgres')
SUPERPASS = os.getenv('PGSUPASS', '')

def grant_privileges():
    """Grant necessary privileges to fda_user"""
    try:
        conn = psycopg2.connect(
            host=DB_CONFIG['host'],
            database=DB_CONFIG['database'],
            user=SUPERUSER,
            password=SUPERPASS,
            port=DB_CONFIG['port']
        )
        conn.autocommit = True
        cur = conn.cursor()
        
        # Grant privileges
        cur.execute(f"GRANT ALL PRIVILEGES ON SCHEMA source TO {DB_CONFIG['user']};")
        cur.execute(f"GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA source TO {DB_CONFIG['user']};")
        cur.execute(f"GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA source TO {DB_CONFIG['user']};")
        
        print("Privileges granted successfully")
        cur.close()
        conn.close()
    except Exception as e:
        print(f"Error granting privileges: {e}")

def create_table_if_not_exists():
    """Create the medical_guidelines table if it doesn't exist"""
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        
        # Create schema if not exists
        cur.execute("CREATE SCHEMA IF NOT EXISTS source;")
        
        # Create table if not exists
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS source.medical_guidelines (
            id SERIAL PRIMARY KEY,
            title TEXT,
            summary TEXT,
            issue_date DATE,
            products TEXT,
            link_guidance TEXT,
            link_file TEXT,
            country TEXT DEFAULT 'Taiwan',
            agency TEXT DEFAULT 'FDA',
            all_text TEXT,
            json_data JSONB,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        cur.execute(create_table_sql)
        conn.commit()
        
        print("Table created or verified successfully")
        cur.close()
        conn.close()
    except Exception as e:
        print(f"Error creating table: {e}")

def clean_existing_taiwan_records():
    """Delete all existing Taiwan FDA records"""
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        
        # Delete Taiwan FDA records
        cur.execute("DELETE FROM source.medical_guidelines WHERE country = 'Taiwan' AND agency = 'FDA';")
        deleted_count = cur.rowcount
        conn.commit()
        
        print(f"🗑️  Deleted {deleted_count} existing Taiwan FDA records")
        cur.close()
        conn.close()
        return deleted_count
        
    except Exception as e:
        print(f"Error deleting existing records: {e}")
        return 0

def extract_text_from_pdf(pdf_path):
    """Extract text from PDF using multiple methods with enhanced error handling"""
    text_content = ""
    
    # Method 1: Try PyMuPDF first (better quality)
    try:
        doc = fitz.open(pdf_path)
        for page_num in range(doc.page_count):
            page = doc[page_num]
            text = page.get_text()
            if text.strip():  # Only add non-empty text
                text_content += f"\n--- Page {page_num + 1} ---\n{text}"
        doc.close()
        
        if text_content.strip():
            return clean_extracted_text(text_content.strip())
            
    except Exception as e:
        print(f"    PyMuPDF failed for {os.path.basename(pdf_path)}: {str(e)[:100]}...")
    
    # Method 2: Fallback to PyPDF2
    try:
        with open(pdf_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            text_content = ""
            for page_num, page in enumerate(reader.pages):
                text = page.extract_text()
                if text.strip():
                    text_content += f"\n--- Page {page_num + 1} ---\n{text}"
                    
        if text_content.strip():
            return clean_extracted_text(text_content.strip())
            
    except Exception as e:
        print(f"    PyPDF2 also failed for {os.path.basename(pdf_path)}: {str(e)[:100]}...")
    
    # Method 3: Try alternative PyMuPDF approach (text extraction with different method)
    try:
        doc = fitz.open(pdf_path)
        text_content = ""
        for page_num in range(doc.page_count):
            page = doc[page_num]
            # Try different extraction methods
            text_blocks = page.get_text("blocks")
            for block in text_blocks:
                if isinstance(block, tuple) and len(block) >= 5:
                    text = block[4]
                    if text.strip():
                        text_content += text + " "
        doc.close()
        
        if text_content.strip():
            return clean_extracted_text(text_content.strip())
            
    except Exception as e:
        print(f"    Alternative PyMuPDF failed for {os.path.basename(pdf_path)}: {str(e)[:100]}...")
    
    # If all methods fail, return empty string
    return ""
    return ""

def clean_extracted_text(text):
    """Clean extracted text to remove navigation and boilerplate content"""
    if not text:
        return ""
    
    # Remove common website navigation elements
    navigation_patterns = [
        r'Go To Content.*?:::',
        r'Security Policy.*?Privacy Policy.*?:::',
        r'Home.*?Sitemap.*?Contact us.*?Bilingual Glossary.*?中文版',
        r'Keyword\s+Go\s+Hot：.*?:::',
        r'Food\s+Drugs\s+Controlled\s+Drugs\s+Medical\s+Devices\s+Cosmetics.*?Others',
        r'::: you are in：.*?Medical Devices',
        r'Guidance, Law &\s*Regulations',
        r'ADD : No\.109.*?Taiwan \(R\.O\.C\.\).*?MAP',
        r'TEL : 886-2-2787-8000',
        r'Copyright \d{4},Taiwan FDA\..*?recommended\.',
        r'Food\s+Drugs\s+Controlled Drugs\s+Medical Devices\s+Cosmetics\s+About Taiwan FDA',
        r'Print Time：.*?\d{4}/\d{1,2}/\d{1,2}',
        r'https://law\.moj\.gov\.tw.*?print.*?',
        r'Web site：Laws & Regulations Database.*?'
    ]
    
    cleaned_text = text
    for pattern in navigation_patterns:
        cleaned_text = re.sub(pattern, '', cleaned_text, flags=re.IGNORECASE | re.DOTALL)
    
    # Remove excessive whitespace and normalize
    cleaned_text = re.sub(r'\n\s*\n\s*\n+', '\n\n', cleaned_text)
    cleaned_text = re.sub(r'[ \t]+', ' ', cleaned_text)
    cleaned_text = cleaned_text.strip()
    
    return cleaned_text

def prioritize_pdf_files(pdf_files):
    """Prioritize PDF files by content quality - avoid print_view.pdf if better options exist"""
    if not pdf_files:
        return []
    
    # Separate files by type
    regulation_pdfs = []
    print_view_pdfs = []
    other_pdfs = []
    
    for pdf_file in pdf_files:
        filename_lower = pdf_file.lower()
        if 'print_view' in filename_lower:
            print_view_pdfs.append(pdf_file)
        elif any(keyword in filename_lower for keyword in ['regulation', 'act', 'rule', 'guideline', 'standard']):
            regulation_pdfs.append(pdf_file)
        else:
            other_pdfs.append(pdf_file)
    
    # Prioritize: regulation PDFs first, then others, then print_view as fallback
    prioritized_files = regulation_pdfs + other_pdfs + print_view_pdfs
    
    return prioritized_files

def extract_date_from_text(text):
    """Extract date from text content"""
    # Common date patterns
    date_patterns = [
        r'\b(\d{4}[-/]\d{1,2}[-/]\d{1,2})\b',  # YYYY-MM-DD or YYYY/MM/DD
        r'\b(\d{1,2}[-/]\d{1,2}[-/]\d{4})\b',  # MM-DD-YYYY or MM/DD/YYYY
        r'\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}\b',
        r'\b\d{1,2}\s+(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}\b'
    ]
    
    for pattern in date_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        if matches:
            return matches[0] if isinstance(matches[0], str) else ' '.join(matches[0])
    
    return None

def process_regulation_folder(folder_path, product_type):
    """Process a single regulation folder and extract all data comprehensively"""
    regulation_name = os.path.basename(folder_path)
    print(f"📁 Processing: {regulation_name}")
    
    # Read info.txt for basic metadata
    info_path = os.path.join(folder_path, "info.txt")
    title = regulation_name  # Default to folder name
    date_from_info = ""
    
    if os.path.exists(info_path):
        try:
            with open(info_path, 'r', encoding='utf-8') as f:
                content = f.read()
                lines = content.strip().split('\n')
                for line in lines:
                    if line.startswith('Title:'):
                        extracted_title = line.replace('Title:', '').strip()
                        if extracted_title and len(extracted_title) > 3:  # Use if meaningful
                            title = extracted_title
                    elif line.startswith('Date:'):
                        date_from_info = line.replace('Date:', '').strip()
        except Exception as e:
            print(f"    Warning: Could not read info.txt: {e}")
    
    # Extract text from ALL PDFs in the folder with prioritization
    all_combined_text = ""
    pdf_files_processed = []
    pdf_file_details = []
    
    # Get all PDF files and prioritize them
    pdf_files = [f for f in os.listdir(folder_path) if f.endswith('.pdf')]
    prioritized_pdfs = prioritize_pdf_files(pdf_files)
    
    if not pdf_files:
        print(f"    ⚠️  No PDF files found in {regulation_name}")
        
    for pdf_file in prioritized_pdfs:  # Use prioritized order
        pdf_path = os.path.join(folder_path, pdf_file)
        print(f"    📄 Extracting: {pdf_file}")
        
        try:
            file_size = os.path.getsize(pdf_path)
            extracted_text = extract_text_from_pdf(pdf_path)
            
            if extracted_text and len(extracted_text.strip()) > 10:  # Much lower threshold - accept any meaningful content
                # Determine if this is the main content or supplementary
                is_main_content = not pdf_file.lower().startswith('print_view')
                
                # Add section header for all content
                section_header = f"\n\n{'='*80}\n"
                section_header += f"{'MAIN REGULATION' if is_main_content else 'SUPPLEMENTARY'}: {pdf_file}\n"
                section_header += f"{'='*80}\n"
                
                # Always append to combine all texts properly
                all_combined_text += section_header + extracted_text
                
                pdf_files_processed.append(pdf_file)
                pdf_file_details.append({
                    "filename": pdf_file,
                    "size_bytes": file_size,
                    "text_length": len(extracted_text),
                    "extraction_success": True,
                    "content_type": "main" if is_main_content else "supplementary"
                })
                print(f"      ✅ Success: {len(extracted_text)} characters extracted")
            else:
                # Even if extraction failed, add a placeholder to show the file exists
                if extracted_text and len(extracted_text.strip()) > 0:
                    # Add even minimal content with clear indication of limited extraction
                    section_header = f"\n\n{'='*80}\n"
                    section_header += f"LIMITED EXTRACTION: {pdf_file}\n"
                    section_header += f"{'='*80}\n"
                    all_combined_text += section_header + f"[Limited text extraction - {len(extracted_text)} characters available]\n" + extracted_text
                    
                pdf_file_details.append({
                    "filename": pdf_file,
                    "size_bytes": file_size,
                    "text_length": len(extracted_text) if extracted_text else 0,
                    "extraction_success": False,
                    "reason": "insufficient_content"
                })
                print(f"      ⚠️  Limited content: ({len(extracted_text) if extracted_text else 0} chars)")
                
        except Exception as e:
            print(f"      ❌ Error processing {pdf_file}: {e}")
            pdf_file_details.append({
                "filename": pdf_file,
                "size_bytes": 0,
                "text_length": 0,
                "extraction_success": False,
                "error": str(e)
            })
    
    # Clean up the combined text
    all_combined_text = all_combined_text.strip()
    
    # Generate enhanced summary from cleaned content
    summary = ""
    if all_combined_text:
        # Extract the most meaningful content for summary
        clean_text = re.sub(r'=+.*?=+', '', all_combined_text)  # Remove file headers
        clean_text = re.sub(r'--- Page \d+ ---', '', clean_text)  # Remove page markers
        clean_text = re.sub(r'\s+', ' ', clean_text).strip()
        
        # Take first meaningful sentences
        sentences = clean_text.split('.')
        summary_parts = []
        char_count = 0
        
        for sentence in sentences:
            sentence = sentence.strip()
            if sentence and len(sentence) > 20:  # Only meaningful sentences
                if char_count + len(sentence) < 800:  # Keep summary reasonable
                    summary_parts.append(sentence)
                    char_count += len(sentence)
                else:
                    break
        
        summary = '. '.join(summary_parts)
        if summary and not summary.endswith('.'):
            summary += '.'
        
        if len(summary) > 1000:
            summary = summary[:1000] + "..."
    
    if not summary:
        summary = f"Taiwan FDA regulation: {regulation_name}"
    
    # Enhanced date extraction
    extracted_date = date_from_info
    if not extracted_date and all_combined_text:
        extracted_date = extract_date_from_text(all_combined_text)
    
    # Create comprehensive JSON data
    json_data = {
        "regulation_folder": regulation_name,
        "total_pdfs": len(pdf_files),
        "successful_extractions": len(pdf_files_processed),
        "pdf_files": pdf_file_details,
        "folder_path": folder_path,
        "total_text_length": len(all_combined_text),
        "date_from_info": date_from_info,
        "date_extracted": extracted_date,
        "processing_timestamp": datetime.now().isoformat(),
        "product_category": product_type
    }
    
    # Generate more specific link_guidance (could be enhanced with actual URLs if available)
    link_guidance = f"https://www.fda.gov.tw/ENG/law.aspx?cid={'5060' if product_type == 'Drugs' else '5063'}"
    
    print(f"    📊 Summary: {len(all_combined_text)} total characters from {len(pdf_files_processed)}/{len(pdf_files)} PDFs")
    
    return {
        'title': title,
        'summary': summary,
        'issue_date': extracted_date if extracted_date else None,
        'products': product_type,
        'link_guidance': link_guidance,
        'link_file': '',  # Could be populated with download links
        'country': 'Taiwan',
        'agency': 'FDA',
        'all_text': all_combined_text,
        'json_data': json_data
    }

def insert_to_database(data):
    """Insert data into the database with enhanced error handling"""
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        
        insert_sql = """
        INSERT INTO source.medical_guidelines 
        (title, summary, issue_date, products, link_guidance, link_file, country, agency, all_text, json_data)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        # Enhanced date parsing
        issue_date = None
        if data['issue_date']:
            try:
                date_str = str(data['issue_date']).strip()
                # Try multiple date formats
                date_formats = [
                    '%Y-%m-%d', '%Y/%m/%d', '%m-%d-%Y', '%m/%d/%Y', 
                    '%d-%m-%Y', '%d/%m/%Y', '%B %d, %Y', '%d %B %Y',
                    '%Y年%m月%d日'  # Chinese date format
                ]
                
                for fmt in date_formats:
                    try:
                        issue_date = datetime.strptime(date_str, fmt).date()
                        break
                    except ValueError:
                        continue
                        
                # If standard parsing fails, try extracting year
                if not issue_date:
                    year_match = re.search(r'\b(20\d{2}|19\d{2})\b', date_str)
                    if year_match:
                        try:
                            year = int(year_match.group(1))
                            issue_date = datetime(year, 1, 1).date()  # Default to Jan 1st
                        except:
                            pass
                            
            except Exception as date_error:
                print(f"      ⚠️  Date parsing failed: {date_error}")
        
        cur.execute(insert_sql, (
            data['title'][:1000] if data['title'] else '',  # Limit title length
            data['summary'][:2000] if data['summary'] else '',  # Limit summary length
            issue_date,
            data['products'],
            data['link_guidance'],
            data['link_file'],
            data['country'],
            data['agency'],
            data['all_text'],  # Full text content
            json.dumps(data['json_data'], ensure_ascii=False)
        ))
        
        conn.commit()
        text_length = len(data['all_text']) if data['all_text'] else 0
        print(f"      ✅ Inserted: {data['title'][:50]}... ({text_length} chars)")
        cur.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"      ❌ Database insertion failed: {str(e)[:200]}...")
        return False

def main():
    """Main function"""
    print("🚀 Starting Comprehensive PDF to Database Processing...")
    
    # Check if required packages are installed
    try:
        import PyPDF2
        import fitz
        import psycopg2
    except ImportError as e:
        print(f"❌ Missing required package: {e}")
        print("Please install required packages:")
        print("pip install PyPDF2 PyMuPDF psycopg2-binary")
        return
    
    # Setup database
    print("📋 Setting up database...")
    if SUPERUSER and SUPERPASS:
        grant_privileges()
    create_table_if_not_exists()
    
    # Clean existing Taiwan records
    print("🗑️  Cleaning existing Taiwan FDA records...")
    deleted_count = clean_existing_taiwan_records()
    
    # Process all folders with comprehensive extraction
    print("📁 Processing regulation folders with full text extraction...")
    
    total_processed = 0
    total_success = 0
    
    # Process Drugs folder
    drugs_path = os.path.join(os.path.dirname(__file__), "Drugs")
    if os.path.exists(drugs_path):
        print(f"\n🏥 === Processing Drugs Regulations ===")
        for folder in sorted(os.listdir(drugs_path)):
            folder_path = os.path.join(drugs_path, folder)
            if os.path.isdir(folder_path):
                total_processed += 1
                data = process_regulation_folder(folder_path, "Drugs")
                if insert_to_database(data):
                    total_success += 1
    
    # Process Medical Devices folder
    devices_path = os.path.join(os.path.dirname(__file__), "Medical Devices")
    if os.path.exists(devices_path):
        print(f"\n🔬 === Processing Medical Devices Regulations ===")
        for folder in sorted(os.listdir(devices_path)):
            folder_path = os.path.join(devices_path, folder)
            if os.path.isdir(folder_path):
                total_processed += 1
                data = process_regulation_folder(folder_path, "Medical Device")
                if insert_to_database(data):
                    total_success += 1
    
    print(f"\n✅ Processing completed!")
    print(f"📊 Statistics:")
    print(f"   • Total folders processed: {total_processed}")
    print(f"   • Successfully inserted: {total_success}")
    print(f"   • Failed insertions: {total_processed - total_success}")
    print(f"   • Previous records deleted: {deleted_count}")
    
    # Show final database summary
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        
        # Total count
        cur.execute("SELECT COUNT(*) FROM source.medical_guidelines;")
        total_count = cur.fetchone()[0]
        
        # Taiwan FDA count
        cur.execute("SELECT COUNT(*) FROM source.medical_guidelines WHERE country = 'Taiwan' AND agency = 'FDA';")
        taiwan_count = cur.fetchone()[0]
        
        # Count with text
        cur.execute("SELECT COUNT(*) FROM source.medical_guidelines WHERE country = 'Taiwan' AND agency = 'FDA' AND LENGTH(all_text) > 100;")
        with_text_count = cur.fetchone()[0]
        
        print(f"\n� Final Database Status:")
        print(f"   • Total records in database: {total_count}")
        print(f"   • Taiwan FDA records: {taiwan_count}")
        print(f"   • Taiwan FDA records with extracted text: {with_text_count}")
        
        cur.close()
        conn.close()
    except Exception as e:
        print(f"Error getting final statistics: {e}")

if __name__ == "__main__":
    main()
