import sqlite3

def write_to_db(db_path):
    with open("src/db/schema.sql", "r") as f:
        schema = f.read()

    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(schema)
    except sqlite3.Error as e:
        print(f"An error occurred while executing the schema: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    db_path = "data/music_analysis.db"
    write_to_db(db_path)
    print(f"Database schema written to {db_path}")