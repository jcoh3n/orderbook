from typing import List
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add the project root to the path to handle imports properly
import pathlib
import sys
sys.path.append(str(pathlib.Path(__file__).parent.parent.parent))

from backend.models.models import OrderEvent, Base
from backend.parsing.enrichment_extractor import ParsedOrder
from backend.db.database import DatabaseManager


class OrderbookConstructor:
    def __init__(self, db_path: str):
        """
        Initialize the OrderbookConstructor with database path.
        
        Args:
            db_path: Path to the SQLite database
        """
        self.db_manager = DatabaseManager(db_path)
    
    def insert_parsed_orders(self, parsed_orders: List[ParsedOrder]) -> int:
        """
        Insert a list of ParsedOrder objects into the database.
        
        Args:
            parsed_orders: List of ParsedOrder objects to insert
            
        Returns:
            int: Number of successfully inserted orders
        """
        order_events = []
        
        for parsed_order in parsed_orders:
            order_event = self._create_order_event_from_parsed_order(parsed_order)
            order_events.append(order_event)
        
        return self.db_manager.insert_order_events(order_events)
    
    def _create_order_event_from_parsed_order(self, parsed_order: ParsedOrder) -> OrderEvent:
        """
        Convert a ParsedOrder object to an OrderEvent object for database insertion.
        
        Args:
            parsed_order: ParsedOrder object to convert
            
        Returns:
            OrderEvent object ready for database insertion
        """
        return OrderEvent(
            # Primary identifier
            trade_id=parsed_order.trade_id,

            # Room information
            room_id=parsed_order.room_id,
            room_name=parsed_order.room_name,

            # Timestamp
            timestamp=parsed_order.timestamp,

            # Underlying instrument information
            underlying_ticker=parsed_order.underlying_ticker,
            underlying_yellow_key=parsed_order.underlying_yellow_key,
            underlying_figi=parsed_order.underlying_figi,

            # Strategy and type information
            strategy=parsed_order.strategy,
            strategy_signature=parsed_order.strategy_signature,
            instrument_type=parsed_order.instrument_type,

            # Trading information
            side=parsed_order.side,
            order_type=parsed_order.order_type,

            # Pricing information
            bid=parsed_order.bid,
            ask=parsed_order.ask,
            ref_price=parsed_order.ref_price,

            # Size information (NULL in V1)
            bid_size=parsed_order.bid_size,
            ask_size=parsed_order.ask_size,

            # Delta information (NULL in V1)
            delta_buyer=parsed_order.delta_buyer,
            delta_seller=parsed_order.delta_seller,

            # Trader information
            trader_uuid=parsed_order.trader_uuid,
            trader_first_name=parsed_order.trader_first_name,
            trader_last_name=parsed_order.trader_last_name,
            trader_login=parsed_order.trader_login,
            trader_firm_name=parsed_order.trader_firm_name,

            # Raw message
            raw_message=parsed_order.raw_message,

            # FIGI and legs information
            figi_main=parsed_order.figi_main,
            legs_json=parsed_order.legs_json
        )
    
    def get_db_manager(self) -> DatabaseManager:
        """
        Get the database manager instance.
        
        Returns:
            DatabaseManager instance
        """
        return self.db_manager