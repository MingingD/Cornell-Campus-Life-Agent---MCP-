from mcp.server.fastmcp import FastMCP
from mcp.types import TextContent

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from pathlib import Path
from typing import Optional
from datetime import datetime, timezone

SCOPES = ["https://www.googleapis.com/auth/calendar.events"]

APP_DIR = Path.home() / ".mcp" / "google_calendar"
APP_DIR.mkdir(parents=True, exist_ok=True)

CREDENTIALS_FILE = Path("credentials.json")
TOKEN_FILE = APP_DIR / "token.json"


def get_service():
    creds = None

    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if not creds or not creds.valid:
        flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_FILE), SCOPES)
        creds = flow.run_local_server(prompt="consent", open_browser=True)
        TOKEN_FILE.write_text(creds.to_json())

    return build("calendar", "v3", credentials=creds, cache_discovery=False)


mcp = FastMCP("google-calendar")


@mcp.tool()
async def list_events(max_results: int = 10):
    """List your upcoming Google Calendar events."""
    service = get_service()
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).isoformat()
    events = (
        service.events()
        .list(
            calendarId="primary",
            timeMin=now,
            singleEvents=True,
            orderBy="startTime",
            maxResults=max_results
        )
        .execute()
        .get("items", [])
    )

    if not events:
        return [{
            "type": "text",
            "text": "No upcoming events found."
        }]

    lines = []
    for event in events:
        start = event["start"].get("dateTime", event["start"].get("date"))
        end = event["end"].get("dateTime", event["end"].get("date"))
        summary = event.get("summary", "(no title)")
        lines.append(f"- {summary} ({start} → {end})")

    return [{
        "type": "text",
        "text": "\n".join(lines)
    }]
    
@mcp.tool()
async def create_event(
    title: str,
    start: str,
    end: str,
    description: str = "",
    calendar_id: str = "primary"
):
    """
    Create an event in Google Calendar.

    Args:
        title: Title of the event.
        start: ISO 8601 start datetime (e.g. "2025-02-03T19:30:00-05:00").
        end: ISO 8601 end datetime (e.g. "2025-02-03T21:00:00-05:00").
        description: Optional event description.
        calendar_id: Which calendar to add to (default "primary").
    """
    service = get_service()

    event = {
        "summary": title,
        "description": description,
        "start": {
            "dateTime": start,
            "timeZone": "America/New_York"  # <-- adjust if needed
        },
        "end": {
            "dateTime": end,
            "timeZone": "America/New_York"
        }
    }

    created = service.events().insert(calendarId=calendar_id, body=event).execute()

    return [{
        "type": "text",
        "text": f"✅ Event created: {created.get('htmlLink', '(no link)')}"
    }]
    
@mcp.tool()
def delete_event_by_query(
    title: str,
    starts_after: Optional[str] = None,    # e.g. "2025-11-09T00:00:00Z"
    starts_before: Optional[str] = None,   # e.g. "2025-11-10T00:00:00Z"
    calendar_id: str = "primary",
) -> str:
    """
    Find the first future event whose summary contains `title` (case-insensitive)
    and starts within [starts_after, starts_before), then delete it.
    Returns what it deleted, or a helpful message if nothing matched.
    """
    svc = get_service()

    # default window: now → +7 days
    now_iso = datetime.now(timezone.utc).isoformat()
    if not starts_after:
        starts_after = now_iso
    if not starts_before:
        starts_before = (datetime.now(timezone.utc)
                         .replace(microsecond=0)
                         .isoformat())

    # List matching future events
    events = svc.events().list(
        calendarId=calendar_id,
        timeMin=starts_after,
        timeMax=starts_before,
        singleEvents=True,
        orderBy="startTime",
        maxResults=50,
    ).execute().get("items", [])

    # Filter by title match
    matches = [e for e in events if title.lower() in (e.get("summary", "").lower())]
    if not matches:
        return "No matching event found in the provided time window."

    event = matches[0]
    event_id = event["id"]
    summary = event.get("summary", "(no title)")
    start = event.get("start", {}).get("dateTime") or event.get("start", {}).get("date")

    try:
        svc.events().delete(calendarId=calendar_id, eventId=event_id).execute()
        return f"Deleted: {summary} (start: {start}, id: {event_id})."
    except Exception as e:
        return f"Found '{summary}' but failed to delete (id: {event_id}): {e}"

@mcp.tool()
def update_event(
    title: Optional[str] = None,
    event_id: Optional[str] = None,
    new_title: Optional[str] = None,
    new_start: Optional[str] = None,     # ISO 8601 (e.g. "2025-11-15T15:00:00-05:00")
    new_end: Optional[str] = None,       # ISO 8601 (e.g. "2025-11-15T16:00:00-05:00")
    new_description: Optional[str] = None,
    calendar_id: str = "primary"
) -> str:
    """
    Update or move an existing Google Calendar event.

    Args:
        title: (Optional) Partial title match to locate an event if ID not given.
        event_id: (Optional) Direct event ID for precise update.
        new_title: New event title.
        new_start: New start time (ISO 8601 string).
        new_end: New end time (ISO 8601 string).
        new_description: Updated description.
        calendar_id: Calendar ID (default 'primary').
    """
    service = get_service()

    # Fetch the event by ID or search by title
    if not event_id:
        now_iso = datetime.now(timezone.utc).isoformat()
        events = (
            service.events()
            .list(
                calendarId=calendar_id,
                timeMin=now_iso,
                singleEvents=True,
                orderBy="startTime",
                maxResults=50
            )
            .execute()
            .get("items", [])
        )

        matches = [e for e in events if title and title.lower() in e.get("summary", "").lower()]
        if not matches:
            return "No matching upcoming event found to update."
        event = matches[0]
    else:
        try:
            event = service.events().get(calendarId=calendar_id, eventId=event_id).execute()
        except Exception as e:
            return f"Could not find event with ID {event_id}: {e}"

    # Apply updates
    if new_title:
        event["summary"] = new_title
    if new_description:
        event["description"] = new_description
    if new_start:
        event["start"]["dateTime"] = new_start
        event["start"]["timeZone"] = "America/New_York"
    if new_end:
        event["end"]["dateTime"] = new_end
        event["end"]["timeZone"] = "America/New_York"

    # Push update to Google Calendar
    try:
        updated = service.events().update(
            calendarId=calendar_id, eventId=event["id"], body=event
        ).execute()
        return f"✅ Event updated: {updated.get('summary')} ({updated.get('htmlLink', '(no link)')})"
    except Exception as e:
        return f"Failed to update event: {e}"


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
