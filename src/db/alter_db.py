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


# if __name__ == "__main__":
    
    # select_statement = """
    # SELECT
    #     track.album_id,
    #     AVG(track_metrics.tempo) AS avg_tempo,
    #     MAX(track_metrics.tempo) AS max_tempo,
    #     MIN(track_metrics.tempo) AS min_tempo,
    #     AVG(track_metrics.loudness) AS avg_loudness,
    #     MAX(track_metrics.loudness) AS max_loudness,
    #     MIN(track_metrics.loudness) AS min_loudness,
    #     AVG(track_metrics.energy) AS avg_energy,
    #     MAX(track_metrics.energy) AS max_energy,
    #     MIN(track_metrics.energy) AS min_energy
    # FROM track_metrics
    # JOIN track ON track_metrics.track_id = track.id
    # GROUP BY track.album_id
    # """
    # create_or_replace_view("album_metrics", select_statement)