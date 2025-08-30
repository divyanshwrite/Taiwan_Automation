import os
import psycopg2
from psycopg2.extras import RealDictCursor

# Database configuration
DB_CONFIG = {
    'host': 'localhost',
    'database': 'quriousri',
    'user': os.getenv('PGUSER', 'fda_user'),
    'password': os.getenv('PGPASSWORD', ''),
    'port': 5432,
}

def show_taiwan_records():
    """Show all Taiwan FDA records with details"""
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        # Get all Taiwan FDA records
        cur.execute("""
            SELECT 
                id,
                title,
                products,
                LENGTH(COALESCE(all_text, '')) as text_length,
                LEFT(COALESCE(summary, 'No summary'), 100) as summary_preview,
                issue_date,
                country,
                agency,
                created_at
            FROM source.medical_guidelines 
            WHERE country = 'Taiwan' AND agency = 'FDA' 
            ORDER BY products, title;
        """)
        
        records = cur.fetchall()
        
        print(f"🏥 Taiwan FDA Records in Database ({len(records)} total)")
        print("=" * 120)
        
        current_product = None
        for record in records:
            # Group by product type
            if record['products'] != current_product:
                current_product = record['products']
                print(f"\n📋 {current_product.upper()} REGULATIONS:")
                print("-" * 80)
            
            print(f"ID: {record['id']:4d} | {record['title'][:50]:50s} | Text: {record['text_length']:6d} chars")
            if record['summary_preview']:
                print(f"      Summary: {record['summary_preview']}...")
            print()
        
        # Show one complete record as example
        print("\n" + "="*120)
        print("📄 SAMPLE COMPLETE RECORD:")
        print("="*120)
        
        cur.execute("""
            SELECT * FROM source.medical_guidelines 
            WHERE country = 'Taiwan' AND agency = 'FDA' 
            AND LENGTH(COALESCE(all_text, '')) > 1000
            LIMIT 1;
        """)
        
        sample = cur.fetchone()
        if sample:
            print(f"ID: {sample['id']}")
            print(f"Title: {sample['title']}")
            print(f"Products: {sample['products']}")
            print(f"Country: {sample['country']}")
            print(f"Agency: {sample['agency']}")
            print(f"Issue Date: {sample['issue_date']}")
            print(f"Link Guidance: {sample['link_guidance']}")
            print(f"Summary Length: {len(sample['summary']) if sample['summary'] else 0}")
            print(f"All Text Length: {len(sample['all_text']) if sample['all_text'] else 0}")
            print(f"Created At: {sample['created_at']}")
            print(f"JSON Data Keys: {list(sample['json_data'].keys()) if sample['json_data'] else 'None'}")
            
            if sample['all_text']:
                print(f"\nFirst 500 characters of all_text:")
                print("-" * 50)
                print(sample['all_text'][:500] + "...")
        
        cur.close()
        conn.close()
        
    except Exception as e:
        print(f"❌ Error: {e}")

def verify_specific_queries():
    """Run the exact queries your GUI might be using"""
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        
        print("\n🔍 VERIFICATION QUERIES:")
        print("="*60)
        
        # Query 1: Basic select all
        cur.execute("SELECT COUNT(*) FROM source.medical_guidelines;")
        total = cur.fetchone()[0]
        print(f"Total records in source.medical_guidelines: {total}")
        
        # Query 2: Taiwan records
        cur.execute("SELECT COUNT(*) FROM source.medical_guidelines WHERE country = 'Taiwan';")
        taiwan = cur.fetchone()[0]
        print(f"Records with country = 'Taiwan': {taiwan}")
        
        # Query 3: FDA records
        cur.execute("SELECT COUNT(*) FROM source.medical_guidelines WHERE agency = 'FDA';")
        fda = cur.fetchone()[0]
        print(f"Records with agency = 'FDA': {fda}")
        
        # Query 4: Recent records
        cur.execute("SELECT COUNT(*) FROM source.medical_guidelines WHERE created_at >= '2025-08-30';")
        recent = cur.fetchone()[0]
        print(f"Records created today (2025-08-30): {recent}")
        
        # Query 5: Records with text
        cur.execute("SELECT COUNT(*) FROM source.medical_guidelines WHERE all_text IS NOT NULL AND LENGTH(all_text) > 0;")
        with_text = cur.fetchone()[0]
        print(f"Records with all_text content: {with_text}")
        
        cur.close()
        conn.close()
        
    except Exception as e:
        print(f"❌ Error in verification: {e}")

if __name__ == "__main__":
    show_taiwan_records()
    verify_specific_queries()
