#!/usr/bin/env python3
"""
Automated script to run scraper followed by database insertion
"""

import subprocess
import sys
import time
import os

def run_complete_workflow():
    """Run the complete Taiwan FDA workflow"""
    print("🚀 Starting Complete Taiwan FDA Workflow")
    print("=" * 50)
    
    base_path = "/Users/divyanshsingh/Desktop/Country/Focus/Taiwan"
    python_path = f"{base_path}/.venv/bin/python"
    
    # Step 1: Run scraper (if not already completed)
    print("\n📥 Step 1: Running Taiwan FDA Scraper...")
    try:
        result = subprocess.run([
            python_path, 
            f"{base_path}/test_fda_titles.py"
        ], capture_output=True, text=True, cwd=base_path)
        
        if result.returncode == 0:
            print("✅ Scraper completed successfully!")
        else:
            print(f"❌ Scraper failed: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ Error running scraper: {e}")
        return False
    
    # Step 2: Extract PDFs to database
    print("\n📊 Step 2: Extracting PDFs to Database...")
    try:
        # Set environment variable for database password
        env = os.environ.copy()
        env['PGPASSWORD'] = 'your_password_here'
        
        result = subprocess.run([
            python_path, 
            f"{base_path}/pdf_to_db.py"
        ], capture_output=True, text=True, cwd=base_path, env=env)
        
        if result.returncode == 0:
            print("✅ Database insertion completed successfully!")
            print(result.stdout)
        else:
            print(f"❌ Database insertion failed: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ Error running database insertion: {e}")
        return False
    
    # Step 3: Verify results
    print("\n🔍 Step 3: Verifying Results...")
    try:
        result = subprocess.run([
            python_path, 
            f"{base_path}/show_records.py"
        ], capture_output=True, text=True, cwd=base_path)
        
        if result.returncode == 0:
            print("✅ Verification completed!")
            print(result.stdout)
        else:
            print(f"⚠️ Verification had issues: {result.stderr}")
    except Exception as e:
        print(f"⚠️ Error during verification: {e}")
    
    print("\n🎉 Complete workflow finished!")
    return True

if __name__ == "__main__":
    success = run_complete_workflow()
    sys.exit(0 if success else 1)
