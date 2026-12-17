import os
import sqlite3
from pathlib import Path
from typing import Any

import mysql.connector
from mysql.connector import Error

from app.seed_data import SAMPLE_FAQS


class DatabaseError(RuntimeError):
    pass


def _connection():
    backend = os.getenv("DB_BACKEND", "mysql").strip().lower()
    if backend == "sqlite":
        configured_path = Path(os.getenv("DB_SQLITE_PATH", "data/college_chatbot.sqlite3")).expanduser()
        database_path = configured_path if configured_path.is_absolute() else Path(__file__).resolve().parent.parent / configured_path
        try:
            database_path.parent.mkdir(parents=True, exist_ok=True)
            connection = sqlite3.connect(database_path, timeout=5)
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            return connection
        except sqlite3.Error as exc:
            raise DatabaseError(f"Could not open the SQLite database at {database_path}.") from exc
    if backend != "mysql":
        raise DatabaseError(f"Unsupported database backend: {backend}")

    try:
        return mysql.connector.connect(
            host=os.getenv("DB_HOST", "127.0.0.1"),
            port=int(os.getenv("DB_PORT", "3306")),
            user=os.getenv("DB_USER", "college_chatbot"),
            password=os.getenv("DB_PASSWORD", "change-me"),
            database=os.getenv("DB_NAME", "college_chatbot"),
            connection_timeout=5,
        )
    except (Error, ValueError) as exc:
        raise DatabaseError("Could not connect to MySQL. Check the database settings and that MySQL is running.") from exc


def initialize_database() -> None:
    connection = _connection()
    if isinstance(connection, sqlite3.Connection):
        try:
            cursor = connection.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS faqs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question TEXT NOT NULL UNIQUE,
                    answer TEXT NOT NULL,
                    category TEXT NOT NULL,
                    keywords TEXT NOT NULL DEFAULT '',
                    is_active INTEGER NOT NULL DEFAULT 1
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS enquiries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question TEXT NOT NULL,
                    answer TEXT NOT NULL,
                    matched_faq_id INTEGER NULL,
                    similarity REAL NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (matched_faq_id) REFERENCES faqs(id)
                        ON DELETE SET NULL
                )
                """
            )
            cursor.executemany(
                """
                INSERT OR IGNORE INTO faqs (question, answer, category, keywords)
                VALUES (?, ?, ?, ?)
                """,
                [
                    (faq["question"], faq["answer"], faq["category"], faq["keywords"])
                    for faq in SAMPLE_FAQS
                ],
            )
            connection.commit()
        except sqlite3.Error as exc:
            connection.rollback()
            raise DatabaseError("Could not initialize the college information tables.") from exc
        finally:
            connection.close()
        return

    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS faqs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                question VARCHAR(500) NOT NULL UNIQUE,
                answer TEXT NOT NULL,
                category VARCHAR(100) NOT NULL,
                keywords VARCHAR(500) NOT NULL DEFAULT '',
                is_active BOOLEAN NOT NULL DEFAULT TRUE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS enquiries (
                id BIGINT AUTO_INCREMENT PRIMARY KEY,
                question VARCHAR(500) NOT NULL,
                answer TEXT NOT NULL,
                matched_faq_id INT NULL,
                similarity DECIMAL(5, 4) NOT NULL DEFAULT 0,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT fk_enquiries_faq
                    FOREIGN KEY (matched_faq_id) REFERENCES faqs(id)
                    ON DELETE SET NULL
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """
        )
        cursor.executemany(
            """
            INSERT IGNORE INTO faqs (question, answer, category, keywords)
            VALUES (%s, %s, %s, %s)
            """,
            [
                (faq["question"], faq["answer"], faq["category"], faq["keywords"])
                for faq in SAMPLE_FAQS
            ],
        )
        connection.commit()
        cursor.close()
    except Error as exc:
        connection.rollback()
        raise DatabaseError("Could not initialize the college information tables.") from exc
    finally:
        connection.close()


def get_faqs() -> list[dict[str, Any]]:
    connection = _connection()
    try:
        cursor = (
            connection.cursor()
            if isinstance(connection, sqlite3.Connection)
            else connection.cursor(dictionary=True)
        )
        cursor.execute(
            "SELECT id, question, answer, category, keywords FROM faqs WHERE is_active = TRUE"
        )
        rows = cursor.fetchall()
        if isinstance(connection, sqlite3.Connection):
            rows = [dict(row) for row in rows]
        cursor.close()
        return rows
    except (Error, sqlite3.Error) as exc:
        raise DatabaseError("Could not load college FAQs from the database.") from exc
    finally:
        connection.close()


def save_enquiry(
    question: str, answer: str, matched_faq_id: int | None, similarity: float
) -> None:
    connection = _connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            (
                """
            INSERT INTO enquiries (question, answer, matched_faq_id, similarity)
            VALUES (?, ?, ?, ?)
            """
                if isinstance(connection, sqlite3.Connection)
                else """
            INSERT INTO enquiries (question, answer, matched_faq_id, similarity)
            VALUES (%s, %s, %s, %s)
            """
            ),
            (question, answer, matched_faq_id, similarity),
        )
        connection.commit()
        cursor.close()
    except (Error, sqlite3.Error) as exc:
        connection.rollback()
        raise DatabaseError("Could not save the enquiry to the database.") from exc
    finally:
        connection.close()
