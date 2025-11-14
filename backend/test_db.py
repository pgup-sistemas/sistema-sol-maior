import os
from sqlalchemy import create_engine

DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///instance/solmaior_dev.db')
print(f"Connecting to: {DATABASE_URL}")

engine = create_engine(DATABASE_URL)
try:
    with engine.connect() as conn:
        print("Connection successful")
        # Try to create a table
        conn.execute("CREATE TABLE IF NOT EXISTS test (id INTEGER PRIMARY KEY)")
        print("Table created")
except Exception as e:
    print(f"Error: {e}")