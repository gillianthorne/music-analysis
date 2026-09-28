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

def create_model_runs_table():
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()
    try:
        query = """
        CREATE TABLE IF NOT EXISTS model_runs (
            model_version TEXT PRIMARY KEY,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            n_topics INTEGER NOT NULL,
            n_tracks INTEGER NOT NULL,
            settings TEXT NOT NULL,
            coherence_cv REAL NOT NULL
        )
        """
        cursor.execute(query)
        conn.commit() 
    except sqlite3.Error as e:
        print(f"Error occurred while creating 'model_runs' table: {e}")
    finally:
        conn.close()

def create_model_topics_table():
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()
    try:
        query = """
        CREATE TABLE IF NOT EXISTS model_topics (
            model_version TEXT NOT NULL,
            topic INTEGER NOT NULL,
            label TEXT,
            description TEXT NOT NULL,
            top_words TEXT NOT NULL,
            coherence_cv REAL NOT NULL,
            PRIMARY KEY (model_version, topic),
            FOREIGN KEY (model_version) REFERENCES model_runs(model_version) ON DELETE CASCADE
        )"""
        cursor.execute(query)
        conn.commit()
    except sqlite3.Error as e:
        print(f"Error occurred while creating 'model_topics' table: {e}")
    finally:
        conn.close()

def create_model_weights_table():
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()
    try:
        query = """
        CREATE TABLE IF NOT EXISTS model_weights (
            track_id INTEGER NOT NULL,
            model_version TEXT NOT NULL,
            topic INTEGER NOT NULL,
            weight REAL NOT NULL,
            PRIMARY KEY (track_id, model_version, topic),
            FOREIGN KEY (track_id) REFERENCES track(id) ON DELETE CASCADE,
            FOREIGN KEY (model_version) REFERENCES model_runs(model_version) ON DELETE CASCADE,
            FOREIGN KEY (model_version, topic) REFERENCES model_topics(model_version, topic) ON DELETE CASCADE,
            CHECK (weight BETWEEN 0 AND 1)
        )
        """
        cursor.execute(query)
        conn.commit()
    except sqlite3.Error as e:
        print(f"Error occurred while creating 'model_weights' table: {e}")
    finally:
        conn.close()

def create_fit_strength_table():
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()
    try:
        query = """
        CREATE TABLE IF NOT EXISTS fit_strength (
            track_id INTEGER NOT NULL,
            model_version TEXT NOT NULL,
            fit_strength REAL NOT NULL,
            PRIMARY KEY (track_id, model_version),
            FOREIGN KEY (track_id) REFERENCES track(id) ON DELETE CASCADE,
            FOREIGN KEY (model_version) REFERENCES model_runs(model_version) ON DELETE CASCADE,
            CHECK (fit_strength BETWEEN 0 AND 1)
        )
        """
        cursor.execute(query)
        conn.commit()
    except sqlite3.Error as e:
        print(f"Error occurred while creating 'fit_strength' table: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    # create_model_runs_table()
    # create_model_topics_table()
    create_model_weights_table()
    create_fit_strength_table()