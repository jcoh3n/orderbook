from sqlalchemy import Column, Integer, String, Float, Text, DateTime
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class OrderEvent(Base):
    __tablename__ = 'orderbook'

    # Primary identifier - using auto-generated ID since one event can have multiple instruments
    id = Column(Integer, primary_key=True, autoincrement=True)
    trade_id = Column(String, nullable=False)  # Not unique since one event can have multiple instruments

    # Room information
    room_id = Column(String, nullable=True)
    room_name = Column(String, nullable=True)

    # Timestamp - from message or fallback to requestTimestamp
    timestamp = Column(DateTime, nullable=True)

    # Underlying instrument information
    underlying_ticker = Column(String, nullable=True)
    underlying_yellow_key = Column(String, nullable=True)
    underlying_figi = Column(String, nullable=True)

    # Strategy and type information
    strategy = Column(String, nullable=True)
    strategy_signature = Column(String, nullable=True)  # Unique signature for the strategy
    instrument_type = Column(String, nullable=True)

    # Trading information
    side = Column(String, nullable=True)
    order_type = Column(String, nullable=True)  # DEALER or IDB_DEFAULT

    # Pricing information
    bid = Column(Float, nullable=True)
    ask = Column(Float, nullable=True)
    ref_price = Column(Float, nullable=True)

    # Size information (NULL in V1, filled when Bloomberg provides it)
    bid_size = Column(Float, nullable=True)  # NULL in V1
    ask_size = Column(Float, nullable=True)  # NULL in V1

    # Delta information (reserved for later)
    delta_buyer = Column(Float, nullable=True)  # NULL in V1
    delta_seller = Column(Float, nullable=True)  # NULL in V1

    # Trader information
    trader_uuid = Column(String, nullable=True)
    trader_first_name = Column(String, nullable=True)
    trader_last_name = Column(String, nullable=True)
    trader_login = Column(String, nullable=True)
    trader_firm_name = Column(String, nullable=True)

    # Raw message
    raw_message = Column(Text, nullable=True)

    # FIGI and legs information
    figi_main = Column(String, nullable=True)
    legs_json = Column(Text, nullable=True)  # JSON serialized instrument.legs