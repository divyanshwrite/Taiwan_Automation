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

def test_connection():
    """Test database connection and show current state"""
    print("🔍 Testing Database Connection...")
    print(f"Host: {DB_CONFIG['host']}")
    print(f"Database: {DB_CONFIG['database']}")
    print(f"User: {DB_CONFIG['user']}")
    print(f"Password set: {'Yes' if DB_CONFIG['password'] else 'No'}")
    
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        print("✅ Database connection successful!")
        
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        # Check if schema exists
        cur.execute("SELECT schema_name FROM information_schema.schemata WHERE schema_name = 'source';")
        schema_exists = cur.fetchone()
        print(f"Schema 'source' exists: {'Yes' if schema_exists else 'No'}")
        
        # Check if table exists
        cur.execute("""
            SELECT table_name FROM information_schema.tables 
            WHERE table_schema = 'source' AND table_name = 'medical_guidelines';
        """)
        table_exists = cur.fetchone()
        print(f"Table 'source.medical_guidelines' exists: {'Yes' if table_exists else 'No'}")
        
        if table_exists:
            # Show table structure
            cur.execute("""
                SELECT column_name, data_type, is_nullable 
                FROM information_schema.columns 
                WHERE table_schema = 'source' AND table_name = 'medical_guidelines'
                ORDER BY ordinal_position;
            """)
            columns = cur.fetchall()
            print(f"\n📋 Table structure ({len(columns)} columns):")
            for col in columns:
                print(f"   • {col['column_name']} ({col['data_type']}) - Nullable: {col['is_nullable']}")
            
            # Count total records
            cur.execute("SELECT COUNT(*) as total FROM source.medical_guidelines;")
            total_count = cur.fetchone()['total']
            print(f"\n📊 Total records: {total_count}")
            
            # Count Taiwan FDA records
            cur.execute("SELECT COUNT(*) as taiwan_count FROM source.medical_guidelines WHERE country = 'Taiwan' AND agency = 'FDA';")
            taiwan_count = cur.fetchone()['taiwan_count']
            print(f"📊 Taiwan FDA records: {taiwan_count}")
            
            # Count records with text
            cur.execute("SELECT COUNT(*) as with_text FROM source.medical_guidelines WHERE country = 'Taiwan' AND agency = 'FDA' AND LENGTH(COALESCE(all_text, '')) > 100;")
            with_text_count = cur.fetchone()['with_text']
            print(f"📊 Taiwan FDA records with text (>100 chars): {with_text_count}")
            
            # Show sample records
            cur.execute("""
                SELECT id, title, LENGTH(COALESCE(all_text, '')) as text_length, created_at 
                FROM source.medical_guidelines 
                WHERE country = 'Taiwan' AND agency = 'FDA' 
                ORDER BY created_at DESC 
                LIMIT 5;
            """)
            samples = cur.fetchall()
            print(f"\n📝 Sample Taiwan FDA records:")
            for sample in samples:
                print(f"   • ID: {sample['id']} | Title: {sample['title'][:50]}... | Text: {sample['text_length']} chars | Created: {sample['created_at']}")
        
        cur.close()
        conn.close()
        
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        print("\n🔧 Troubleshooting:")
        print("1. Check if PostgreSQL is running")
        print("2. Verify database credentials")
        print("3. Check if database 'quriousri' exists")
        print("4. Verify user 'fda_user' has permissions")

def test_with_different_configs():
    """Test with different common configurations"""
    configs_to_try = [
        {'user': 'postgres', 'password': os.getenv('PGPASSWORD', '')},
        {'user': 'fda_user', 'password': os.getenv('PGPASSWORD', '')},
        {'user': os.getenv('USER', ''), 'password': os.getenv('PGPASSWORD', '')},
    ]
    
    print("\n🔄 Trying different user configurations...")
    
    for i, config_override in enumerate(configs_to_try, 1):
        test_config = DB_CONFIG.copy()
        test_config.update(config_override)
        
        print(f"\n--- Configuration {i}: User '{test_config['user']}' ---")
        try:
            conn = psycopg2.connect(**test_config)
            print(f"✅ Connection successful with user '{test_config['user']}'")
            
            cur = conn.cursor()
            cur.execute("SELECT current_database(), current_user;")
            db_info = cur.fetchone()
            print(f"   Database: {db_info[0]}, Current user: {db_info[1]}")
            
            cur.close()
            conn.close()
            break
            
        except Exception as e:
            print(f"❌ Failed with user '{test_config['user']}': {str(e)[:100]}...")

if __name__ == "__main__":
    test_connection()
    test_with_different_configs()
