import pytest
import json
import os
from datetime import datetime

# Add the project root to the path to handle imports properly
import pathlib
import sys
sys.path.append(str(pathlib.Path(__file__).parent.parent.parent))

from backend.parsing.json_parser import parse_json_file, parse_content_event
from backend.parsing.enrichment_extractor import extract_orders_from_event, select_main_message


def test_parsing_raw_data():
    """Test that we correctly parse raw data and filter events."""
    # Use the actual mock raw data file
    raw_data_path = "../../../mock/raw_data.json"  # Adjusted path to access the mock directory

    # Check if the file exists first
    if not os.path.exists(raw_data_path):
        print(f"Warning: Raw data file not found at {raw_data_path}, creating minimal test data")
        # Create a temporary test JSON file with sample data similar to the provided example
        test_data = [
            None,
            None,
            {
                "@type": "CONTENT_EVENT",
                "roomId": "PCHAT-0x10000028AA4FC",
                "eventId": "3c0d2db1-f131-4f93-a29e-aab57f53ad31",
                "participants": [],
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
                                }
                            ],
                            "confidence_type": "MACHINE"
                        },
                        "quote": {
                            "reference_price": 5800,
                            "confidence_type": "MACHINE"
                        },
                        "@type": "option"
                    }
                ],
                "messages": [
                    {
                        "message": "SX5E MARCH26 5800/6000 CS REF 5800",
                        "timestamp": "2025-11-12T14:49:34.788000+00:00",
                        "sender": {
                            "uuid": 32727009,
                            "firstName": "CARINE",
                            "lastName": "JASSAUD",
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
                "roomId": "PCHAT-0x1000002A87ED6",
                "eventId": "72113730-bfcb-46ca-b822-9b7d2f2574f1",
                "participants": [],
                "trigger": "MANUAL_SEND_TO_INTERNAL",
                "enrichments": [],  # No instrument enrichments
                "messages": [
                    {
                        "message": "Message without instrument",
                        "timestamp": "2025-11-12T15:29:43.607000+00:00",
                        "sender": {
                            "uuid": 32894034,
                            "firstName": "ETIENNE",
                            "lastName": "SULTAN",
                            "login": "esultan6",
                            "firmName": "CANTOR FITZGERALD LP"
                        }
                    }
                ],
                "requester": {},
                "requestTimestamp": 1762961437591000,
                "roomName": "ETIENNE SULTAN"
            },
            {
                "@type": "SOME_OTHER_EVENT",  # Should be ignored
                "someField": "someValue"
            }
        ]

        # Write test data to a temporary file
        raw_data_path = "test_raw_data.json"
        with open(raw_data_path, 'w') as f:
            json.dump(test_data, f)
        temp_file_created = True
    else:
        temp_file_created = False

    try:
        # Test that only CONTENT_EVENT objects with instrument enrichments are processed
        content_events = parse_json_file(raw_data_path)

        # Count events with and without instrument enrichments
        events_with_instruments = 0
        events_without_instruments = 0

        for event in content_events:
            instrument_enrichments = [e for e in event.enrichments
                                      if e.get('@type') in ['option', 'equity', 'fixed_income', 'bond']]
            if instrument_enrichments:
                events_with_instruments += 1
            else:
                events_without_instruments += 1

        # We should have at least some events with instrument enrichments (if using real data)
        # Or exactly 1 with instrument enrichment and 1 without from our test data
        if not temp_file_created:
            assert events_with_instruments > 0, f"Expected at least 1 event with instrument enrichments, found {events_with_instruments}"
        else:
            assert events_with_instruments == 1, f"Expected 1 event with instrument enrichments, found {events_with_instruments}"
            assert events_without_instruments == 1, f"Expected 1 event without instrument enrichments, found {events_without_instruments}"

        # Test extraction of orders from all events
        total_orders = 0
        for event in content_events:
            orders = extract_orders_from_event(event)
            total_orders += len(orders)

            # If this is our test event with instrument enrichments, verify specific values
            if event.event_id == "3c0d2db1-f131-4f93-a29e-aab57f53ad31" and temp_file_created:
                assert len(orders) == 1  # One instrument enrichment should produce one order
                order = orders[0]
                assert order.underlying_ticker == "SX5E"
                assert order.strategy == "CALL_SPREAD"
                assert order.ref_price == 5800
                assert order.trader_last_name == "JASSAUD"
                assert "SX5E MARCH26 5800/6000 CS REF 5800" in order.raw_message

        print(f"✓ Parsing raw data test passed - processed {len(content_events)} events, extracted {total_orders} orders")

    finally:
        # Clean up test file if we created it
        if temp_file_created and os.path.exists(raw_data_path):
            os.remove(raw_data_path)


def test_select_main_message():
    """Test the logic for selecting the main message."""
    messages = [
        {
            "message": "Good morning!",
            "timestamp": "2025-11-13T08:25:39.213000+00:00",
            "sender": {"uuid": 32354142}
        },
        {
            "message": "SX5E Nov25 5800 Synth (5800) 2.25/2.75",
            "timestamp": "2025-11-13T08:31:44.582000+00:00",
            "sender": {"uuid": 32354142}
        },
        {
            "message": "Buon giorno",
            "timestamp": "2025-11-13T08:32:27.363000+00:00",
            "sender": {"uuid": 32727009}
        }
    ]
    
    # Mock enrichment with SX5E ticker
    enrichment = {
        "instrument": {
            "underlying": {
                "ticker": "SX5E"
            }
        }
    }
    
    main_message = select_main_message(messages, enrichment)
    
    # Should select the message containing "SX5E" and price structure "2.25/2.75"
    assert "SX5E" in main_message['message'].upper()
    assert "2.25/2.75" in main_message['message']
    assert main_message['timestamp'] == "2025-11-13T08:31:44.582000+00:00"
    
    # Test case where no ticker is found in messages
    enrichment_no_ticker = {
        "instrument": {
            "underlying": {
                "ticker": "NONEXISTENT"
            }
        }
    }
    
    main_message = select_main_message(messages, enrichment_no_ticker)
    # Should select the last message when no ticker is found
    assert main_message['message'] == "Buon giorno"
    
    print("✓ Select main message test passed")


if __name__ == "__main__":
    test_parsing_raw_data()
    test_select_main_message()
    print("All parsing tests passed!")