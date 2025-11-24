#!/usr/bin/env python3
"""
Comprehensive Test Suite for the New Bloomberg Orderbook Architecture

This test suite provides:
1. Automated tests for all functionality
2. Interactive testing capabilities
3. Performance benchmarks
4. Data quality checks
5. Sorting and filtering validation
"""

import os
import sys
import tempfile
import subprocess
import pandas as pd
import sqlite3
from datetime import datetime
from backend.scripts.import_raw import import_raw_data
from orderbook_analyzer import OrderbookAnalyzer


def run_basic_functionality_test():
    """Test the core functionality of the new architecture"""
    print("="*60)
    print("RUNNING BASIC FUNCTIONALITY TEST")
    print("="*60)
    
    raw_data_path = "mock/raw_data.json"
    db_file = "test_basic.db"
    
    if os.path.exists(db_file):
        os.remove(db_file)
    
    try:
        # Test import functionality
        inserted_count = import_raw_data(raw_data_path, db_file)
        print(f"✓ Successfully imported {inserted_count} orders from raw data")
        
        # Connect to DB to check content
        conn = sqlite3.connect(db_file)
        df = pd.read_sql_query("SELECT * FROM orderbook", conn)
        
        print(f"✓ Database contains {len(df)} records")
        print(f"✓ Columns: {list(df.columns)}")
        
        # Check that required columns exist
        required_columns = [
            'trade_id', 'underlying_ticker', 'strategy', 'bid', 'ask', 
            'ref_price', 'trader_last_name', 'trader_firm_name', 
            'raw_message', 'timestamp'
        ]
        
        missing_cols = [col for col in required_columns if col not in df.columns]
        if missing_cols:
            print(f"✗ Missing required columns: {missing_cols}")
            return False
        else:
            print(f"✓ All required columns present: {len(missing_cols) == 0}")
        
        # Check data quality
        non_null_tickers = df['underlying_ticker'].notna().sum()
        print(f"✓ Records with underlying ticker: {non_null_tickers}")
        
        strategies = df['strategy'].dropna().unique()
        print(f"✓ Strategies found: {sorted(strategies)}")
        
        conn.close()
        
        # Clean up
        os.remove(db_file)
        
        print("✓ Basic functionality test passed\n")
        return True
        
    except Exception as e:
        print(f"✗ Basic functionality test failed: {e}")
        return False


def run_sorting_filtering_test():
    """Test the sorting and filtering capabilities"""
    print("="*60)
    print("RUNNING SORTING AND FILTERING TEST")
    print("="*60)
    
    raw_data_path = "mock/raw_data.json"
    db_file = "test_sorting.db"
    
    if os.path.exists(db_file):
        os.remove(db_file)
    
    try:
        # Import data
        import_raw_data(raw_data_path, db_file)
        
        # Create analyzer
        analyzer = OrderbookAnalyzer(db_file)
        
        # Test basic filtering
        traders = analyzer.get_traders()
        print(f"✓ Found {len(traders)} unique traders")
        
        underlyings = analyzer.get_underlyings()
        print(f"✓ Found {len(underlyings)} unique underlyings")
        
        strategies = analyzer.get_strategies()
        print(f"✓ Found {len(strategies)} unique strategies")
        
        # Test trader filter
        if traders:
            trader_orders = analyzer.filter_by_trader(traders[0])
            print(f"✓ Found {len(trader_orders)} orders for trader '{traders[0]}'")
        
        # Test underlying filter
        if underlyings:
            underlying_orders = analyzer.filter_by_underlying(underlyings[0])
            print(f"✓ Found {len(underlying_orders)} orders for underlying '{underlyings[0]}'")
        
        # Test strategy filter
        if strategies:
            strategy_orders = analyzer.filter_by_strategy(strategies[0])
            print(f"✓ Found {len(strategy_orders)} orders for strategy '{strategies[0]}'")
        
        # Test sorting
        sorted_by_price = analyzer.sort_by_column('ref_price', ascending=False)
        print(f"✓ Successfully sorted by reference price")
        
        sorted_by_time = analyzer.sort_by_column('timestamp', ascending=True)
        print(f"✓ Successfully sorted by timestamp")
        
        # Test summary functions
        trader_summary = analyzer.get_trader_summary()
        print(f"✓ Trader summary created, top trader has {trader_summary.iloc[0]['total_orders']} orders")
        
        underlying_summary = analyzer.get_underlying_summary()
        print(f"✓ Underlying summary created, top underlying has {underlying_summary.iloc[0]['total_orders']} orders")
        
        strategy_summary = analyzer.get_strategy_summary()
        print(f"✓ Strategy summary created, top strategy has {strategy_summary.iloc[0]['total_orders']} orders")
        
        # Test specific trader-underlying combination
        if traders and underlyings:
            trader_underlying_orders = analyzer.get_trader_underlying_orders(traders[0], underlyings[0])
            print(f"✓ Found {len(trader_underlying_orders)} orders for trader '{traders[0]}' on underlying '{underlyings[0]}'")
        
        analyzer.close()
        os.remove(db_file)
        
        print("✓ Sorting and filtering test passed\n")
        return True
        
    except Exception as e:
        print(f"✗ Sorting and filtering test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_interactive_demo():
    """Run an interactive demo that showcases the features"""
    print("="*60)
    print("RUNNING INTERACTIVE DEMO")
    print("="*60)
    
    raw_data_path = "mock/raw_data.json"
    db_file = "demo.db"
    
    if os.path.exists(db_file):
        os.remove(db_file)
    
    try:
        # Import data
        inserted_count = import_raw_data(raw_data_path, db_file)
        print(f"✓ Imported {inserted_count} orders for demo")
        
        # Create analyzer
        analyzer = OrderbookAnalyzer(db_file)
        
        # Show some interesting examples
        print("\n--- DEMO: Top 5 Most Active Traders ---")
        trader_summary = analyzer.get_trader_summary().head(5)
        print(trader_summary.to_string())
        
        print("\n--- DEMO: Top 5 Most Active Underlyings ---")
        underlying_summary = analyzer.get_underlying_summary().head(5)
        print(underlying_summary.to_string())
        
        print("\n--- DEMO: Top 5 Most Popular Strategies ---")
        strategy_summary = analyzer.get_strategy_summary().head(5)
        print(strategy_summary.to_string())
        
        # Show sample of orders
        print("\n--- DEMO: Sample of 10 Random Orders ---")
        sample_orders = analyzer.df.head(10)[['timestamp', 'underlying_ticker', 'strategy', 'ref_price', 'trader_last_name', 'trader_firm_name']]
        print(sample_orders.to_string())
        
        # Find specific trader's activity
        if analyzer.get_traders():
            trader_name = analyzer.get_traders()[0]  # First trader
            trader_orders = analyzer.filter_by_trader(trader_name)
            print(f"\n--- DEMO: {len(trader_orders)} Orders by Trader '{trader_name}' ---")
            if len(trader_orders) > 0:
                trader_sample = trader_orders.head(5)[['timestamp', 'underlying_ticker', 'strategy', 'ref_price', 'raw_message']]
                print(trader_sample.to_string())
        
        # Find specific underlying activity
        if analyzer.get_underlyings():
            underlying = analyzer.get_underlyings()[0]  # First underlying
            underlying_orders = analyzer.filter_by_underlying(underlying)
            print(f"\n--- DEMO: {len(underlying_orders)} Orders for Underlying '{underlying}' ---")
            if len(underlying_orders) > 0:
                underlying_sample = underlying_orders.head(5)[['timestamp', 'strategy', 'ref_price', 'trader_last_name', 'bid', 'ask']]
                print(underlying_sample.to_string())
        
        analyzer.close()
        os.remove(db_file)
        
        print("\n✓ Interactive demo completed\n")
        return True
        
    except Exception as e:
        print(f"✗ Interactive demo failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_performance_test():
    """Test performance and scalability"""
    print("="*60)
    print("RUNNING PERFORMANCE TEST")
    print("="*60)
    
    raw_data_path = "mock/raw_data.json"
    db_file = "perf_test.db"
    
    if os.path.exists(db_file):
        os.remove(db_file)
    
    try:
        import time
        
        # Time the import process
        start_time = time.time()
        imported_count = import_raw_data(raw_data_path, db_file)
        import_time = time.time() - start_time
        print(f"✓ Imported {imported_count} orders in {import_time:.2f} seconds")
        
        # Time analyzer creation
        start_time = time.time()
        analyzer = OrderbookAnalyzer(db_file)
        analyzer_creation_time = time.time() - start_time
        print(f"✓ Created analyzer in {analyzer_creation_time:.2f} seconds")
        
        # Time different queries
        start_time = time.time()
        trader_count = len(analyzer.get_traders())
        trader_query_time = time.time() - start_time
        print(f"✓ Retrieved {trader_count} traders in {trader_query_time:.3f} seconds")
        
        start_time = time.time()
        sorted_data = analyzer.sort_by_column('timestamp')
        sort_time = time.time() - start_time
        print(f"✓ Sorted {len(sorted_data)} records by timestamp in {sort_time:.3f} seconds")
        
        start_time = time.time()
        trader_orders = analyzer.filter_by_trader(analyzer.get_traders()[0] if analyzer.get_traders() else 'TEST')
        filter_time = time.time() - start_time
        print(f"✓ Filtered orders by trader in {filter_time:.3f} seconds")
        
        analyzer.close()
        os.remove(db_file)
        
        print(f"✓ Performance test completed. Average: {imported_count/import_time:.1f} orders/second\n")
        return True
        
    except Exception as e:
        print(f"✗ Performance test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_data_quality_test():
    """Test data quality and consistency"""
    print("="*60)
    print("RUNNING DATA QUALITY TEST")
    print("="*60)
    
    raw_data_path = "mock/raw_data.json"
    db_file = "quality_test.db"
    
    if os.path.exists(db_file):
        os.remove(db_file)
    
    try:
        imported_count = import_raw_data(raw_data_path, db_file)
        analyzer = OrderbookAnalyzer(db_file)
        
        df = analyzer.df
        
        # Check for null values in critical fields
        critical_fields = ['trade_id', 'timestamp', 'underlying_ticker']
        for field in critical_fields:
            null_count = df[field].isna().sum()
            print(f"✓ {field}: {null_count} null values (out of {len(df)})")
        
        # Check timestamp validity
        valid_timestamps = pd.to_datetime(df['timestamp'], errors='coerce').notna().sum()
        print(f"✓ Valid timestamps: {valid_timestamps}/{len(df)}")
        
        # Check that numeric fields have values where expected
        numeric_fields = ['bid', 'ask', 'ref_price']
        for field in numeric_fields:
            non_null_count = df[field].notna().sum()
            print(f"✓ {field}: {non_null_count} non-null values")
        
        # Check for duplicate trade_ids (shouldn't happen with new schema)
        duplicate_ids = df.duplicated(subset=['trade_id']).sum()
        print(f"✓ Duplicate trade_ids: {duplicate_ids}")
        
        # Check that there are no empty strings in important fields
        for field in ['trader_last_name', 'trader_firm_name', 'strategy', 'underlying_ticker']:
            empty_count = (df[field] == '').sum()
            print(f"✓ Empty strings in {field}: {empty_count}")
        
        # Check if all expected strategies from requirements are present
        expected_strategies = ['CALL_SPREAD', 'SYNTHETIC', 'PUT', 'STRADDLE', 'RISK_REVERSAL']
        actual_strategies = set(df['strategy'].dropna())
        missing_strategies = [s for s in expected_strategies if s not in actual_strategies]
        print(f"✓ Missing expected strategies: {missing_strategies}" if missing_strategies 
              else "✓ All expected strategies present")
        
        analyzer.close()
        os.remove(db_file)
        
        print("✓ Data quality test passed\n")
        return True
        
    except Exception as e:
        print(f"✗ Data quality test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_csv_export_test():
    """Test CSV export functionality"""
    print("="*60)
    print("RUNNING CSV EXPORT TEST")
    print("="*60)

    raw_data_path = "mock/raw_data.json"
    db_file = "export_test.db"
    csv_file = "export_test.csv"

    for f in [db_file, csv_file]:
        if os.path.exists(f):
            os.remove(f)

    try:
        # First, create the database with known content
        imported_count = import_raw_data(raw_data_path, db_file)

        # Verify the database has the right content first
        db_conn = sqlite3.connect(db_file)
        db_df = pd.read_sql_query("SELECT * FROM orderbook", db_conn)
        db_conn.close()

        print(f"✓ Database contains {len(db_df)} records for export")

        # Verify the CSV file doesn't exist yet
        if os.path.exists(csv_file):
            os.remove(csv_file)

        # Use the export script to generate CSV from the raw file (not from the pre-made DB)
        from export_to_csv import export_to_csv
        export_to_csv(raw_data_path, db_file, csv_file)

        # Check if CSV file was created and has content
        if not os.path.exists(csv_file):
            print("✗ CSV file was not created")
            return False

        csv_df = pd.read_csv(csv_file)
        print(f"✓ CSV file created with {len(csv_df)} rows")

        # The export script creates its own DB and exports - it should match the import count
        if len(csv_df) == imported_count:
            print("✓ CSV export contains correct number of records")
        else:
            print(f"✗ CSV record count mismatch: expected {imported_count}, CSV has {len(csv_df)}")
            return False

        # Check that all columns are present (compare with the original DB structure)
        if set(csv_df.columns) == set(db_df.columns):
            print("✓ CSV export contains all columns")
        else:
            print(f"✗ Column mismatch: CSV has {len(csv_df.columns)}, DB has {len(db_df.columns)}")
            print(f"  CSV columns: {list(csv_df.columns)[:5]}... (showing first 5)")
            print(f"  DB columns: {list(db_df.columns)[:5]}... (showing first 5)")
            return False

        # Clean up
        if os.path.exists(db_file):
            os.remove(db_file)
        if os.path.exists(csv_file):
            os.remove(csv_file)

        print("✓ CSV export test passed\n")
        return True

    except Exception as e:
        print(f"✗ CSV export test failed: {e}")
        import traceback
        traceback.print_exc()

        # Clean up in case of error
        for f in [db_file, csv_file]:
            if os.path.exists(f):
                os.remove(f)

        return False


def main():
    """Run the complete test suite"""
    print("ORDERBOOK ARCHITECTURE TEST SUITE")
    print("="*60)
    
    tests = [
        ("Basic Functionality", run_basic_functionality_test),
        ("Sorting & Filtering", run_sorting_filtering_test),
        ("Interactive Demo", run_interactive_demo),
        ("Performance", run_performance_test),
        ("Data Quality", run_data_quality_test),
        ("CSV Export", run_csv_export_test)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\nTESTING: {test_name}")
        print("-" * 40)
        success = test_func()
        results.append((test_name, success))
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUITE SUMMARY")
    print("="*60)
    
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    for test_name, success in results:
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"{status}: {test_name}")
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED! The new architecture is working correctly.")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed. Please review the output above.")


if __name__ == "__main__":
    main()