#!/usr/bin/env python3
"""
Quick content quality checker for Taiwan FDA regulations
"""

import psycopg2
import os

def check_content():
    """Check the quality of extracted content"""
    try:
        # Connect using the same credentials as other scripts
        conn = psycopg2.connect(
            host='localhost',
            database='quriousri',
            user='divi',
            password='your_password_here'
        )
        cur = conn.cursor()

        print("🔍 Checking Taiwan FDA Content Quality...")
        print("=" * 60)

        # Get records with different content sizes
        cur.execute("""
        SELECT title, LENGTH(all_text) as text_length, 
               SUBSTRING(all_text, 1, 800) as sample_content
        FROM source.medical_guidelines 
        WHERE country = 'Taiwan' AND agency = 'FDA'
        ORDER BY LENGTH(all_text) DESC 
        LIMIT 3;
        """)

        results = cur.fetchall()
        
        for i, (title, length, content) in enumerate(results, 1):
            print(f"\n📄 Record {i}: {title[:50]}...")
            print(f"📊 Length: {length:,} characters")
            print(f"📝 Sample Content:")
            print("-" * 50)
            # Clean up the content display
            clean_content = content.replace('\n\n\n', '\n').replace('\n\n', '\n')
            print(clean_content[:600] + "..." if len(clean_content) > 600 else clean_content)
            print("-" * 50)

        # Check statistics
        cur.execute("""
        SELECT 
            COUNT(*) as total_records,
            COUNT(CASE WHEN LENGTH(all_text) > 1000 THEN 1 END) as substantial_content,
            COUNT(CASE WHEN LENGTH(all_text) > 10000 THEN 1 END) as large_content,
            AVG(LENGTH(all_text)) as avg_length
        FROM source.medical_guidelines 
        WHERE country = 'Taiwan' AND agency = 'FDA';
        """)
        
        stats = cur.fetchone()
        total, substantial, large, avg_len = stats
        
        print(f"\n📊 CONTENT STATISTICS:")
        print(f"   • Total Taiwan FDA records: {total}")
        print(f"   • Records with substantial content (>1K chars): {substantial}")
        print(f"   • Records with large content (>10K chars): {large}")
        print(f"   • Average content length: {avg_len:.0f} characters")

        cur.close()
        conn.close()

    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    check_content()
