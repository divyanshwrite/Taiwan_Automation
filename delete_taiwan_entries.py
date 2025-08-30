#!/usr/bin/env python3
"""
Remove all old Taiwan entries from the database
"""

import psycopg2
import os

def delete_taiwan_entries():
    """Delete all Taiwan entries from the database"""
    try:
        # Connect to database using same credentials as pdf_to_db.py
        conn = psycopg2.connect(
            host='localhost',
            database='quriousri',
            user=os.getenv('PGUSER', 'fda_user'),
            password=os.getenv('PGPASSWORD', ''),
            port=5432
        )
        cur = conn.cursor()
        
        print("🔍 TAIWAN ENTRY DELETION PROCESS")
        print("=" * 50)
        
        # First, check current Taiwan entries
        cur.execute("""
        SELECT COUNT(*), MIN(id), MAX(id), MIN(created_at), MAX(created_at)
        FROM source.medical_guidelines 
        WHERE country = 'Taiwan';
        """)
        
        result = cur.fetchone()
        if not result or not result[0]:
            print("ℹ️  No Taiwan entries found in database")
            cur.close()
            conn.close()
            return
            
        count, min_id, max_id, min_date, max_date = result
        
        print(f"📊 Current Taiwan entries:")
        print(f"   • Total count: {count}")
        print(f"   • ID range: {min_id} to {max_id}")
        print(f"   • Date range: {min_date} to {max_date}")
        
        # Show sample entries
        cur.execute("""
        SELECT id, title, agency, products, LENGTH(all_text) as text_len, created_at
        FROM source.medical_guidelines 
        WHERE country = 'Taiwan'
        ORDER BY id
        LIMIT 5;
        """)
        
        print(f"\n📋 Sample entries to be deleted:")
        for row in cur.fetchall():
            id_val, title, agency, products, text_len, created_at = row
            print(f"   ID {id_val}: {title[:40]}... | {agency} | {products} | {text_len} chars")
        
        # Confirm deletion
        print(f"\n⚠️  About to delete {count} Taiwan entries!")
        
        # Delete all Taiwan entries
        print(f"\n🗑️  Deleting all {count} Taiwan entries...")
        cur.execute("DELETE FROM source.medical_guidelines WHERE country = 'Taiwan'")
        deleted_count = cur.rowcount
        conn.commit()
        
        print(f"✅ Successfully deleted {deleted_count} Taiwan entries")
        
        # Verify deletion
        cur.execute("SELECT COUNT(*) FROM source.medical_guidelines WHERE country = 'Taiwan'")
        remaining = cur.fetchone()[0]
        print(f"🔍 Remaining Taiwan entries: {remaining}")
        
        # Show total database count
        cur.execute("SELECT COUNT(*) FROM source.medical_guidelines")
        total_remaining = cur.fetchone()[0]
        print(f"📊 Total database records remaining: {total_remaining}")
        
        cur.close()
        conn.close()
        
        print(f"\n✅ DELETION COMPLETE")
        print("=" * 50)
        
    except psycopg2.Error as e:
        print(f"❌ Database error: {e}")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")

if __name__ == "__main__":
    delete_taiwan_entries()
