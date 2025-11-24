import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import IntegrityError

# Add the project root to the path to handle imports properly
import pathlib
import sys
sys.path.append(str(pathlib.Path(__file__).parent.parent.parent))

from backend.models.models import OrderEvent


class DatabaseManager:
    def __init__(self, db_path: str):
        """
        Initialize the database manager with a SQLite database path.
        
        Args:
            db_path: Path to the SQLite database file
        """
        self.db_path = db_path
        # Create directory if it doesn't exist
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        
        # Create engine and session
        self.engine = create_engine(f'sqlite:///{db_path}')
        self.Session = sessionmaker(bind=self.engine)
        
        # Create tables
        self.create_tables()
        # Check if the strategy_signature column exists and add it if not
        self.ensure_strategy_signature_column()
    
    def create_tables(self):
        """Create the orderbook table if it doesn't exist."""
        from ..models.models import Base
        Base.metadata.create_all(self.engine)

    def ensure_strategy_signature_column(self):
        """Ensure the strategy_signature column exists in the table."""
        import sqlite3

        # Connect directly to SQLite to check and modify the schema
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Check if strategy_signature column exists
        cursor.execute("PRAGMA table_info(orderbook)")
        columns = [column[1] for column in cursor.fetchall()]

        if 'strategy_signature' not in columns:
            # Add the strategy_signature column
            cursor.execute("ALTER TABLE orderbook ADD COLUMN strategy_signature TEXT")
            conn.commit()
            print("Added strategy_signature column to orderbook table")
        else:
            print("strategy_signature column already exists in orderbook table")

        conn.close()
    
    def insert_order_event(self, order_event: OrderEvent) -> bool:
        """
        Insert a single order event into the database.
        
        Args:
            order_event: OrderEvent object to insert
            
        Returns:
            bool: True if successful, False otherwise
        """
        session = self.Session()
        try:
            session.add(order_event)
            session.commit()
            return True
        except IntegrityError:
            session.rollback()
            # Trade ID already exists
            return False
        except Exception as e:
            session.rollback()
            print(f"Error inserting order event: {e}")
            return False
        finally:
            session.close()
    
    def insert_order_events(self, order_events: list) -> int:
        """
        Insert multiple order events into the database.
        
        Args:
            order_events: List of OrderEvent objects to insert
            
        Returns:
            int: Number of successfully inserted events
        """
        session = self.Session()
        success_count = 0
        try:
            for order_event in order_events:
                session.add(order_event)
            
            session.commit()
            success_count = len(order_events)
        except Exception as e:
            session.rollback()
            print(f"Error inserting order events: {e}")
            success_count = 0
        finally:
            session.close()
        
        return success_count
    
    def query_all_orders(self):
        """Query all order events from the database."""
        session = self.Session()
        try:
            orders = session.query(OrderEvent).all()
            return orders
        finally:
            session.close()
    
    def query_orders_by_underlying(self, underlying_ticker: str):
        """Query order events by underlying ticker."""
        session = self.Session()
        try:
            orders = session.query(OrderEvent).filter(
                OrderEvent.underlying_ticker == underlying_ticker
            ).all()
            return orders
        finally:
            session.close()
    
    def query_orders_by_strategy(self, strategy: str):
        """Query order events by strategy."""
        session = self.Session()
        try:
            orders = session.query(OrderEvent).filter(
                OrderEvent.strategy == strategy
            ).all()
            return orders
        finally:
            session.close()

    def query_orders_by_strategy_signature(self, strategy_signature: str):
        """Query order events by strategy signature."""
        session = self.Session()
        try:
            orders = session.query(OrderEvent).filter(
                OrderEvent.strategy_signature == strategy_signature
            ).all()
            return orders
        finally:
            session.close()
    
    def get_order_count(self):
        """Get the total count of order events in the database."""
        session = self.Session()
        try:
            count = session.query(OrderEvent).count()
            return count
        finally:
            session.close()