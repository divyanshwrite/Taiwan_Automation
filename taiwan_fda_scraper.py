"""
Taiwan FDA Regulatory Law Scraper
Scrapes law tables, downloads PDFs/DOCs, stores in PostgreSQL, extracts PDF text.
"""
import os
import re
import time
import hashlib
import logging
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from pathlib import Path
import psycopg2
import pdfplumber
from playwright.sync_api import sync_playwright
import json
from datetime import datetime

# --- Config ---
BASE_URLS = [
    "https://www.fda.gov.tw/ENG/law.aspx?cid=5060&cr=363179399",
    "https://www.fda.gov.tw/ENG/law.aspx?cid=5063&cr=1339798551&p=1"
]
DATA_DIR = "downloads"
DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "database": "quriousri",
    "user": "fda_user",
    "password": os.getenv("PGPASSWORD"),
}
SCHEMA = "source"
TABLE = "medical_guidelines"
MAX_RETRIES = 5
BACKOFF_FACTOR = 2

# --- Logging ---
logging.basicConfig(
    filename="taiwan_fda_scraper.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)

# --- Helpers ---
def retry_request(url, method="get", **kwargs):
    for attempt in range(1, MAX_RETRIES+1):
        try:
            resp = requests.request(method, url, timeout=20, **kwargs)
            resp.raise_for_status()
            return resp
        except Exception as e:
            logging.error(f"Request failed ({url}): {e}")
            if attempt == MAX_RETRIES:
                raise
            time.sleep(BACKOFF_FACTOR ** attempt)

# --- DB ---
def get_db_conn():
    return psycopg2.connect(**DB_CONFIG)

def insert_record(data):
    with get_db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(f"""
                INSERT INTO {SCHEMA}.{TABLE} 
                (title, date, detail_page_url, print_pdf_path, file_paths, link_urls, pdf_text, created_at, updated_at)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                RETURNING id;
            """, (
                data['title'], data['date'], data['detail_page_url'], data['print_pdf_path'],
                data['file_paths'], data['link_urls'], data['pdf_text'],
                datetime.now(), datetime.now()
            ))
            conn.commit()
            return cur.fetchone()[0]

# --- Scraper ---
def md5_file(path):
    hash_md5 = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()

def extract_pdf_text(pdf_path):
    try:
        with pdfplumber.open(pdf_path) as pdf:
            return "\n".join(page.extract_text() or "" for page in pdf.pages)
    except Exception as e:
        logging.error(f"PDF text extraction failed: {pdf_path}: {e}")
        return ""

def get_table_rows(soup):
    # Find the main data table by looking for headers: No., Title, Date
    tables = soup.find_all("table")
    for table in tables:
        headers = [th.text.strip().lower() for th in table.find_all("th")]
        if any("no" in h for h in headers) and any("title" in h for h in headers) and any("date" in h for h in headers):
            rows = table.find_all("tr")
            # Skip header row(s)
            data_rows = []
            for row in rows:
                if row.find("th"):
                    continue
                if len(row.find_all("td")) >= 3:
                    data_rows.append(row)
            return data_rows
    return []

def get_pagination_urls(soup, base_url):
    pages = [base_url]
    pag_div = soup.find("div", class_=re.compile("pagination"))
    if pag_div:
        for a in pag_div.find_all("a", href=True):
            url = urljoin(base_url, a['href'])
            if url not in pages:
                pages.append(url)
    return pages

def download_file(url, dest_folder):
    local_filename = url.split("/")[-1]
    local_path = os.path.join(dest_folder, local_filename)
    if os.path.exists(local_path):
        return local_path
    resp = retry_request(url)
    with open(local_path, "wb") as f:
        f.write(resp.content)
    return local_path

def process_detail_page(detail_url, title_folder):
    print_pdf_path = None
    file_paths = []
    link_urls = []
    print(f"[Detail] Visiting: {detail_url}")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(detail_url, timeout=60000)
        print(f"[Detail] Loaded page: {detail_url}")
        # Try to find print button by icon, text, or JS event
        print_btn = None
        for selector in [
            'a[title*="print" i]',
            'a:has(svg)',
            'a:has(img[alt*="print" i])',
            'a:has(.fa-print)',
            'button:has-text("Print")',
        ]:
            try:
                print_btn = page.query_selector(selector)
                if print_btn:
                    print(f"[Detail] Found print button with selector: {selector}")
                    break
            except Exception:
                continue
        if print_btn:
            print_btn.click()
            page.wait_for_timeout(2000)
            pdf_path = os.path.join(title_folder, "print_page.pdf")
            page.pdf(path=pdf_path)
            print_pdf_path = pdf_path
            print(f"[Detail] Saved print PDF: {pdf_path}")
        else:
            print(f"[Detail] Print button not found for {detail_url}")
        # Download attached files (PDF/DOC)
        anchors = page.query_selector_all('a[href]')
        for a in anchors:
            href = a.get_attribute('href')
            if href and re.search(r"\.pdf$|\.doc$", href, re.I):
                file_url = urljoin(detail_url, href)
                file_path = download_file(file_url, title_folder)
                file_paths.append(file_path)
                print(f"[Detail] Downloaded file: {file_path}")
            elif href and href.startswith("http"):
                link_urls.append(href)
        # Save metadata
        with open(os.path.join(title_folder, "metadata.json"), "w") as f:
            json.dump({"links": link_urls}, f)
        browser.close()
    return print_pdf_path, file_paths, link_urls

def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    stats = {"downloaded": 0, "skipped": 0, "errors": 0}
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for base_url in BASE_URLS:
            print(f"[Main] Base URL: {base_url}")
            page = browser.new_page()
            page.goto(base_url, timeout=60000)
            try:
                page.wait_for_selector('ul.newsList', timeout=90000)
                print('[Main] Found selector: ul.newsList')
            except Exception as e:
                print('[Main] ul.newsList not found on base page, printing HTML snippet:')
                print(page.content()[:5000])
            html = page.content()
            soup = BeautifulSoup(html, "html.parser")
            page_urls = get_pagination_urls(soup, base_url)
            print(f"[Main] Found {len(page_urls)} pagination pages.")
            for page_url in page_urls:
                print(f"[Main] Processing page: {page_url}")
                try:
                    page.goto(page_url, timeout=60000)
                    try:
                        page.wait_for_selector('ul.newsList', timeout=90000)
                        print(f'[Main] Found selector: ul.newsList on {page_url}')
                    except Exception as e:
                        print(f'[Main] ul.newsList not found on {page_url}, printing HTML snippet:')
                        print(page.content()[:5000])
                        continue
                    items = page.query_selector_all('ul.newsList > li')
                    print(f"[Main] Found {len(items)} entries on page.")
                    for idx in range(len(items)):
                        item = page.query_selector_all('ul.newsList > li')[idx]
                        no_elem = item.query_selector('.NL-no')
                        title_elem = item.query_selector('.NL-title a')
                        date_elem = item.query_selector('.NL-date')
                        if not (no_elem and title_elem and date_elem):
                            continue
                        no = no_elem.inner_text().strip()
                        title = title_elem.inner_text().strip()
                        date = date_elem.inner_text().strip()
                        print(f"[Main] Clicking entry: No={no}, Title={title}, Date={date}")
                        title_elem.click()
                        page.wait_for_load_state('networkidle')
                        detail_url = page.url
                        print(f"[Main] On detail page: {detail_url}")
                        title_folder = os.path.join(DATA_DIR, re.sub(r"[^\w\-]+", "_", title))
                        os.makedirs(title_folder, exist_ok=True)
                        md5_path = os.path.join(title_folder, "print_page.pdf")
                        if os.path.exists(md5_path):
                            stats["skipped"] += 1
                            print(f"[Main] Skipped (already exists): {title}")
                            page.go_back()
                            page.wait_for_selector('ul.newsList', timeout=90000)
                            continue
                        print_pdf_path, file_paths, link_urls = process_detail_page(detail_url, title_folder)
                        print(f"[Main] Downloaded files: {file_paths}, Print PDF: {print_pdf_path}")
                        pdf_text = extract_pdf_text(print_pdf_path) if print_pdf_path else ""
                        record = {
                            "title": title,
                            "date": date,
                            "detail_page_url": detail_url,
                            "print_pdf_path": print_pdf_path,
                            "file_paths": file_paths,
                            "link_urls": link_urls,
                            "pdf_text": pdf_text
                        }
                        insert_record(record)
                        stats["downloaded"] += 1
                        page.go_back()
                        page.wait_for_selector('ul.newsList', timeout=90000)
                except Exception as e:
                    print(f"[Main] Error processing page {page_url}: {e}")
                    logging.error(f"Error processing page {page_url}: {e}")
                    stats["errors"] += 1
        browser.close()
    print(f"Done. Downloaded: {stats['downloaded']}, Skipped: {stats['skipped']}, Errors: {stats['errors']}")
    os.makedirs(DATA_DIR, exist_ok=True)
    stats = {"downloaded": 0, "skipped": 0, "errors": 0}
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for base_url in BASE_URLS:
            print(f"[Main] Base URL: {base_url}")
            page = browser.new_page()
            page.goto(base_url, timeout=60000)
            found_list = False
            found_list = False
            found_list = False
            try:
                page.wait_for_selector('ul.newsList', timeout=90000)
                found_list = True
                print('[Main] Found selector: ul.newsList')
            except Exception as e:
                print('[Main] ul.newsList not found on base page, printing HTML snippet:')
                print(page.content()[:5000])
            html = page.content()
            soup = BeautifulSoup(html, "html.parser")
            page_urls = get_pagination_urls(soup, base_url)
            print(f"[Main] Found {len(page_urls)} pagination pages.")
            for page_url in page_urls:
                print(f"[Main] Processing page: {page_url}")
                try:
                    page.goto(page_url, timeout=60000)
                    try:
                        page.wait_for_selector('ul.newsList', timeout=90000)
                        print(f'[Main] Found selector: ul.newsList on {page_url}')
                    except Exception as e:
                        print(f'[Main] ul.newsList not found on {page_url}, printing HTML snippet:')
                        print(page.content()[:5000])
                        continue
                    items = page.query_selector_all('ul.newsList > li')
                    print(f"[Main] Found {len(items)} entries on page.")
                    for item in items:
                        no_elem = item.query_selector('.NL-no')
                        title_elem = item.query_selector('.NL-title a')
                        date_elem = item.query_selector('.NL-date')
                        if not (no_elem and title_elem and date_elem):
                            continue
                        no = no_elem.inner_text().strip()
                        title = title_elem.inner_text().strip()
                        date = date_elem.inner_text().strip()
                        detail_url = urljoin(page_url, title_elem.get_attribute('href'))
                        title_folder = os.path.join(DATA_DIR, re.sub(r"[^\w\-]+", "_", title))
                        os.makedirs(title_folder, exist_ok=True)
                        # Skip if already downloaded (MD5)
                        md5_path = os.path.join(title_folder, "print_page.pdf")
                        if os.path.exists(md5_path):
                            stats["skipped"] += 1
                            print(f"[Main] Skipped (already exists): {title}")
                            continue
                        print(f"[Main] Processing: {title} | {detail_url}")
                        print_pdf_path, file_paths, link_urls = process_detail_page(detail_url, title_folder)
                        pdf_text = extract_pdf_text(print_pdf_path) if print_pdf_path else ""
                        # Insert into DB
                        record = {
                            "title": title,
                            "date": date,
                            "detail_page_url": detail_url,
                            "print_pdf_path": print_pdf_path,
                            "file_paths": file_paths,
                            "link_urls": link_urls,
                            "pdf_text": pdf_text
                        }
                        insert_record(record)
                        stats["downloaded"] += 1
                except Exception as e:
                    print(f"[Main] Error processing page {page_url}: {e}")
                    logging.error(f"Error processing page {page_url}: {e}")
                    stats["errors"] += 1
        print(f"Done. Downloaded: {stats['downloaded']}, Skipped: {stats['skipped']}, Errors: {stats['errors']}")
