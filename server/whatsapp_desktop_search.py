"""Read-only WhatsApp Desktop search for the local MCP (never a send route)."""

import sqlite3
from contextlib import closing
from pathlib import Path

DATABASE = Path.home() / "Library/Group Containers/group.net.whatsapp.WhatsApp.shared/ChatStorage.sqlite"


def search_desktop(query: str, limit: int) -> dict | None:
    """Return None for unavailable or incompatible stores so the bridge can take over."""
    if not DATABASE.is_file():
        return None
    try:
        with closing(sqlite3.connect(DATABASE.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
            db.row_factory = sqlite3.Row
            db.create_function("fold", 1, lambda value: str(value or "").casefold())
            params = {"q": query.casefold(), "limit": limit}
            chats = db.execute(
                """
                SELECT ZCONTACTJID AS chat_id, ZPARTNERNAME AS name,
                       CASE WHEN ZCONTACTJID LIKE '%@g.us' THEN 'group' ELSE 'dm' END AS chat_type,
                       strftime('%Y-%m-%dT%H:%M:%SZ', ZLASTMESSAGEDATE + 978307200, 'unixepoch') AS last_message_at,
                       substr(ZLASTMESSAGETEXT, 1, 120) AS last_message_preview
                FROM ZWACHATSESSION
                WHERE NOT coalesce(ZHIDDEN, 0) AND NOT coalesce(ZREMOVED, 0)
                  AND ZCONTACTJID IS NOT NULL
                  AND (instr(fold(ZPARTNERNAME), :q) OR instr(fold(ZCONTACTJID), :q))
                ORDER BY ZLASTMESSAGEDATE DESC LIMIT :limit
                """, params,
            ).fetchall()
            messages = db.execute(
                """
                SELECT s.ZCONTACTJID AS chat_id, s.ZPARTNERNAME AS conversation_name,
                       m.ZSTANZAID AS provider_message_id, m.ZISFROMME AS from_me,
                       strftime('%Y-%m-%dT%H:%M:%SZ', m.ZMESSAGEDATE + 978307200, 'unixepoch') AS timestamp,
                       substr(m.ZTEXT, 1, 1500) AS text
                FROM ZWAMESSAGE m JOIN ZWACHATSESSION s ON s.Z_PK = m.ZCHATSESSION
                WHERE NOT coalesce(s.ZHIDDEN, 0) AND NOT coalesce(s.ZREMOVED, 0)
                  AND s.ZCONTACTJID IS NOT NULL AND m.ZTEXT IS NOT NULL AND instr(fold(m.ZTEXT), :q)
                ORDER BY m.ZMESSAGEDATE DESC LIMIT :limit
                """, params,
            ).fetchall() if query else []
            return {"chats": [dict(row) for row in chats], "messages": [dict(row) for row in messages]}
    except (sqlite3.Error, OSError):
        return None
