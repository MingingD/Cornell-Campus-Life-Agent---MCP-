"""
Integration-style tests for Google Calendar MCP tools (mocked Google API).

These tests mirror the structure of the Cornell Gym / Cornell Eateries MCP tests,
but use mocks instead of real Google Calendar HTTP calls.
"""

import pytest
from unittest.mock import patch, MagicMock

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import calendar_server # your MCP server module


@pytest.mark.asyncio
@pytest.mark.unit
async def test_list_events_with_results():
    """list_events() should format upcoming events when the API returns items."""
    fake_events = {
        "items": [
            {
                "summary": "Test Meeting",
                "start": {"dateTime": "2025-02-03T19:30:00-05:00"},
                "end": {"dateTime": "2025-02-03T20:00:00-05:00"},
            },
            {
                # All-day event uses 'date'
                "summary": "All Day Event",
                "start": {"date": "2025-02-04"},
                "end": {"date": "2025-02-05"},
            },
        ]
    }

    mock_service = MagicMock()
    mock_service.events.return_value.list.return_value.execute.return_value = fake_events

    with patch.object(calendar_server, "get_service", return_value=mock_service):
        result = await calendar_server.list_events(max_results=5)

    # MCP text array contract
    assert isinstance(result, list)
    assert result[0]["type"] == "text"
    text = result[0]["text"]

    # Each event appears in the text
    assert "Test Meeting" in text
    assert "All Day Event" in text
    assert "2025-02-03T19:30:00-05:00" in text
    assert "2025-02-04" in text  # all-day date


@pytest.mark.asyncio
@pytest.mark.unit
async def test_list_events_no_results():
    """list_events() should return a friendly message when there are no upcoming events."""
    fake_events = {"items": []}

    mock_service = MagicMock()
    mock_service.events.return_value.list.return_value.execute.return_value = fake_events

    with patch.object(calendar_server, "get_service", return_value=mock_service):
        result = await calendar_server.list_events(max_results=5)

    assert isinstance(result, list)
    assert result[0]["type"] == "text"
    assert "No upcoming events found" in result[0]["text"]


@pytest.mark.asyncio
@pytest.mark.unit
async def test_create_event_success():
    """create_event() should call the Google API and return a success message."""
    mock_service = MagicMock()
    mock_service.events.return_value.insert.return_value.execute.return_value = {
        "id": "abc123",
        "htmlLink": "https://calendar.google.com/event?eid=abc123",
        "summary": "My Event",
    }

    with patch.object(calendar_server, "get_service", return_value=mock_service):
        result = await calendar_server.create_event(
            title="My Event",
            start="2025-02-03T19:30:00-05:00",
            end="2025-02-03T20:00:00-05:00",
            description="Test description",
        )

    assert isinstance(result, list)
    assert result[0]["type"] == "text"
    text = result[0]["text"]
    assert "✅ Event created" in text
    assert "https://calendar.google.com/event?eid=abc123" in text

    # Verify payload structure
    insert_call = mock_service.events.return_value.insert
    assert insert_call.called
    _, kwargs = insert_call.call_args
    assert kwargs["calendarId"] == "primary"
    body = kwargs["body"]
    assert body["summary"] == "My Event"
    assert body["description"] == "Test description"
    assert body["start"]["dateTime"] == "2025-02-03T19:30:00-05:00"
    assert body["end"]["dateTime"] == "2025-02-03T20:00:00-05:00"
    assert body["start"]["timeZone"] == "America/New_York"
    assert body["end"]["timeZone"] == "America/New_York"


@pytest.mark.unit
def test_delete_event_by_query_found():
    """
    delete_event_by_query() should delete the first matching event
    and return a confirmation string.
    """
    fake_events = {
        "items": [
            {
                "id": "event-1",
                "summary": "Standup",
                "start": {"dateTime": "2025-02-03T09:00:00-05:00"},
            },
            {
                "id": "event-2",
                "summary": "Team Standup Extended",
                "start": {"dateTime": "2025-02-03T10:00:00-05:00"},
            },
        ]
    }

    mock_service = MagicMock()
    mock_service.events.return_value.list.return_value.execute.return_value = fake_events

    with patch.object(calendar_server, "get_service", return_value=mock_service):
        message = calendar_server.delete_event_by_query(title="standup")

    # Should delete the first match
    delete_call = mock_service.events.return_value.delete
    delete_call.assert_called_once_with(calendarId="primary", eventId="event-1")

    assert "Deleted:" in message
    assert "Standup" in message


@pytest.mark.unit
def test_delete_event_by_query_no_match():
    """delete_event_by_query() should return a helpful message when no event is found."""
    fake_events = {"items": []}

    mock_service = MagicMock()
    mock_service.events.return_value.list.return_value.execute.return_value = fake_events

    with patch.object(calendar_server, "get_service", return_value=mock_service):
        message = calendar_server.delete_event_by_query(title="does-not-exist")

    assert "No matching event found" in message


@pytest.mark.unit
def test_update_event_by_id_success():
    """update_event() should update an event when given an explicit event_id."""
    existing_event = {
        "id": "abc123",
        "summary": "Old Title",
        "description": "Old description",
        "start": {"dateTime": "2025-02-03T19:30:00-05:00", "timeZone": "America/New_York"},
        "end": {"dateTime": "2025-02-03T20:00:00-05:00", "timeZone": "America/New_York"},
    }
    updated_event = {
        **existing_event,
        "summary": "New Title",
        "description": "New description",
    }

    mock_service = MagicMock()
    mock_service.events.return_value.get.return_value.execute.return_value = existing_event
    mock_service.events.return_value.update.return_value.execute.return_value = updated_event

    with patch.object(calendar_server, "get_service", return_value=mock_service):
        message = calendar_server.update_event(
            event_id="abc123",
            new_title="New Title",
            new_description="New description",
        )

    update_call = mock_service.events.return_value.update
    assert update_call.called
    _, kwargs = update_call.call_args
    assert kwargs["calendarId"] == "primary"
    assert kwargs["eventId"] == "abc123"

    assert "✅ Event updated" in message
    assert "New Title" in message


@pytest.mark.unit
def test_update_event_by_title_no_match():
    """update_event() should return a clear message when no matching event is found."""
    fake_events = {"items": []}

    mock_service = MagicMock()
    mock_service.events.return_value.list.return_value.execute.return_value = fake_events

    with patch.object(calendar_server, "get_service", return_value=mock_service):
        msg = calendar_server.update_event(
            title="nonexistent",
            new_title="New Title",
        )

    assert "No matching upcoming event found" in msg
