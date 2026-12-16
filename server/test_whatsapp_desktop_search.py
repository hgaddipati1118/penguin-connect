import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import whatsapp_desktop_search as desktop


class DesktopSearchTests(unittest.TestCase):
    def test_visible_chats_literal_queries_and_nonexistent_store(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.db"
            with patch.object(desktop, "DATABASE", path):
                self.assertIsNone(desktop.search_desktop("example", 5))
                with sqlite3.connect(path) as db:
                    db.executescript("""
                    CREATE TABLE ZWACHATSESSION (Z_PK, ZCONTACTJID, ZPARTNERNAME, ZLASTMESSAGEDATE,
                        ZLASTMESSAGETEXT, ZHIDDEN, ZREMOVED);
                    CREATE TABLE ZWAMESSAGE (ZCHATSESSION,ZSTANZAID,ZISFROMME,ZMESSAGEDATE,ZTEXT);
                    INSERT INTO ZWACHATSESSION VALUES (1,'1@g.us','Tést',100,'50%',0,0),
                        (2,'2@g.us','Tést',101,'hidden',1,0),(3,'3@g.us','Tést',102,'removed',0,1);
                    INSERT INTO ZWAMESSAGE VALUES (1,'a',0,100,'50%'),(1,'b',0,101,'other'),
                        (2,'c',0,102,'50%'),(3,'d',0,103,'50%');
                    """)
                self.assertEqual([c['chat_id'] for c in desktop.search_desktop("TÉST",5)["chats"]], ["1@g.us"])
                self.assertEqual([m['text'] for m in desktop.search_desktop("%",5)["messages"]], ["50%"])
                self.assertEqual(desktop.search_desktop("",5)["messages"], [])
