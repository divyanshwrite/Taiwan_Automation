# Taiwan FDA Automation System

## 🎯 Overview

A comprehensive automation system for Taiwan FDA regulatory compliance that scrapes, processes, and stores Taiwan FDA regulations with advanced multi-PDF text extraction and PostgreSQL database integration.

## 🚀 Key Features

✅ **Automated Taiwan FDA Scraping**: Complete regulation extraction from Taiwan FDA website  
✅ **Multi-PDF Processing**: Combines multiple PDFs per regulation into unified text  
✅ **Advanced Text Extraction**: PyMuPDF + PyPDF2 with fallback mechanisms  
✅ **PostgreSQL Integration**: Structured database storage with metadata  
✅ **Robust Error Handling**: Comprehensive logging and error recovery  
✅ **Production Ready**: 42 regulations processed with 832K+ characters extracted  

## 🗃️ Database Schema

**Table**: `medical_guidelines`
- `id` - Unique identifier
- `title` - Regulation title
- `link_guidance` - Original Taiwan FDA URL  
- `summary` - Brief regulation summary
- `all_text` - Combined text from all PDFs
- `products` - Category (Drugs/Medical Devices)
- `json_data` - Additional metadata

## 📋 Quick Start

1. **Setup Environment**
```bash
python -m venv .venv
source .venv/bin/activate  # On macOS/Linux
pip install -r requirements.txt
playwright install chromium
```

2. **Configure Database**
```python
# Update database connection in pdf_to_db.py
conn = psycopg2.connect(
    host="your_host",
    database="your_database", 
    user="your_user",
    password="your_password"
)
```

3. **Run Scraper**
```bash
python test_fda_titles.py  # Scrapes Taiwan FDA regulations
```

4. **Process PDFs to Database**
```bash
python pdf_to_db.py  # Extracts text and stores in database
```

5. **Verify Results**
```bash
python db_check.py  # Check database status
```

## 🛠️ Core Scripts

- `test_fda_titles.py` - Main Taiwan FDA scraper
- `pdf_to_db.py` - PDF text extraction and database insertion  
- `db_check.py` - Database verification and statistics
- `show_records.py` - View stored records
- `system_verification.py` - Complete system health check

## 📊 Performance

- **42 Regulations** processed successfully
- **832K+ characters** extracted and stored
- **Multi-PDF combination** for comprehensive content
- **100% database coverage** achieved

## 🔧 Architecture

The system uses Playwright for web scraping, handles JavaScript-rendered content, implements intelligent pagination, and processes multiple PDF formats with advanced text extraction algorithms.

## 📝 License

MIT License - Feel free to use and modify for your regulatory compliance needs.

## 🚀 System Capabilities

✅ **Multi-Topic Automated Scraping**: Drugs and Medical Devices regulations  
✅ **JavaScript-Rendered Content**: Playwright-based navigation for dynamic content  
✅ **Intelligent Pagination**: Automatic multi-page processing  
✅ **PDF Generation & Download**: Print views and document downloads  
✅ **Organized File Structure**: Categorized folder organization  
✅ **Advanced Text Extraction**: PyMuPDF + PyPDF2 with content cleaning  
✅ **PostgreSQL Integration**: Complete database storage and management  
✅ **Content Quality Control**: Navigation text filtering and content prioritization  
✅ **Comprehensive Error Handling**: Robust processing with detailed logging  
✅ **Progress Monitoring**: Real-time statistics and status reporting  

## 📁 System Structure

```
Taiwan/
├── test_fda_titles.py          # Main scraper (multi-topic automation)
├── pdf_to_db.py               # PDF text extraction + database insertion
├── db_check.py                # Database diagnostics and verification
├── show_records.py            # Record viewing and validation
├── system_verification.py     # Complete system status check
├── Drugs/                     # 28 drug regulation folders
│   ├── [Regulation Name]/
│   │   ├── *.pdf             # Regulation documents
│   │   ├── print_view.pdf    # Website print view
│   │   └── info.txt          # Metadata
├── Medical Devices/           # 14 medical device regulation folders
│   └── [Similar structure]
└── .venv/                     # Python virtual environment
```

## 🗃️ Database Schema

**Table**: `source.medical_guidelines`

| Column | Type | Description |
|--------|------|-------------|
| id | SERIAL PRIMARY KEY | Unique identifier |
| title | TEXT | Regulation title |
| link_guidance | TEXT | Original Taiwan FDA URL |
| summary | TEXT | Brief regulation summary |
| all_text | TEXT | Full extracted text content |
| products | TEXT | Product category (Drugs/Medical Device) |
| country | TEXT | Country (Taiwan) |
| agency | TEXT | Regulatory agency (FDA) |
| issue_date | DATE | Regulation issue date |
| json_data | JSONB | Additional metadata and processing info |
| created_at | TIMESTAMP | Record creation timestamp |
| updated_at | TIMESTAMP | Last update timestamp |
| vector_content | VECTOR | Text embeddings for semantic search |

## 🛠️ Installation & Setup

### Prerequisites
- Python 3.13+
- PostgreSQL database
- Taiwan FDA website access

### 1. Environment Setup
```bash
cd /Users/divyanshsingh/Desktop/Country/Focus/Taiwan
python -m venv .venv
source .venv/bin/activate  # On macOS/Linux
```

### 2. Install Dependencies
```bash
pip install playwright beautifulsoup4 requests psycopg2-binary PyMuPDF PyPDF2 lxml
playwright install  # Install browser dependencies
```

### 3. Database Configuration
Update database credentials in scripts:
```python
conn = psycopg2.connect(
    host='localhost',
    database='your_database',
    user='your_username',
    password='your_password'
)
```

## 🚀 Usage Guide

### Complete Workflow (Full System Run)

1. **Scrape Taiwan FDA Regulations**:
   ```bash
   python test_fda_titles.py
   ```
   - Scrapes both Drugs and Medical Devices
   - Downloads PDFs and generates print views
   - Creates organized folder structure
   - Processes multiple pages automatically

2. **Extract Text and Populate Database**:
   ```bash
   python pdf_to_db.py
   ```
   - Extracts text from all PDFs
   - Cleans and filters content
   - Inserts records into PostgreSQL
   - Updates existing records

3. **Verify System Status**:
   ```bash
   python system_verification.py
   ```

4. **Check Database Records**:
   ```bash
   python show_records.py
   ```

### Individual Operations

- **Database Diagnostics**: `python db_check.py`
- **Content Quality Testing**: `python test_extraction.py`
- **Content Quality Check**: `python check_content.py`

## 📊 Current System Status

**Database Records**: 42 Taiwan FDA regulations successfully processed  
**Content Categories**: 
- 28 Drug regulations
- 14 Medical Device regulations

**Text Extraction Quality**:
- Large documents: 260,000+ characters (OTC Guidelines)
- Average content: Substantial regulation text
- Content filtering: Website navigation removed
- Source prioritization: Regulation PDFs over print views

## 🔧 Key Features

### Intelligent Content Processing
- **PDF Prioritization**: Main regulation PDFs preferred over print views
- **Content Cleaning**: Removes website navigation and boilerplate text
- **Multi-format Support**: Handles various PDF types and formats
- **Fallback Extraction**: PyPDF2 backup when PyMuPDF fails

### Robust Error Handling
- **Connection Timeouts**: Graceful handling of network issues
- **PDF Processing Errors**: Multiple extraction methods
- **Database Conflicts**: Automatic record replacement
- **Missing Files**: Comprehensive error logging

### Progress Monitoring
- **Real-time Statistics**: Processing counts and success rates
- **Content Metrics**: Character counts and quality indicators
- **Processing Timeline**: Detailed progress reporting
- **Error Tracking**: Failed operations logging

## 🎯 Production Features

### Scalability
- **Batch Processing**: Handles large regulation sets efficiently
- **Memory Management**: Optimized for large PDF processing
- **Database Optimization**: Efficient insertion and updates
- **Resource Cleanup**: Proper connection and file handling

### Data Quality
- **Content Validation**: Minimum character thresholds
- **Duplicate Prevention**: Automatic record replacement
- **Metadata Preservation**: Complete regulation information
- **Text Normalization**: Consistent formatting and encoding

### Monitoring & Maintenance
- **System Verification**: Complete health check capabilities
- **Database Diagnostics**: Record counting and validation
- **Content Sampling**: Quality verification tools
- **Error Reporting**: Detailed failure analysis

## 🔍 Troubleshooting

### Common Issues

1. **Database Connection Errors**:
   - Verify PostgreSQL is running
   - Check credentials in scripts
   - Ensure database exists

2. **PDF Extraction Failures**:
   - Check file permissions
   - Verify PDF file integrity
   - Review extraction logs

3. **Scraping Issues**:
   - Verify Taiwan FDA website accessibility
   - Check internet connection
   - Review Playwright browser installation

### Performance Optimization

- **Large PDFs**: Automatic text truncation for memory management
- **Database Bulk Operations**: Efficient record insertion
- **Content Caching**: Avoid re-processing existing files
- **Progress Reporting**: Real-time processing feedback

## 📈 Future Enhancements

- **Scheduled Updates**: Automatic periodic scraping
- **API Integration**: REST API for record access
- **Search Functionality**: Full-text search capabilities
- **Export Features**: Multiple output formats
- **Notification System**: Processing completion alerts

## 🎉 System Validation

✅ **Complete scraping automation** for Taiwan FDA regulations  
✅ **Production-grade database integration** with PostgreSQL  
✅ **High-quality text extraction** with content filtering  
✅ **Comprehensive error handling** and recovery  
✅ **Real-time monitoring** and progress tracking  
✅ **Scalable architecture** for future expansion  

---

**Status**: 🚀 **PRODUCTION READY**  
**Last Updated**: August 30, 2025  
**Total Records**: 42 Taiwan FDA regulations processed  
**Content Quality**: ✅ Verified high-quality regulation text extraction
