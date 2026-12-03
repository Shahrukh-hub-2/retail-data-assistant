import re
import sqlite3

import ollama

DB_PATH = "data/sales.db"
CHAT_MODEL = "llama3.2"

SCHEMA = """Table: sales
Columns:
- sale_date (TEXT, format YYYY-MM-DD, from 2026-10-01 to 2026-11-30)
- store (TEXT: Dubai Marina, Deira, Al Barsha, JLT)
- product (TEXT)
- category (TEXT: Dairy, Bakery, Meat, Grocery, Beverages, Electronics)
- quantity (INTEGER, units sold)
- unit_price (REAL, price in AED)
Revenue = quantity * unit_price"""

BLOCKED = ["insert", "update", "delete", "drop", "alter", "create", "attach", "pragma"]

WRITE_WORDS = ["delete", "drop", "update", "insert", "remove", "change", "edit", "truncate"]


def is_write_request(question):
    words = re.findall(r"[a-z]+", question.lower())
    return any(word in WRITE_WORDS for word in words)


def generate_sql(question):
    prompt = (
        "You write SQLite queries.\n"
        f"{SCHEMA}\n\n"
        "Rules:\n"
        "1. Write ONE SELECT query that answers the question.\n"
        "2. Use only the table and columns above.\n"
        "3. If you use SUM, COUNT or AVG, add GROUP BY for every column "
        "that is not inside the SUM, COUNT or AVG.\n"
        "4. Always show the number you rank by, with a clear name like revenue.\n"
        "5. Return only the SQL, with no explanation and no markdown.\n"
        "6. If the question asks to delete, change, add or remove data, "
        "return exactly: NOT_ALLOWED\n\n"
        "Example:\n"
        "Question: Which category sold the most units in October?\n"
        "SQL: SELECT category, SUM(quantity) AS units FROM sales "
        "WHERE sale_date LIKE '2026-10-%' GROUP BY category "
        "ORDER BY units DESC LIMIT 1\n\n"
        f"Question: {question}\n"
        "SQL:"
    )
    reply = ollama.chat(
        model=CHAT_MODEL,
        messages=[{"role": "user", "content": prompt}],
        options={"temperature": 0},
    )
    sql = reply["message"]["content"].strip()
    sql = sql.replace("```sql", "").replace("```", "").strip()
    return sql


def is_safe(sql):
    text = sql.lower().strip().rstrip(";")
    if not text.startswith("select"):
        return False
    if ";" in text:
        return False
    words = re.findall(r"[a-z_]+", text)
    return not any(word in BLOCKED for word in words)


def run_sql(sql):
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    try:
        cursor = conn.execute(sql)
        columns = [c[0] for c in cursor.description]
        rows = cursor.fetchmany(50)
    finally:
        conn.close()
    return columns, rows


if __name__ == "__main__":
    question = input("Ask a sales question: ")

    if is_write_request(question):
        print("\nRefused: I can only read sales data, not change it.")
    else:
        sql = generate_sql(question)
        if sql.strip().upper() == "NOT_ALLOWED":
            print("\nRefused: I can only read sales data, not change it.")
        else:
            print("\nProposed SQL:\n" + sql)
            if not is_safe(sql):
                print("\nBlocked: only single SELECT queries are allowed.")
            elif input("\nRun this SQL? (y/n): ").strip().lower() != "y":
                print("Cancelled by user.")
            else:
                try:
                    columns, rows = run_sql(sql)
                    print("\n" + " | ".join(columns))
                    for row in rows:
                        print(" | ".join(str(v) for v in row))
                except sqlite3.Error as e:
                    print(f"\nSQL error: {e}")