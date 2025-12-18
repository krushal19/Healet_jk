import sqlite3
import os

# Path to the database
db_path = 'db.sqlite3'

if os.path.exists(db_path):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("PRAGMA table_info(main_refund)")
    columns = cursor.fetchall()
    print("Columns in main_refund:")
    for col in columns:
        print(col)
    conn.close()
else:
    print("Database not found")
