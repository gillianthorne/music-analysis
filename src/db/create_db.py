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

def create_album_counted_track_view():
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()
    try:
        cursor.execute("DROP VIEW IF EXISTS album_counted_track")
        conn.commit()
        cursor.execute("""
            CREATE VIEW album_counted_track AS
            SELECT t.album_id, t.id AS track_id
            FROM track t
            WHERE t.lyrics_status = 'found'
            AND EXISTS (
                SELECT 1 FROM track_lyrics tl WHERE tl.track_id = t.id
            )
            -- skip linked alternates whose original is on the same album
            AND NOT EXISTS (
                SELECT 1
                FROM track o
                WHERE o.id = t.original_track_id
                    AND o.album_id = t.album_id
            );
        """)
        conn.commit()
        print("View 'album_counted_track' created successfully.")
    except sqlite3.Error as e:
        print(f"Error occurred while creating view: {e}")
    finally:
        conn.close()

def create_album_topic_profile_view():
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()
    try:
        cursor.execute("DROP VIEW IF EXISTS album_topic_profile")
        conn.commit()
        cursor.execute("""
            CREATE VIEW album_topic_profile AS
            SELECT ar.name AS artist,
                al.title AS album,
                ct.album_id,
                w.model_version,
                w.topic,
                mt.label,
                AVG(w.weight) AS avg_weight,
                COUNT(*) AS n_tracks
            FROM album_counted_track ct
            JOIN album al  ON al.id = ct.album_id
            JOIN artist ar ON ar.id = al.artist_id
            JOIN model_weights w ON w.track_id = ct.track_id
            JOIN model_topics mt ON mt.model_version = w.model_version
                                AND mt.topic = w.topic
            GROUP BY ct.album_id, w.model_version, w.topic;
        """)
        conn.commit()
        print("View 'album_topic_profile' created successfully.")
    except sqlite3.Error as e:
        print(f"Error occurred while creating view: {e}")
    finally:
        conn.close()

def create_album_sentiment_profile_view():
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()
    try:
        cursor.execute("DROP VIEW IF EXISTS album_sentiment_profile")
        conn.commit()
        cursor.execute("""
            CREATE VIEW album_sentiment_profile AS
            WITH album_size AS (
                SELECT album_id, COUNT(*) AS n_tracks
                FROM album_counted_track
                GROUP BY album_id
            )
            SELECT ar.name AS artist,
                al.title AS album,
                s.album_id,
                tc.label,
                -- divide by all counted tracks, so tracks below the threshold count as 0
                SUM(tc.score) / s.n_tracks AS avg_score,
                COUNT(*) * 1.0 / s.n_tracks AS share_of_tracks,
                s.n_tracks
            FROM album_counted_track ct
            JOIN album_size s ON s.album_id = ct.album_id
            JOIN album al     ON al.id = ct.album_id
            JOIN artist ar    ON ar.id = al.artist_id
            JOIN track_classification tc ON tc.track_id = ct.track_id
                                        AND tc.task = 'sentiment'
            GROUP BY s.album_id, tc.label;
        """)
        conn.commit()
        print("View 'album_sentiment_profile' created successfully.")
    except sqlite3.Error as e:
        print(f"Error occurred while creating view: {e}")
    finally:
        conn.close()

def create_artist_topic_profile_view():
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()
    try:
        cursor.execute("DROP VIEW IF EXISTS artist_topic_profile")
        conn.commit()
        cursor.execute("""
            CREATE VIEW artist_topic_profile AS
            SELECT ar.id AS artist_id,
                ar.name AS artist,
                w.model_version,
                w.topic,
                mt.label,
                AVG(w.weight) AS avg_weight,
                COUNT(*) AS n_tracks,
                COUNT(DISTINCT ct.album_id) AS n_albums
            FROM album_counted_track ct
            JOIN album al  ON al.id = ct.album_id
            JOIN artist ar ON ar.id = al.artist_id
            JOIN model_weights w ON w.track_id = ct.track_id
            JOIN model_topics mt ON mt.model_version = w.model_version
                                AND mt.topic = w.topic
            GROUP BY ar.id, w.model_version, w.topic;
        """)
        conn.commit()
        print("View 'artist_topic_profile' created successfully.")
    except sqlite3.Error as e:
        print(f"Error occurred while creating view: {e}")
    finally:
        conn.close()

def create_artist_sentiment_profile_view():
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()
    try:
        cursor.execute("DROP VIEW IF EXISTS artist_sentiment_profile")
        conn.commit()
        cursor.execute("""
            CREATE VIEW artist_sentiment_profile AS
            WITH artist_track AS (
                SELECT al.artist_id, ct.track_id
                FROM album_counted_track ct
                JOIN album al ON al.id = ct.album_id
            ),
            artist_size AS (
                SELECT artist_id, COUNT(*) AS n_tracks
                FROM artist_track
                GROUP BY artist_id
            )
            SELECT ar.id AS artist_id,
                ar.name AS artist,
                tc.label,
                -- divide by all counted tracks, so tracks below the threshold count as 0
                SUM(tc.score) / s.n_tracks AS avg_score,
                COUNT(*) * 1.0 / s.n_tracks AS share_of_tracks,
                s.n_tracks
            FROM artist_track atk
            JOIN artist_size s ON s.artist_id = atk.artist_id
            JOIN artist ar     ON ar.id = atk.artist_id
            JOIN track_classification tc ON tc.track_id = atk.track_id
                                        AND tc.task = 'sentiment'
            GROUP BY ar.id, tc.label;
        """)
        conn.commit()
        print("View 'artist_sentiment_profile' created successfully.")
    except sqlite3.Error as e:
        print(f"Error occurred while creating view: {e}")
    finally:
        conn.close()

def create_album_averages_view():
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()
    try:
        cursor.execute("DROP VIEW IF EXISTS album_averages")
        conn.commit()
        cursor.execute("""
            CREATE VIEW album_averages AS
            SELECT ar.name AS artist,
                al.title AS album,
                al.id AS album_id,
                COUNT(*) AS n_tracks,
                AVG(m.tempo)    AS avg_tempo,    MIN(m.tempo)    AS min_tempo,    MAX(m.tempo)    AS max_tempo,
                AVG(m.loudness) AS avg_loudness, MIN(m.loudness) AS min_loudness, MAX(m.loudness) AS max_loudness,
                AVG(m.energy)   AS avg_energy,   MIN(m.energy)   AS min_energy,   MAX(m.energy)   AS max_energy
            FROM track t
            JOIN track_metrics m ON m.track_id = t.id
            JOIN album al  ON al.id = t.album_id
            JOIN artist ar ON ar.id = al.artist_id
            GROUP BY al.id;
        """)
        conn.commit() 
        print("View 'album_averages' created successfully.")
    except sqlite3.Error as e:
        print(f"Error occurred while creating view: {e}")
    finally:
        conn.close()

def create_artist_averages_view():
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()
    try:
        cursor.execute("DROP VIEW IF EXISTS artist_averages")
        conn.commit()
        cursor.execute("""
            CREATE VIEW artist_averages AS
            SELECT ar.name AS artist,
                ar.id AS artist_id,
                COUNT(*) AS n_tracks,
                COUNT(DISTINCT al.id) AS n_albums,
                AVG(m.tempo)    AS avg_tempo,    MIN(m.tempo)    AS min_tempo,    MAX(m.tempo)    AS max_tempo,
                AVG(m.loudness) AS avg_loudness, MIN(m.loudness) AS min_loudness, MAX(m.loudness) AS max_loudness,
                AVG(m.energy)   AS avg_energy,   MIN(m.energy)   AS min_energy,   MAX(m.energy)   AS max_energy
            FROM track t
            JOIN track_metrics m ON m.track_id = t.id
            JOIN album al  ON al.id = t.album_id
            JOIN artist ar ON ar.id = al.artist_id
            GROUP BY ar.id;
        """)
        conn.commit()
        print("View 'artist_averages' created successfully.")
    except sqlite3.Error as e:
        print(f"Error occurred while creating view: {e}")
    finally:
        conn.close()

def create_embedding_runs_table():
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()
    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS embedding_runs (
                embedding_version TEXT PRIMARY KEY,
                created_at        TEXT DEFAULT CURRENT_TIMESTAMP,
                model_name        TEXT NOT NULL,
                max_tokens        INTEGER NOT NULL,
                overlap_lines     INTEGER NOT NULL,
                n_tracks          INTEGER,
                settings          TEXT
            );
        """)
        conn.commit()
        print("Table 'embedding_runs' created successfully.")
    except sqlite3.Error as e:
        print(f"Error occurred while creating table: {e}")
    finally:
        conn.close()


def create_track_embedding_table():
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()
    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS track_embedding (
                track_id          INTEGER NOT NULL,
                embedding_version TEXT NOT NULL,
                vector            BLOB NOT NULL,
                n_chunks          INTEGER NOT NULL,
                PRIMARY KEY (track_id, embedding_version),
                FOREIGN KEY (track_id) REFERENCES track(id) ON DELETE CASCADE,
                FOREIGN KEY (embedding_version) REFERENCES embedding_runs(embedding_version) ON DELETE CASCADE
            );
        """)
        conn.commit()
        print("Table 'track_embedding' created successfully.")
    except sqlite3.Error as e:
        print(f"Error occurred while creating table: {e}")
    finally:
        conn.close()


def create_album_embedding_table():
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()
    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS album_embedding (
                album_id          INTEGER NOT NULL,
                embedding_version TEXT NOT NULL,
                vector            BLOB NOT NULL,
                n_tracks          INTEGER NOT NULL,
                PRIMARY KEY (album_id, embedding_version),
                FOREIGN KEY (album_id) REFERENCES album(id) ON DELETE CASCADE,
                FOREIGN KEY (embedding_version) REFERENCES embedding_runs(embedding_version) ON DELETE CASCADE
            );
        """)
        conn.commit()
        print("Table 'album_embedding' created successfully.")
    except sqlite3.Error as e:
        print(f"Error occurred while creating table: {e}")
    finally:
        conn.close()


def create_artist_embedding_table():
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()
    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS artist_embedding (
                artist_id         INTEGER NOT NULL,
                embedding_version TEXT NOT NULL,
                vector            BLOB NOT NULL,
                n_tracks          INTEGER NOT NULL,
                PRIMARY KEY (artist_id, embedding_version),
                FOREIGN KEY (artist_id) REFERENCES artist(id) ON DELETE CASCADE,
                FOREIGN KEY (embedding_version) REFERENCES embedding_runs(embedding_version) ON DELETE CASCADE
            );
        """)
        conn.commit()
        print("Table 'artist_embedding' created successfully.")
    except sqlite3.Error as e:
        print(f"Error occurred while creating table: {e}")
    finally:
        conn.close()


def create_embedding_tables():
    """Create all embedding tables, parent table first."""
    create_embedding_runs_table()
    create_track_embedding_table()
    create_album_embedding_table()
    create_artist_embedding_table()

if __name__ == "__main__":
    # create_model_runs_table()
    # # create_model_topics_table()
    # create_model_weights_table()
    # create_fit_strength_table()
    create_album_counted_track_view()
    create_album_topic_profile_view()
    create_album_sentiment_profile_view()
    create_artist_topic_profile_view()
    create_artist_sentiment_profile_view()
    create_album_averages_view()
    create_artist_averages_view()
    create_embedding_tables()
