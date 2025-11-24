#!/usr/bin/env python3
"""
CLI script to import raw Bloomberg data into the orderbook database.

This script:
1. Loads raw_data.json
2. Parses it into ContentEvent objects
3. Extracts order information using Bloomberg enrichments
4. Inserts the orders into the SQLite database
"""

import argparse
import os
import sys
from typing import List

# Add the project root to the path to handle imports properly
import pathlib
import sys
sys.path.append(str(pathlib.Path(__file__).parent.parent.parent))

from backend.parsing.json_parser import parse_json_file
from backend.parsing.enrichment_extractor import extract_orders_from_event, ParsedOrder
from backend.parsing.orderbook_constructor import OrderbookConstructor


def import_raw_data(json_file_path: str, db_path: str) -> int:
    """
    Main function to import raw data from JSON to database.
    
    Args:
        json_file_path: Path to the raw data JSON file
        db_path: Path to the SQLite database file
        
    Returns:
        int: Number of orders successfully inserted
    """
    print(f"Loading raw data from: {json_file_path}")
    
    # Parse the JSON file into ContentEvent objects
    content_events = parse_json_file(json_file_path)
    print(f"Loaded {len(content_events)} content events")
    
    # Extract orders from events
    all_parsed_orders: List[ParsedOrder] = []
    
    for event in content_events:
        parsed_orders = extract_orders_from_event(event)
        all_parsed_orders.extend(parsed_orders)
    
    print(f"Extracted {len(all_parsed_orders)} orders from enrichments")
    
    # Insert orders into database
    constructor = OrderbookConstructor(db_path)
    inserted_count = constructor.insert_parsed_orders(all_parsed_orders)
    
    print(f"Successfully inserted {inserted_count} orders into database: {db_path}")
    
    # Print some statistics
    db_manager = constructor.get_db_manager()
    total_orders = db_manager.get_order_count()
    print(f"Total orders in database: {total_orders}")
    
    return inserted_count


def main():
    parser = argparse.ArgumentParser(description="Import raw Bloomberg data into orderbook database")
    parser.add_argument("json_file", help="Path to the raw data JSON file (e.g., raw_data.json)")
    parser.add_argument("db_file", help="Path to the SQLite database file to create/populate")
    
    args = parser.parse_args()
    
    # Validate input file exists
    if not os.path.exists(args.json_file):
        print(f"Error: JSON file does not exist: {args.json_file}")
        sys.exit(1)
    
    # Create directory for DB file if it doesn't exist
    db_dir = os.path.dirname(os.path.abspath(args.db_file))
    os.makedirs(db_dir, exist_ok=True)
    
    # Import the data
    try:
        inserted_count = import_raw_data(args.json_file, args.db_file)
        print(f"Import completed successfully. {inserted_count} orders inserted.")
    except Exception as e:
        print(f"Error during import: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()