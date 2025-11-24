#!/usr/bin/env python3
"""
Script to setup and run the Orderbook Explorer web interface
"""

import os
import sys

def create_orderbook_db():
    """Create the orderbook database from raw data if it doesn't exist"""
    if not os.path.exists('orderbook.db'):
        print("Creating orderbook database from raw data...")
        from backend.scripts.import_raw import import_raw_data
        if os.path.exists('mock/raw_data.json'):
            inserted_count = import_raw_data('mock/raw_data.json', 'orderbook.db')
            print(f"Successfully created database with {inserted_count} records")
        else:
            print("Error: mock/raw_data.json not found!")
            return False
    else:
        print("Orderbook database already exists")
    
    return True

def main():
    """Main function to run the web interface"""
    print("Setting up Orderbook Explorer...")

    # Create database if needed
    if not create_orderbook_db():
        sys.exit(1)

    # Import and run the web interface
    from web_interface import app
    print("\nStarting Orderbook Explorer web interface...")
    print("Visit http://localhost:5001 to access the interface")
    print("Press Ctrl+C to stop the server\n")

    try:
        # Use port 5001 to avoid conflicts with AirPlay Receiver on macOS
        app.run(debug=True, host='0.0.0.0', port=5001)
    except KeyboardInterrupt:
        print("\nShutting down Orderbook Explorer...")

if __name__ == "__main__":
    main()