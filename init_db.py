import sqlite3

# Connect (this will create budget.db if it doesn't exist)
conn = sqlite3.connect("budget.db")

# Create transactions table
conn.execute("""
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    type TEXT NOT NULL,
    category TEXT NOT NULL,
    amount REAL NOT NULL
);
""")

conn.commit()
conn.close()
print("Database initialized ✅")
