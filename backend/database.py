
import sqlite3
from pathlib import Path
from contextlib import contextmanager

DB_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "tsunami_monitor.db"
)

DB_PATH.parent.mkdir(
    parents=True,
    exist_ok=True
)


@contextmanager
def get_connection():
    connection = sqlite3.connect(
        DB_PATH,
        timeout=30
    )

    connection.row_factory = sqlite3.Row

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def initialize_database():
    with get_connection() as conn:

        conn.execute("PRAGMA journal_mode=WAL")

        conn.executescript("""
            CREATE TABLE IF NOT EXISTS bulletins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                identifier TEXT NOT NULL,
                center TEXT NOT NULL,
                sender TEXT,
                sent TEXT NOT NULL,
                status TEXT,
                message_type TEXT,
                headline TEXT,
                payload TEXT NOT NULL,
                first_seen TEXT NOT NULL,
                last_seen TEXT NOT NULL,
                UNIQUE(center, identifier, sender, sent)
            );

            CREATE TABLE IF NOT EXISTS polling_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                center TEXT NOT NULL,
                status TEXT NOT NULL,
                checked_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_bulletins_sent
            ON bulletins(sent);

            CREATE INDEX IF NOT EXISTS idx_polling_checked
            ON polling_history(checked_at);
        """)

        conn.executescript("""
            CREATE TABLE IF NOT EXISTS subscriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL,
                center TEXT NOT NULL DEFAULT 'ALL',
                active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                UNIQUE(email, center)
            );

            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subscription_id INTEGER NOT NULL,
                bulletin_id INTEGER NOT NULL,
                recipient TEXT NOT NULL,
                subject TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                sent_at TEXT,
                error TEXT,
                UNIQUE(subscription_id, bulletin_id),
                FOREIGN KEY(subscription_id)
                    REFERENCES subscriptions(id),
                FOREIGN KEY(bulletin_id)
                    REFERENCES bulletins(id)
            );

            CREATE INDEX IF NOT EXISTS idx_notification_status
            ON notifications(status);
        """)



if __name__ == "__main__":
    initialize_database()
    print(f"Database initialized: {DB_PATH}")
