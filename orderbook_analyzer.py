#!/usr/bin/env python3
"""
Interactive Orderbook Analysis Tool
Provides various sorting, filtering and visualization capabilities for the orderbook
"""

import argparse
import sqlite3
import pandas as pd
import json
from typing import List, Dict, Optional
from datetime import datetime
import os


class OrderbookAnalyzer:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.df = pd.read_sql_query("SELECT * FROM orderbook ORDER BY timestamp", self.conn)
        
        # Add computed columns for better analysis
        self._add_computed_columns()
    
    def _add_computed_columns(self):
        """Add computed columns for better analysis"""
        # Add spread calculation
        self.df['spread'] = self.df['ask'] - self.df['bid']
        
        # Add trade date for grouping
        self.df['trade_date'] = pd.to_datetime(self.df['timestamp']).dt.date
        
        # Add price level for strategies
        self.df['is_options'] = self.df['instrument_type'].str.contains('option', case=False, na=False)
    
    def get_traders(self) -> List[str]:
        """Get list of all unique traders"""
        traders = self.df['trader_last_name'].dropna().unique()
        return sorted(traders)
    
    def get_underlyings(self) -> List[str]:
        """Get list of all unique underlying tickers"""
        underlyings = self.df['underlying_ticker'].dropna().unique()
        return sorted(underlyings)
    
    def get_strategies(self) -> List[str]:
        """Get list of all unique strategies"""
        strategies = self.df['strategy'].dropna().unique()
        return sorted(strategies)
    
    def get_firms(self) -> List[str]:
        """Get list of all unique firms"""
        firms = self.df['trader_firm_name'].dropna().unique()
        return sorted(firms)
    
    def filter_by_trader(self, trader_name: str) -> pd.DataFrame:
        """Filter orders by a specific trader"""
        return self.df[self.df['trader_last_name'].str.contains(trader_name, case=False, na=False)]
    
    def filter_by_underlying(self, underlying: str) -> pd.DataFrame:
        """Filter orders by underlying ticker"""
        return self.df[self.df['underlying_ticker'].str.contains(underlying, case=False, na=False)]
    
    def filter_by_strategy(self, strategy: str) -> pd.DataFrame:
        """Filter orders by strategy"""
        return self.df[self.df['strategy'].str.contains(strategy, case=False, na=False)]
    
    def filter_by_firm(self, firm: str) -> pd.DataFrame:
        """Filter orders by firm"""
        return self.df[self.df['trader_firm_name'].str.contains(firm, case=False, na=False)]
    
    def filter_by_date_range(self, start_date: str, end_date: str) -> pd.DataFrame:
        """Filter orders by date range"""
        start = pd.to_datetime(start_date).date()
        end = pd.to_datetime(end_date).date()
        mask = (self.df['trade_date'] >= start) & (self.df['trade_date'] <= end)
        return self.df[mask]
    
    def sort_by_column(self, column: str, ascending: bool = True) -> pd.DataFrame:
        """Sort the orderbook by a specific column"""
        if column in self.df.columns:
            return self.df.sort_values(by=column, ascending=ascending)
        else:
            print(f"Column '{column}' not found. Available columns: {list(self.df.columns)}")
            return self.df
    
    def get_trader_summary(self) -> pd.DataFrame:
        """Get summary statistics by trader"""
        summary = self.df.groupby('trader_last_name').agg({
            'trade_id': 'count',
            'ref_price': ['mean', 'min', 'max'],
            'bid': 'mean',
            'ask': 'mean',
            'underlying_ticker': lambda x: x.nunique()
        }).round(2)
        summary.columns = ['total_orders', 'avg_ref_price', 'min_ref_price', 'max_ref_price', 'avg_bid', 'avg_ask', 'unique_underlyings']
        return summary.sort_values('total_orders', ascending=False)
    
    def get_underlying_summary(self) -> pd.DataFrame:
        """Get summary statistics by underlying"""
        summary = self.df.groupby('underlying_ticker').agg({
            'trade_id': 'count',
            'ref_price': ['mean', 'min', 'max'],
            'bid': 'mean',
            'ask': 'mean',
            'trader_last_name': lambda x: x.nunique()
        }).round(2)
        summary.columns = ['total_orders', 'avg_ref_price', 'min_ref_price', 'max_ref_price', 'avg_bid', 'avg_ask', 'unique_traders']
        return summary.sort_values('total_orders', ascending=False)
    
    def get_strategy_summary(self) -> pd.DataFrame:
        """Get summary statistics by strategy"""
        summary = self.df.groupby('strategy').agg({
            'trade_id': 'count',
            'ref_price': ['mean', 'min', 'max'],
            'bid': 'mean',
            'ask': 'mean',
            'underlying_ticker': lambda x: x.nunique()
        }).round(2)
        summary.columns = ['total_orders', 'avg_ref_price', 'min_ref_price', 'max_ref_price', 'avg_bid', 'avg_ask', 'unique_underlyings']
        return summary.sort_values('total_orders', ascending=False)
    
    def display_orders(self, df: pd.DataFrame, limit: int = 20) -> None:
        """Display orders in a formatted way"""
        print(f"\nTotal matching orders: {len(df)}")
        if len(df) == 0:
            print("No orders found with current filters.")
            return
        
        display_cols = ['timestamp', 'underlying_ticker', 'strategy', 'bid', 'ask', 'spread', 'ref_price', 
                       'trader_last_name', 'trader_firm_name', 'raw_message']
        display_df = df[display_cols].head(limit)
        
        print("\n" + "="*120)
        print(display_df.to_string(index=False))
        if len(df) > limit:
            print(f"\n... and {len(df) - limit} more orders")
        print("="*120)
    
    def get_trader_orders(self, trader_name: str) -> pd.DataFrame:
        """Get all orders from a specific trader"""
        return self.filter_by_trader(trader_name)
    
    def get_trader_underlying_orders(self, trader_name: str, underlying: str) -> pd.DataFrame:
        """Get all orders from a specific trader for a specific underlying"""
        filtered = self.df[
            self.df['trader_last_name'].str.contains(trader_name, case=False, na=False) &
            self.df['underlying_ticker'].str.contains(underlying, case=False, na=False)
        ]
        return filtered
    
    def get_strategy_evolution(self, trader_name: str, strategy: str) -> pd.DataFrame:
        """Get the evolution of a specific strategy for a trader"""
        filtered = self.df[
            self.df['trader_last_name'].str.contains(trader_name, case=False, na=False) &
            self.df['strategy'].str.contains(strategy, case=False, na=False)
        ]
        return filtered.sort_values('timestamp')
    
    def export_filtered_data(self, df: pd.DataFrame, filename: str) -> None:
        """Export filtered data to CSV"""
        df.to_csv(filename, index=False)
        print(f"Data exported to {filename}")
    
    def close(self):
        """Close database connection"""
        self.conn.close()


def interactive_mode(analyzer: OrderbookAnalyzer):
    """Interactive mode for exploring the orderbook"""
    print("\n" + "="*60)
    print("INTERACTIVE ORDERBOOK ANALYZER")
    print("="*60)
    
    while True:
        print("\nSelect an option:")
        print("1. View all orders")
        print("2. Filter by trader")
        print("3. Filter by underlying")
        print("4. Filter by strategy")
        print("5. Filter by firm")
        print("6. Sort orders by column")
        print("7. Trader summary")
        print("8. Underlying summary")
        print("9. Strategy summary")
        print("10. Trader's orders for specific underlying")
        print("11. Export filtered data to CSV")
        print("12. Show available column names")
        print("0. Exit")
        
        choice = input("\nEnter your choice (0-12): ").strip()
        
        if choice == '0':
            print("Goodbye!")
            break
        elif choice == '1':
            limit = int(input("Enter number of orders to display (default 20): ") or "20")
            analyzer.display_orders(analyzer.df, limit)
        elif choice == '2':
            print(f"Available traders: {analyzer.get_traders()}")
            trader = input("Enter trader name: ")
            result = analyzer.filter_by_trader(trader)
            analyzer.display_orders(result)
        elif choice == '3':
            print(f"Available underlyings: {analyzer.get_underlyings()}")
            underlying = input("Enter underlying ticker: ")
            result = analyzer.filter_by_underlying(underlying)
            analyzer.display_orders(result)
        elif choice == '4':
            print(f"Available strategies: {analyzer.get_strategies()}")
            strategy = input("Enter strategy: ")
            result = analyzer.filter_by_strategy(strategy)
            analyzer.display_orders(result)
        elif choice == '5':
            print(f"Available firms: {analyzer.get_firms()}")
            firm = input("Enter firm name: ")
            result = analyzer.filter_by_firm(firm)
            analyzer.display_orders(result)
        elif choice == '6':
            print(f"Available columns: {list(analyzer.df.columns)}")
            col = input("Enter column to sort by: ")
            ascending = input("Ascending order? (y/n, default y): ").lower() != 'n'
            result = analyzer.sort_by_column(col, ascending)
            limit = int(input("Enter number of orders to display (default 20): ") or "20")
            analyzer.display_orders(result, limit)
        elif choice == '7':
            summary = analyzer.get_trader_summary()
            print("\nTRADER SUMMARY:")
            print(summary.to_string())
        elif choice == '8':
            summary = analyzer.get_underlying_summary()
            print("\nUNDERLYING SUMMARY:")
            print(summary.to_string())
        elif choice == '9':
            summary = analyzer.get_strategy_summary()
            print("\nSTRATEGY SUMMARY:")
            print(summary.to_string())
        elif choice == '10':
            print(f"Available traders: {analyzer.get_traders()}")
            trader = input("Enter trader name: ")
            print(f"Available underlyings: {analyzer.get_underlyings()}")
            underlying = input("Enter underlying: ")
            result = analyzer.get_trader_underlying_orders(trader, underlying)
            analyzer.display_orders(result)
        elif choice == '11':
            print("First apply a filter, then export")
            # We'll let the user apply a filter first, then export
            print("Available filters: trader, underlying, strategy, firm")
            filter_type = input("Select filter type: ").lower()
            
            if filter_type == 'trader':
                print(f"Available traders: {analyzer.get_traders()}")
                trader = input("Enter trader name: ")
                result = analyzer.filter_by_trader(trader)
            elif filter_type == 'underlying':
                print(f"Available underlyings: {analyzer.get_underlyings()}")
                underlying = input("Enter underlying: ")
                result = analyzer.filter_by_underlying(underlying)
            elif filter_type == 'strategy':
                print(f"Available strategies: {analyzer.get_strategies()}")
                strategy = input("Enter strategy: ")
                result = analyzer.filter_by_strategy(strategy)
            elif filter_type == 'firm':
                print(f"Available firms: {analyzer.get_firms()}")
                firm = input("Enter firm: ")
                result = analyzer.filter_by_firm(firm)
            else:
                print("Invalid filter type")
                continue
                
            filename = input("Enter export filename (default: filtered_data.csv): ") or "filtered_data.csv"
            analyzer.export_filtered_data(result, filename)
        elif choice == '12':
            print(f"Available columns: {list(analyzer.df.columns)}")
        else:
            print("Invalid choice, please try again.")


def main():
    parser = argparse.ArgumentParser(description="Interactive Orderbook Analysis Tool")
    parser.add_argument("--db", required=True, help="Path to the SQLite database file")
    parser.add_argument("--mode", choices=['interactive', 'list'], default='interactive', 
                       help="Run mode: interactive or list all options")
    
    args = parser.parse_args()
    
    if not os.path.exists(args.db):
        print(f"Database file {args.db} does not exist!")
        return
    
    analyzer = OrderbookAnalyzer(args.db)
    
    if args.mode == 'list':
        print("Available traders:", analyzer.get_traders())
        print("Available underlyings:", analyzer.get_underlyings())
        print("Available strategies:", analyzer.get_strategies())
        print("Available firms:", analyzer.get_firms())
        
        # Show some summary statistics
        print("\nTop traders by order count:")
        print(analyzer.get_trader_summary().head(10))
        
        print("\nTop underlyings by order count:")
        print(analyzer.get_underlying_summary().head(10))
        
        print("\nTop strategies by order count:")
        print(analyzer.get_strategy_summary().head(10))
    else:
        interactive_mode(analyzer)
    
    analyzer.close()


if __name__ == "__main__":
    main()