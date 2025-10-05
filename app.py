from flask import Flask, render_template, request, redirect, Response
import sqlite3
import csv
from io import StringIO
from datetime import datetime

app = Flask(__name__)

# Function to connect to DB
def get_db_connection():
    conn = sqlite3.connect('budget.db')
    conn.row_factory = sqlite3.Row  # allows dictionary-like access
    return conn

# Home route: show form + transactions + chart
@app.route("/", methods=["GET", "POST"])
def index():
    conn = get_db_connection()

    if request.method == "POST":
        date = request.form["date"]
        type_ = request.form["type"]
        category = request.form["category"]
        amount = request.form["amount"]

        # Basic validation: type must be 'income' or 'expense'
        if type_ not in ['income', 'expense']:
            conn.close()
            return "Type must be 'income' or 'expense'"

        conn.execute(
            "INSERT INTO transactions (date, type, category, amount) VALUES (?, ?, ?, ?)",
            (date, type_, category, amount)
        )
        conn.commit()
        conn.close()
        return redirect("/")   # refresh page after adding

    # Fetch all transactions
    transactions = conn.execute("SELECT * FROM transactions").fetchall()

    # Calculate income and expenses
    income = conn.execute("SELECT SUM(amount) FROM transactions WHERE type='income'").fetchone()[0]
    expenses = conn.execute("SELECT SUM(amount) FROM transactions WHERE type='expense'").fetchone()[0]

    conn.close()

    # Handle None (when DB is empty)
    income = income if income else 0
    expenses = expenses if expenses else 0

    return render_template("index.html", transactions=transactions, income=income, expenses=expenses)

# Route to export CSV monthly report
@app.route("/export")
def export_csv():
    month = request.args.get("month")
    year = request.args.get("year")

    if not month or not year:
        return "Please provide month and year as query parameters, e.g., /export?month=10&year=2025"

    conn = get_db_connection()
    
    # Fetch transactions for the given month/year
    transactions = conn.execute(
        "SELECT * FROM transactions WHERE strftime('%Y', date)=? AND strftime('%m', date)=?",
        (year, month.zfill(2))
    ).fetchall()

    # Calculate totals
    income_total = conn.execute(
        "SELECT SUM(amount) FROM transactions WHERE type='income' AND strftime('%Y', date)=? AND strftime('%m', date)=?",
        (year, month.zfill(2))
    ).fetchone()[0] or 0

    expense_total = conn.execute(
        "SELECT SUM(amount) FROM transactions WHERE type='expense' AND strftime('%Y', date)=? AND strftime('%m', date)=?",
        (year, month.zfill(2))
    ).fetchone()[0] or 0

    balance = income_total - expense_total
    conn.close()

    # Create CSV in memory
    output = StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow(['ID', 'Date', 'Type', 'Category', 'Amount'])
    
    # Write transactions
    for t in transactions:
        writer.writerow([t['id'], t['date'], t['type'], t['category'], t['amount']])
    
    # Write totals
    writer.writerow([])
    writer.writerow(['Total Income', '', '', '', income_total])
    writer.writerow(['Total Expenses', '', '', '', expense_total])
    writer.writerow(['Balance', '', '', '', balance])

    # Move cursor to beginning
    output.seek(0)

    # Return as response
    response = Response(output, mimetype='text/csv')
    response.headers.set("Content-Disposition", f"attachment; filename=budget_{year}_{month}.csv")
    return response

if __name__ == "__main__":
    app.run(debug=True)
