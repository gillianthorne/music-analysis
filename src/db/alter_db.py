import sqlite3

def create_lyrics_clean_column():
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()

    # check if the column already exists
    cursor.execute("PRAGMA table_info(track_lyrics)")
    columns = [info[1] for info in cursor.fetchall()]
    if "lyrics_clean" not in columns:
        try:
            cursor.execute("ALTER TABLE track_lyrics ADD COLUMN lyrics_clean TEXT")
            conn.commit()
            print("Column 'lyrics_clean' added to 'track_lyrics' table.")
        except sqlite3.Error as e:
            print(f"Error occurred while adding column: {e}")
    if "lyrics" in columns:
        try:
            cursor.execute("ALTER TABLE track_lyrics RENAME COLUMN lyrics TO lyrics_raw")
            conn.commit()
            print("Column 'lyrics' renamed to 'lyrics_raw' in 'track_lyrics' table.")
        except sqlite3.Error as e:
            print(f"Error occurred while updating column: {e}")

    conn.close()

if __name__ == "__main__":
    pass # this script is meant for one-off executions