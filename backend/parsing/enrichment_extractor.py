import json
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from datetime import datetime

# Add the project root to the path to handle imports properly
import pathlib
import sys
sys.path.append(str(pathlib.Path(__file__).parent.parent.parent))

from backend.parsing.json_parser import ContentEvent


def generate_strategy_signature(strategy: str, underlying: str, legs: List[Dict[str, Any]]) -> str:
    """
    Generate a unique strategy signature based on strategy type, underlying, expiry, strikes, sides, and option types

    Args:
        strategy: The strategy type (e.g., 'CALL_SPREAD', 'STRADDLE', 'STRANGLE')
        underlying: The underlying ticker
        legs: List of leg dictionaries from the instrument

    Returns:
        Unique strategy signature in format: STRATEGY|UNDERLYING|EXPIRY|STRIKES|SIDES|OPTION_TYPES
    """
    if not legs:
        return strategy

    # Extract information from legs
    strikes = []
    sides = []
    option_types = []
    expiry = None

    for leg in legs:
        # Get strike price directly from leg
        strike = leg.get('strike_price')
        if strike is not None:
            strikes.append(str(strike))

        # Get option type from leg (not from linked_security.security)
        option_type = leg.get('type', '').upper()
        option_types.append(option_type if option_type else 'N/A')

        # Get expiry date from leg
        leg_expiry = leg.get('expiration_date')
        if leg_expiry:
            # Extract the value if it's a dict with a 'value' field
            if isinstance(leg_expiry, dict) and 'value' in leg_expiry:
                expiry = leg_expiry['value']
            elif isinstance(leg_expiry, str):
                expiry = leg_expiry
            # If not set yet, use the leg_expiry as string

        # Get side for this leg
        leg_side = leg.get('side', '').upper()
        if not leg_side:
            # Try to get side from enrichment if not in leg
            leg_side = 'BUY'  # Default to BUY if not specified
        sides.append(leg_side)

    # Create strikes representation
    if len(strikes) == 1:
        # For single strike strategies like straddle
        strikes_str = strikes[0]
    elif len(strikes) == 2:
        # For two-leg strategies like spreads/strangles
        strikes_str = f"{strikes[0]}-{strikes[1]}"
    else:
        # For complex strategies, join all strikes
        strikes_str = '-'.join(strikes)

    # Create sides representation
    sides_str = '-'.join(sides) if sides else 'UNKNOWN'

    # Create option types representation
    option_types_str = '-'.join(option_types) if option_types else 'UNKNOWN'

    # Default expiry if not found
    if not expiry:
        expiry = 'UNKNOWN'

    # Create the signature
    signature = f"{strategy}|{underlying}|{expiry}|{strikes_str}|{sides_str}|{option_types_str}"
    return signature


@dataclass
class ParsedOrder:
    """Dataclass that maps 1-to-1 to the OrderEvent model"""
    # Primary identifier
    trade_id: str

    # Room information
    room_id: Optional[str]
    room_name: Optional[str]

    # Timestamp - from message or fallback to requestTimestamp
    timestamp: Optional[datetime]

    # Underlying instrument information
    underlying_ticker: Optional[str]
    underlying_yellow_key: Optional[str]
    underlying_figi: Optional[str]

    # Strategy and type information
    strategy: Optional[str]
    strategy_signature: Optional[str]  # Unique signature for the strategy
    instrument_type: Optional[str]

    # Trading information
    side: Optional[str]
    order_type: Optional[str]  # DEALER or IDB_DEFAULT

    # Pricing information
    bid: Optional[float]
    ask: Optional[float]
    ref_price: Optional[float]

    # Size information (NULL in V1, filled when Bloomberg provides it)
    bid_size: Optional[float]  # NULL in V1
    ask_size: Optional[float]  # NULL in V1

    # Delta information (reserved for later)
    delta_buyer: Optional[float]  # NULL in V1
    delta_seller: Optional[float]  # NULL in V1

    # Trader information
    trader_uuid: Optional[str]
    trader_first_name: Optional[str]
    trader_last_name: Optional[str]
    trader_login: Optional[str]
    trader_firm_name: Optional[str]

    # Raw message
    raw_message: Optional[str]

    # FIGI and legs information
    figi_main: Optional[str]
    legs_json: Optional[str]  # JSON serialized instrument.legs


def extract_orders_from_event(content_event: ContentEvent) -> List[ParsedOrder]:
    """
    Extract order information from a CONTENT_EVENT based on Bloomberg enrichments.

    Args:
        content_event: The parsed ContentEvent object

    Returns:
        List of ParsedOrder objects
    """
    orders = []

    # Only process events that have instrument enrichments
    instrument_enrichments = [e for e in content_event.enrichments
                              if e.get('@type') in ['option', 'equity', 'fixed_income', 'bond']]

    if not instrument_enrichments:
        return orders  # Skip events without instrument enrichments

    for enrichment in instrument_enrichments:
        # Find the appropriate message for this enrichment based on the rules
        main_message = select_main_message(content_event.messages, enrichment)

        # Create a ParsedOrder from the enrichment and selected message
        order = create_parsed_order(content_event, enrichment, main_message)
        orders.append(order)

    return orders


def select_main_message(messages: List[Dict[str, Any]], enrichment: Dict[str, Any]) -> Dict[str, Any]:
    """
    Select the main message based on the rules:
    - If a message contains the underlying ticker and a structure of prices, pick it
    - Otherwise, pick the last message in the event

    Args:
        messages: List of messages in the event
        enrichment: The instrument enrichment being processed

    Returns:
        The selected message dictionary
    """
    if not messages:
        return {}

    # Get the underlying ticker from the enrichment
    underlying = enrichment.get('instrument', {}).get('underlying', {})
    ticker = underlying.get('ticker', '')

    if not ticker:
        # If no ticker in enrichment, return the last message
        return messages[-1]

    # Look for a message containing the ticker and price information
    for message in messages:
        message_text = message.get('message', '').upper()

        # Check if message contains the ticker
        if ticker.upper() in message_text:
            # Check for price structure (bid/ask or single price)
            # Look for patterns like "number-number" (bid/ask) or "number" followed by relevant keywords
            import re
            # Pattern for potential bid/ask or price information
            price_pattern = r'(\d+\.?\d*)[^\w\s](\d+\.?\d*)|(\d+\.?\d*)\s*(?:CALL|PUT|STRAD|BID|ASK|TRADES|SHOWING)'
            if re.search(price_pattern, message_text, re.IGNORECASE):
                return message

    # If no message with ticker and price structure found, return the last message
    return messages[-1]


def create_parsed_order(content_event: ContentEvent, enrichment: Dict[str, Any],
                       main_message: Dict[str, Any]) -> ParsedOrder:
    """
    Create a ParsedOrder from the enrichment and selected message.

    Args:
        content_event: The ContentEvent being processed
        enrichment: The instrument enrichment
        main_message: The selected main message

    Returns:
        ParsedOrder object
    """
    instrument = enrichment.get('instrument', {})
    quote = enrichment.get('quote', {})
    side_info = enrichment.get('side', {})

    # Determine instrument type based on enrichment @type
    enrichment_type = enrichment.get('@type', '').upper()
    if enrichment_type == 'OPTION':
        instrument_type = 'option'
    elif enrichment_type == 'EQUITY':
        instrument_type = 'equity_cash'
    elif enrichment_type == 'FIXED_INCOME':
        instrument_type = 'fixed_income'
    elif enrichment_type == 'BOND':
        instrument_type = 'bond'
    else:
        instrument_type = enrichment_type.lower()

    # Determine order_type based on message content
    message_text = main_message.get('message', '').upper()
    order_type = 'DEALER' if 'DEALER' in message_text else 'IDB_DEFAULT'

    # Get timestamp - from main message or fallback to requestTimestamp
    timestamp = None
    if main_message.get('timestamp'):
        try:
            timestamp_str = main_message['timestamp']
            # Handle ISO format timestamp
            timestamp = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
        except ValueError:
            # If timestamp parsing fails, leave as None and it will fallback below
            timestamp = None

    # Fallback to requestTimestamp if needed
    if timestamp is None:
        if content_event.request_timestamp:
            # Convert microsecond timestamp to datetime
            # request_timestamp is in microseconds (based on example)
            timestamp = datetime.fromtimestamp(content_event.request_timestamp / 1000000)

    # Serialize legs to JSON
    legs_json = None
    legs = instrument.get('legs')
    if legs:
        legs_json = json.dumps(legs)

    # Get main FIGI (from underlying or first leg)
    figi_main = instrument.get('underlying', {}).get('figi')
    if not figi_main and legs and len(legs) > 0:
        figi_main = legs[0].get('linked_security', {}).get('figi')

    # Get trader information from the main message sender
    sender = main_message.get('sender', {})

    # Generate strategy signature
    underlying_ticker = instrument.get('underlying', {}).get('ticker', '')
    strategy = instrument.get('strategy', '')
    legs = instrument.get('legs', [])
    strategy_signature = generate_strategy_signature(strategy, underlying_ticker, legs)

    return ParsedOrder(
        # Primary identifier
        trade_id=content_event.event_id,

        # Room information
        room_id=content_event.room_id,
        room_name=content_event.room_name,

        # Timestamp
        timestamp=timestamp,

        # Underlying instrument information
        underlying_ticker=underlying_ticker,
        underlying_yellow_key=instrument.get('underlying', {}).get('yellow_key'),
        underlying_figi=instrument.get('underlying', {}).get('figi'),

        # Strategy and type information
        strategy=strategy,
        strategy_signature=strategy_signature,
        instrument_type=instrument_type,

        # Trading information
        side=side_info.get('side'),
        order_type=order_type,

        # Pricing information
        bid=quote.get('bid_price'),
        ask=quote.get('ask_price'),
        ref_price=quote.get('reference_price'),

        # Size information (NULL in V1)
        bid_size=None,  # Not provided by Bloomberg in V1
        ask_size=None,  # Not provided by Bloomberg in V1

        # Delta information (reserved for later)
        delta_buyer=None,  # Not provided by Bloomberg in V1
        delta_seller=None,  # Not provided by Bloomberg in V1

        # Trader information
        trader_uuid=sender.get('uuid'),
        trader_first_name=sender.get('firstName'),
        trader_last_name=sender.get('lastName'),
        trader_login=sender.get('login'),
        trader_firm_name=sender.get('firmName'),

        # Raw message
        raw_message=main_message.get('message'),

        # FIGI and legs information
        figi_main=figi_main,
        legs_json=legs_json
    )