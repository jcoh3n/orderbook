#!/usr/bin/env python3
"""
Script to export the processed orderbook data to CSV format
"""

import os
import sys
import sqlite3
import pandas as pd
from backend.scripts.import_raw import import_raw_data

def export_to_csv(json_file="mock/raw_data.json", db_file="orderbook_export.db", csv_file="orderbook_data.csv"):
    # Check if raw data file exists
    if not os.path.exists(json_file):
        print(f"Error: {json_file} not found!")
        return
    
    # Remove existing database file if it exists
    if os.path.exists(db_file):
        os.remove(db_file)
    
    print(f"Processing {json_file} with the new architecture...")
    print("="*60)
    
    # Run the import process
    try:
        inserted_count = import_raw_data(json_file, db_file)
        print(f"Successfully processed the data! Inserted {inserted_count} orders.")
        
        # Connect to the database and export to CSV
        conn = sqlite3.connect(db_file)
        
        # Get all data from the orderbook table
        df = pd.read_sql_query("SELECT * FROM orderbook ORDER BY timestamp", conn)
        
        # Close the connection
        conn.close()
        
        # Export to CSV
        df.to_csv(csv_file, index=False)
        print(f"Data exported to {csv_file}")
        print(f"Total records exported: {len(df)}")
        
        # Show basic info about the exported data
        print(f"\nExported columns: {list(df.columns)}")
        print(f"Date range: {df['timestamp'].min()} to {df['timestamp'].max()}")
        
        # Remove the temporary database file
        if os.path.exists(db_file):
            os.remove(db_file)
        
        print(f"\nCSV file sample:")
        print("="*50)
        print(df.head(5).to_string(index=False))
        
        return df
        
    except Exception as e:
        print(f"Error during processing: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    # Export the data
    df = export_to_csv()
    
    if df is not None:
        print(f"\nFull export completed! Check {sys.argv[2] if len(sys.argv) > 2 else 'orderbook_data.csv'} for the data.")