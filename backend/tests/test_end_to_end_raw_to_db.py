import pytest
import json
import os
import tempfile
from datetime import datetime

# Add the project root to the path to handle imports properly
import pathlib
import sys
sys.path.append(str(pathlib.Path(__file__).parent.parent.parent))

from backend.parsing.json_parser import parse_json_file
from backend.parsing.enrichment_extractor import extract_orders_from_event
from backend.parsing.orderbook_constructor import OrderbookConstructor


def test_end_to_end_raw_to_db():
    """End-to-end test: import raw data to database and verify content."""

    # Use the actual mock raw data file
    raw_data_path = "../../../mock/raw_data.json"  # Adjusted path to access the mock directory

    # Check if the file exists first
    if not os.path.exists(raw_data_path):
        print(f"Warning: Raw data file not found at {raw_data_path}, creating minimal test data")
        # Create a temporary test JSON file with sample data
        test_data = [
            None,
            None,
            {
                "@type": "CONTENT_EVENT",
                "roomId": "PCHAT-0x10000028AA4FC",
                "eventId": "3c0d2db1-f131-4f93-a29e-aab57f53ad31",
                "participants": [
                    {
                        "uuid": 32727009,
                        "firmId": 3673,
                        "firstName": "CARINE",
                        "lastName": "JASSAUD",
                        "fullName": "CARINE JASSAUD",
                        "login": "cjassaud25",
                        "firmName": "CANTOR FITZGERALD LP"
                    }
                ],
                "trigger": "MANUAL_SEND_TO_INTERNAL",
                "enrichments": [
                    {
                        "instrument": {
                            "underlying": {
                                "ticker": "SX5E",
                                "yellow_key": "Index",
                                "figi": "BBG000P5MYD7"
                            },
                            "strategy": "CALL_SPREAD",
                            "legs": [
                                {
                                    "type": "CALL",
                                    "expiration_date": {
                                        "text": "MARCH26",
                                        "value": "03/2026"
                                    },
                                    "strike_price": 5800,
                                    "side": "BUY",
                                    "linked_security": {
                                        "figi": "BBG01LLPK1K6",
                                        "security_description": "SX5E 03/20/26 C5800"
                                    }
                                },
                                {
                                    "type": "CALL",
                                    "expiration_date": {
                                        "text": "MARCH26",
                                        "value": "03/2026"
                                    },
                                    "strike_price": 6000,
                                    "side": "SELL",
                                    "linked_security": {
                                        "figi": "BBG01FFS5BD3",
                                        "security_description": "SX5E 03/20/26 C6000"
                                    }
                                }
                            ],
                            "confidence_type": "MACHINE"
                        },
                        "quote": {
                            "reference_price": 5800,
                            "bid_price": 212.5,
                            "ask_price": 213.0,
                            "confidence_type": "MACHINE"
                        },
                        "side": {
                            "side": "TWO-SIDED",
                            "confidence_type": "MACHINE"
                        },
                        "@type": "option"
                    }
                ],
                "messages": [
                    {
                        "message": "SX5E MARCH26 5800/6000 CS REF 5800\\nTAILLE 1500 LOTS\\ndelta 16",
                        "timestamp": "2025-11-12T14:49:34.788000+00:00",
                        "microTimestamp": 1762958974788000,
                        "sender": {
                            "uuid": 32727009,
                            "firmId": 3673,
                            "firstName": "CARINE",
                            "lastName": "JASSAUD",
                            "fullName": "CARINE JASSAUD",
                            "login": "cjassaud25",
                            "firmName": "CANTOR FITZGERALD LP"
                        }
                    }
                ],
                "requester": {},
                "requestTimestamp": 1762960770873000,
                "roomName": "INDEX CYRIL"
            },
            {
                "@type": "CONTENT_EVENT",
                "roomId": "PCHAT-0x100000292CAFB",
                "eventId": "d14afe11-cd9e-4394-8794-a76b3e8241bc",
                "participants": [
                    {
                        "uuid": 32354142,
                        "firmId": 3673,
                        "firstName": "PABLO",
                        "lastName": "MUGNIER-JACOB",
                        "fullName": "PABLO MUGNIER-JACOB",
                        "login": "pmugnier-jac",
                        "firmName": "CANTOR FITZGERALD LP"
                    }
                ],
                "trigger": "MANUAL_SEND_TO_INTERNAL",
                "enrichments": [
                    {
                        "instrument": {
                            "underlying": {
                                "ticker": "SX5E",
                                "yellow_key": "Index",
                                "figi": "BBG000P5MYD7"
                            },
                            "strategy": "SYNTHETIC",
                            "legs": [
                                {
                                    "type": "PUT",
                                    "expiration_date": {
                                        "text": "Nov25",
                                        "value": "11/2025"
                                    },
                                    "strike_price": 5800,
                                    "side": "SELL",
                                    "linked_security": {
                                        "figi": "BBG01QFVCH05",
                                        "security_description": "SX5E 11/21/25 P5800"
                                    }
                                },
                                {
                                    "type": "CALL",
                                    "expiration_date": {
                                        "text": "Nov25",
                                        "value": "11/2025"
                                    },
                                    "strike_price": 5800,
                                    "side": "BUY",
                                    "linked_security": {
                                        "figi": "BBG01QFVCG89",
                                        "security_description": "SX5E 11/21/25 C5800"
                                    }
                                }
                            ],
                            "confidence_type": "MACHINE"
                        },
                        "quote": {
                            "reference_price": 5800,
                            "bid_price": 2.25,
                            "ask_price": 2.75,
                            "confidence_type": "MACHINE"
                        },
                        "side": {
                            "side": "TWO-SIDED",
                            "confidence_type": "MACHINE"
                        },
                        "@type": "option"
                    }
                ],
                "messages": [
                    {
                        "message": "SX5E Nov25 5800 Synth (5800) 2.25/2.75",
                        "timestamp": "2025-11-13T08:31:44.582000+00:00",
                        "microTimestamp": 1763022704582000,
                        "sender": {
                            "uuid": 32354142,
                            "firmId": 3673,
                            "firstName": "PABLO",
                            "lastName": "MUGNIER-JACOB",
                            "fullName": "PABLO MUGNIER-JACOB",
                            "login": "pmugnier-jac",
                            "firmName": "CANTOR FITZGERALD LP"
                        }
                    }
                ],
                "requester": {},
                "requestTimestamp": 1763054526343000,
                "roomName": "BGC - Delta1 - Unicredit"
            }
        ]

        # Write test data to a temporary file
        raw_data_path = "test_temp_raw_data.json"
        with open(raw_data_path, 'w') as f:
            json.dump(test_data, f)
        temp_file_created = True
    else:
        temp_file_created = False

    # Create a temporary database file
    temp_db_fd, temp_db_path = tempfile.mkstemp(suffix='.db')
    os.close(temp_db_fd)  # Close the file descriptor

    try:
        # Step 1: Parse JSON file
        content_events = parse_json_file(raw_data_path)
        print(f"✓ Parsed {len(content_events)} content events from raw data")

        # Step 2: Extract orders from events
        all_parsed_orders = []
        events_with_instruments = 0
        for event in content_events:
            parsed_orders = extract_orders_from_event(event)
            if len(parsed_orders) > 0:
                events_with_instruments += 1
            all_parsed_orders.extend(parsed_orders)

        print(f"✓ Extracted {len(all_parsed_orders)} orders from {events_with_instruments} events with instrument enrichments")

        # Should have at least some orders if using the real data
        if not temp_file_created:
            assert len(all_parsed_orders) > 0, f"Expected at least some orders from real data, got {len(all_parsed_orders)}"
        else:
            assert len(all_parsed_orders) == 2, f"Expected 2 parsed orders from test data, got {len(all_parsed_orders)}"

        # Step 3: Insert orders to database
        constructor = OrderbookConstructor(temp_db_path)
        inserted_count = constructor.insert_parsed_orders(all_parsed_orders)

        if not temp_file_created:
            assert inserted_count > 0, f"Expected to insert at least some orders, inserted {inserted_count}"
        else:
            assert inserted_count == 2, f"Expected to insert 2 orders, inserted {inserted_count}"

        print(f"✓ Successfully inserted {inserted_count} orders into database")

        # Step 4: Verify database content
        db_manager = constructor.get_db_manager()
        total_orders = db_manager.get_order_count()
        assert total_orders == inserted_count, f"Expected {inserted_count} orders in DB, found {total_orders}"

        print(f"✓ Database contains {total_orders} orders")

        # If using real data, run more comprehensive checks
        if not temp_file_created:
            # Check for specific instruments in the real data
            sx5e_orders = db_manager.query_orders_by_underlying("SX5E")
            print(f"✓ Found {len(sx5e_orders)} SX5E orders in database")

            # Just verify we have some SX5E orders if using real data
            if len(sx5e_orders) > 0:
                # Check that fields are properly populated
                sample_order = sx5e_orders[0]
                assert sample_order.underlying_ticker == "SX5E"
                assert sample_order.strategy is not None  # Should have a strategy
                print(f"  Sample order - Strategy: {sample_order.strategy}, Ref Price: {sample_order.ref_price}")
        else:
            # For test data, verify specific values
            # Query orders by strategy
            cs_orders = db_manager.query_orders_by_strategy("CALL_SPREAD")
            synth_orders = db_manager.query_orders_by_strategy("SYNTHETIC")

            assert len(cs_orders) == 1, f"Expected 1 CALL_SPREAD order, found {len(cs_orders)}"
            assert len(synth_orders) == 1, f"Expected 1 SYNTHETIC order, found {len(synth_orders)}"

            # Verify specific values for the CALL_SPREAD order
            cs_order = cs_orders[0]
            assert cs_order.underlying_ticker == "SX5E"
            assert cs_order.strategy == "CALL_SPREAD"
            assert cs_order.bid == 212.5
            assert cs_order.ask == 213.0
            assert cs_order.ref_price == 5800
            assert cs_order.trader_last_name == "JASSAUD"
            assert cs_order.trader_firm_name == "CANTOR FITZGERALD LP"
            assert "SX5E MARCH26 5800/6000" in cs_order.raw_message
            assert cs_order.figi_main is not None  # Should have the main FIGI
            assert cs_order.legs_json is not None  # Should have legs JSON data

            # Verify specific values for the SYNTHETIC order
            synth_order = synth_orders[0]
            assert synth_order.underlying_ticker == "SX5E"
            assert synth_order.strategy == "SYNTHETIC"
            assert synth_order.bid == 2.25
            assert synth_order.ask == 2.75
            assert synth_order.ref_price == 5800
            assert synth_order.trader_last_name == "MUGNIER-JACOB"
            assert synth_order.trader_firm_name == "CANTOR FITZGERALD LP"
            assert "SX5E Nov25 5800 Synth" in synth_order.raw_message
            assert synth_order.figi_main is not None  # Should have the main FIGI
            assert synth_order.legs_json is not None  # Should have legs JSON data

        print("✓ End-to-end raw to DB test passed")

    finally:
        # Clean up temporary files
        if temp_file_created and os.path.exists(raw_data_path):
            os.remove(raw_data_path)
        if os.path.exists(temp_db_path):
            os.remove(temp_db_path)


if __name__ == "__main__":
    test_end_to_end_raw_to_db()
    print("End-to-end test passed!")