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

def add_column_to_table(table_name, column_name, column_type):
    conn = sqlite3.connect("data/music_anaylsis.db")
    cursor = conn.cursor()
    cursor.execute(f"PRAGMA table_info({table_name})")
    columns = [info[1] for info in cursor.fetchall()]
    if column_name not in columns:
        try:
            cursor.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_type}")
            conn.commit()
            print(f"Column '{column_name}' added to '{table_name}' table.")
        except sqlite3.Error as e:
            print(f"Error occurred while adding column: {e}")
    else:
        print(f"Column '{column_name}' already exists in '{table_name}' table.")

    conn.close()

def create_or_replace_view(view_name, select_statement):
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()
    try:
        cursor.execute(f"DROP VIEW IF EXISTS {view_name}")
        conn.commit()
        cursor.execute(f"CREATE VIEW {view_name} AS {select_statement}")
        conn.commit()
        print(f"View '{view_name}' created or replaced successfully.")
    except sqlite3.Error as e:
        print(f"Error occurred while creating or replacing view: {e}")
    finally:
        conn.close()

def add_column_with_check(table_name, column_name, column_type, check_condition):
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()
    cursor.execute(f"PRAGMA table_info({table_name})")
    columns = [info[1] for info in cursor.fetchall()]
    if column_name not in columns:
        try:
            cursor.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_type} CHECK ({check_condition})")
            conn.commit()
            print(f"Column '{column_name}' with check condition added to '{table_name}' table.")
        except sqlite3.Error as e:
            print(f"Error occurred while adding column with check condition: {e}")
    else:
        print(f"Column '{column_name}' already exists in '{table_name}' table.")

    conn.close()

def backfill_lyrics_status():
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE track
            SET lyrics_status = CASE
                WHEN EXISTS (
                    SELECT 1
                    FROM track_lyrics
                    WHERE track_lyrics.track_id = track.id
                    AND track_lyrics.lyrics_clean IS NOT NULL
                    AND TRIM(track_lyrics.lyrics_clean) <> ''
                ) THEN 'found'
                ELSE 'not found'
            END
            WHERE lyrics_status IS NULL
        """)
        conn.commit()
        print("Lyrics status backfilled successfully.")
    except sqlite3.Error as e:
        print(f"Error occurred while backfilling lyrics status: {e}")
    finally:
        conn.close()

def add_original_track_id():
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()
    try:
        cursor.execute("PRAGMA table_info(track)")
        columns = [info[1] for info in cursor.fetchall()]
        if "original_track_id" not in columns:
            cursor.execute("ALTER TABLE track ADD COLUMN original_track_id INTEGER")
            conn.commit()
            print("Column 'original_track_id' added to 'track' table.")
        else:
            print("Column 'original_track_id' already exists in 'track' table.")
    except sqlite3.Error as e:
        print(f"Error occurred while adding column: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
#    add_column_with_check("track", "lyrics_status", "TEXT", "lyrics_status IN ('found', 'instrumental', 'not found')")
    # backfill_lyrics_status()
    # add_original_track_id()
    pass