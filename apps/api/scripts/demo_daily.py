"""Load a new, isolated synthetic workspace through the local API."""

from datetime import datetime
from secrets import token_urlsafe
from uuid import uuid4
from zoneinfo import ZoneInfo

import httpx


def main():
    email = f"daily-{uuid4().hex[:12]}@example.com"
    password = token_urlsafe(20)
    day = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()
    with httpx.Client(base_url="http://127.0.0.1:8000/api/v1", timeout=30) as api:

        def save(path, data, method="POST"):
            response = api.request(method, path, json=data)
            response.raise_for_status()
            return response.json()

        login = save(
            "auth/register",
            {
                "tenant_name": "Synthetic Daily Demo Mill",
                "display_name": "Demo Supervisor",
                "email": email,
                "password": password,
            },
        )
        api.headers["Authorization"] = "Bearer " + login["access_token"]
        asset = save(
            "equipment", {"tag": "SYN-01", "name": "Synthetic carrier", "category": "Carrier"}
        )
        events = []
        for issue, start, end in [
            ("Feed interruption", "09:00", "09:30"),
            ("Drive inspection", "09:20", "09:40"),
        ]:
            event = save(
                "breakdowns",
                {
                    "equipment_id": asset["id"],
                    "category": issue,
                    "started_at": f"{day}T{start}:00+05:30",
                    "notes": "Synthetic demonstration",
                },
            )
            save(
                f"breakdowns/{event['id']}",
                {
                    "ended_at": f"{day}T{end}:00+05:30",
                    "status": "resolved",
                    "resolution_notes": "Synthetic restart logged",
                },
                "PATCH",
            )
            events.append(event)
        shift = save(
            "shift-reports",
            {
                "shift_name": "Synthetic A",
                "summary": "[SYNTHETIC DEMO] Shift production and interruptions.",
                "shift_started_at": f"{day}T06:00:00+05:30",
                "shift_ended_at": f"{day}T14:00:00+05:30",
                "related_breakdown_id": events[0]["id"],
                "pending_actions": "Ask maintenance to confirm the carrier inspection.",
            },
        )
        for metric, value in [
            ("cane_received_t", 1100),
            ("cane_crushed_t", 1000),
            ("finished_sugar_t", 105),
            ("syrup_brix", 61),
            ("pan_strikes", 4),
            ("clear_juice_ph", 6.9),
        ]:
            save(
                "daily/readings",
                {
                    "shift_id": shift["id"],
                    "metric_key": metric,
                    "value": value,
                    "event_at": f"{day}T13:55:00+05:30",
                },
            )
    print(
        "Synthetic workspace ready. Sign in at http://localhost:3000/login\n"
        f"Email: {email}\nPassword: {password}"
    )
    print(f"http://localhost:3000/workspace/daily?day={day}&shift={shift['id']}")


if __name__ == "__main__":
    main()
