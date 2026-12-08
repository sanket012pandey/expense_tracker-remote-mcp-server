
import random
from fastmcp import FastMCP
import os
import asyncio

# adding db
import aiosqlite

DB_PATH = os.path.join(os.path.dirname(__file__), "expense_db")
CATEGORIES_PATH = os.path.join(os.path.dirname(__file__), "categories.json")


# func to initialize db
async def init__db():
    try:
        async with aiosqlite.connect(DB_PATH) as c:
            # added wait
            await c.execute(
                """
                CREATE TABLE IF NOT EXISTS expenses(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    amount REAL NOT NULL,
                    category TEXT NOT NULL,
                    subcategory TEXT DEFAULT '',
                    note TEXT DEFAULT ''
                )
                """
            )
            await c.commit()

    except Exception as e:
        print(f"db error while initializing: {e}")
        raise


init__db()


# instance of fastmcp
mcp = FastMCP(name='Expense-Tracker')


@mcp.tool
async def add_expense(date, amount, category, subcategory="", note=""):
    try:
        async with aiosqlite.connect(DB_PATH) as c:
            # created a cursor obj
            cur = await c.execute(
                "INSERT INTO expenses(date, amount, category, subcategory, note) VALUES (?,?,?,?,?)",
                (date, amount, category, subcategory, note)
            )
            await c.commit()

    except Exception as e:
        print(f"db error while adding expense: {e}")
        raise

    return {"status": "ok", "id": cur.lastrowid}


@mcp.tool
async def list_expense(start_date, end_date):
    try:
        async with aiosqlite.connect(DB_PATH) as c:
            cur = await c.execute(
                "SELECT id, date, amount, category, subcategory, note FROM expenses WHERE date BETWEEN ? AND ? ORDER BY id ASC",
                (start_date, end_date)
            )
            cols = [d[0] for d in cur.description]

            rows = await cur.fetchall()

    except Exception as e:
        print(f"db error while listing expenses: {e}")
        raise

    return [dict(zip(cols, r)) for r in rows]


@mcp.tool
async def summarize(start_date: str, end_date: str, category: str = None):
    """Summarize expenses by category within an inclusive date range."""
    async with aiosqlite.connect(DB_PATH) as c:
        query = """
            SELECT category, SUM(amount) AS total_amount
            FROM expenses
            WHERE date BETWEEN ? AND ?
        """
        params = [start_date, end_date]

        if category:
            query += " AND category = ?"
            params.append(category)

        query += " GROUP BY category ORDER BY category ASC"

        cur = await c.execute(query, params)
        cols = [d[0] for d in cur.description]
        rows = await cur.fetchall()

        return [dict(zip(cols, r)) for r in rows]


# adding mcp resources
@mcp.resource("expense://categories", mime_type="application/json")
async def categories():
    """Read fresh each time so you can edit the file without restarting"""
    with open(CATEGORIES_PATH, "r", encoding="utf-8") as f:
        return f.read()


# start the remote server
if __name__ == "__main__":
    # main change as compared to the local server
    mcp.run(transport='http', host='0.0.0.0', port=8000)
