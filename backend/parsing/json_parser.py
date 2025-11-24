import json
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime


@dataclass
class ContentEvent:
    """Represents a CONTENT_EVENT from raw_data.json"""
    room_id: str
    event_id: str
    participants: List[Dict[str, Any]]
    trigger: Optional[str]
    enrichments: List[Dict[str, Any]]
    messages: List[Dict[str, Any]]
    requester: Optional[Dict[str, Any]]
    request_timestamp: int
    room_name: Optional[str]
    backfill_id: Optional[str]
    raw_data: Dict[str, Any]  # Store original data for reference


def load_json_file(file_path: str) -> List[Dict[str, Any]]:
    """
    Load raw_data.json file and handle null values properly.
    
    Args:
        file_path: Path to the JSON file
        
    Returns:
        List of content events
    """
    with open(file_path, 'r', encoding='utf-8') as f:
        raw_data = json.load(f)
    
    # Filter out null values and only keep CONTENT_EVENT objects
    content_events = []
    for item in raw_data:
        if item is not None and isinstance(item, dict) and item.get("@type") == "CONTENT_EVENT":
            content_events.append(item)
    
    return content_events


def parse_content_event(event_data: Dict[str, Any]) -> ContentEvent:
    """
    Parse a single CONTENT_EVENT dictionary into a ContentEvent object.
    
    Args:
        event_data: Raw event data dictionary
        
    Returns:
        Parsed ContentEvent object
    """
    # Convert request_timestamp to integer if it's a string
    request_timestamp = event_data.get("requestTimestamp", 0)
    if isinstance(request_timestamp, str):
        # If it's an ISO format timestamp, parse it
        if "T" in request_timestamp:
            try:
                dt = datetime.fromisoformat(request_timestamp.replace("Z", "+00:00"))
                request_timestamp = int(dt.timestamp() * 1000000)  # microsecond timestamp
            except ValueError:
                request_timestamp = 0
        else:
            try:
                request_timestamp = int(request_timestamp)
            except ValueError:
                request_timestamp = 0
    elif not isinstance(request_timestamp, int):
        request_timestamp = 0
    
    return ContentEvent(
        room_id=event_data.get("roomId", ""),
        event_id=event_data.get("eventId", ""),
        participants=event_data.get("participants", []),
        trigger=event_data.get("trigger"),
        enrichments=event_data.get("enrichments", []),
        messages=event_data.get("messages", []),
        requester=event_data.get("requester"),
        request_timestamp=request_timestamp,
        room_name=event_data.get("roomName"),
        backfill_id=event_data.get("backfillId"),
        raw_data=event_data
    )


def parse_json_file(file_path: str) -> List[ContentEvent]:
    """
    Parse the raw_data.json file into ContentEvent objects.
    
    Args:
        file_path: Path to the JSON file
        
    Returns:
        List of parsed ContentEvent objects
    """
    raw_events = load_json_file(file_path)
    parsed_events = []
    
    for event_data in raw_events:
        if event_data is not None:
            parsed_event = parse_content_event(event_data)
            parsed_events.append(parsed_event)
    
    return parsed_events