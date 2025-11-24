# Bloomberg Orderbook Processing Pipeline

This project implements a new architecture for processing Bloomberg raw data from IB Connect to create a structured orderbook in SQLite format.

## Architecture Overview

The system consists of the following components:

### Core Files
- `backend/parsing/json_parser.py` - Loads and parses raw_data.json, handles null values, returns ContentEvent objects
- `backend/parsing/enrichment_extractor.py` - Contains ParsedOrder dataclass and extract_orders_from_event() function
- `backend/parsing/orderbook_constructor.py` - Inserts ParsedOrder objects to the database
- `backend/models/models.py` - SQLAlchemy OrderEvent model with the target schema
- `backend/db/database.py` - SQLite database operations
- `backend/scripts/import_raw.py` - CLI script to run the full pipeline
- `backend/tests/test_parsing_raw_data.py` - Tests for parsing functionality
- `backend/tests/test_end_to_end_raw_to_db.py` - End-to-end tests

### Schema
The orderbook table includes the following columns:

- **trade_id**: Event identifier (eventId)
- **room_id**: Event roomId
- **room_name**: Event roomName
- **timestamp**: Message timestamp (with fallback to requestTimestamp)
- **underlying_ticker**: From enrichment.instrument.underlying.ticker
- **underlying_yellow_key**: From enrichment.instrument.underlying.yellow_key
- **underlying_figi**: From enrichment.instrument.underlying.figi
- **strategy**: From enrichment.instrument.strategy
- **instrument_type**: Derived from enrichment @type (option, equity_cash, etc.)
- **side**: From enrichment.side.side
- **order_type**: DEALER or IDB_DEFAULT based on message content
- **bid, ask, ref_price**: From enrichment.quote
- **bid_size, ask_size**: NULL in V1 (reserved for future Bloomberg data)
- **delta_buyer, delta_seller**: NULL in V1 (reserved for future Bloomberg data)
- **trader details**: From message.sender (uuid, names, login, firm)
- **raw_message**: Original message text
- **figi_main**: Main FIGI from underlying or first leg
- **legs_json**: JSON serialized instrument legs for multi-leg strategies

## Data Source

The system processes `mock/raw_data.json` which contains Bloomberg CONTENT_EVENT objects with:
- roomId, roomName, eventId, requestTimestamp, participants
- enrichments array with instrument data (underlying, strategy, legs, quotes, etc.)
- messages array with message content, timestamps, and sender info

## Processing Rules

1. Only process objects with `@type == "CONTENT_EVENT"`
2. Ignore events without instrument enrichments (option, equity, fixed-income, etc.)
3. For each instrument enrichment, create one orderbook entry
4. Extract financial structure directly from Bloomberg enrichments (no regex parsing)
5. Select main message based on:
   - Prefer messages containing underlying ticker + price structure
   - Fallback to last message in event
6. Use message for timestamp, raw_message, and trader information
7. Only populate size/delta fields if Bloomberg provides them in enrichments

## Usage

### Command Line
```bash
python -m backend.scripts.import_raw /path/to/raw_data.json /path/to/output.db
```

### Output
- Creates SQLite database with processed orderbook data
- All fields populated from Bloomberg enrichments where available
- Proper handling of multi-leg strategies with JSON legs
- Accurate timestamps and trader attribution

## Results

When processing the sample data, the system extracted:
- 71 order entries from 121 content events
- Multiple strategies: CALL_SPREAD, SYNTHETIC, PUT, STRADDLE, etc.
- Multiple underlying assets: SX5E, FTSE, NVDA, SMI, etc.
- Full trader attribution and message context preserved

## Advanced Features

### Interactive Orderbook Analyzer
A new interactive tool provides:
- Filter by trader, underlying, strategy, or firm
- Sort by any column (price, timestamp, etc.)
- View trader activity and order history
- Generate summary statistics by trader/underlying/strategy
- Export filtered data to CSV
- Analyze specific trading patterns

### Web-Based Visual Interface (NEW!)
A modern, intuitive web interface for data exploration:
- **Visual Filtering**: Intuitive dropdowns, sliders, and toggle switches
- **Real-time Visualization**: Charts, heatmaps, and order book displays
- **Interactive Sorting**: Click to sort by any column
- **Dashboard View**: Real-time statistics and summaries
- **Export Functionality**: One-click CSV exports
- **No SQL Required**: All operations through a clean user interface

![Orderbook Explorer Interface](interface-preview.png)

### Enhanced User Experience
- **Trader-focused views**: See all orders by a specific trader
- **Underlying analysis**: View all activity for a specific underlying asset
- **Strategy evolution**: Track how a trader's strategy evolves over time
- **Performance metrics**: View spreads, pricing patterns, and activity trends
- **Visualizable data**: Export to CSV for external analysis tools
- **Intuitive Web Interface**: No technical knowledge required

### Test Suite
Comprehensive testing system with:
- Basic functionality tests
- Sorting and filtering validation
- Performance benchmarks
- Data quality checks
- CSV export verification
- Interactive demo

Run the test suite:
```bash
python test_suite.py
```

### Export to CSV
```bash
python export_to_csv.py
```

### Interactive Analysis
```bash
python orderbook_analyzer.py --db your_orderbook.db
```

### Web Interface
Start the intuitive web interface:
```bash
./start_server.sh
```