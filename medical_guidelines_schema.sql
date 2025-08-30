-- SQL schema for Taiwan FDA medical_guidelines
CREATE TABLE source.medical_guidelines (
    id SERIAL PRIMARY KEY,
    title TEXT NOT NULL,
    date DATE,
    detail_page_url TEXT NOT NULL,
    print_pdf_path TEXT,
    file_paths TEXT[],
    link_urls TEXT[],
    pdf_text TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
