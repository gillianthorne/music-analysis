CREATE TABLE artist (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL
);

CREATE TABLE album (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    artist_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    -- in the future maybe an album cover art? 
    FOREIGN KEY (artist_id) REFERENCES artist(id)
);

CREATE TABLE track (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    album_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    track_number INTEGER, -- can it be null?
    file_name TEXT,
    duration_s INTEGER,
    FOREIGN KEY (album_id) REFERENCES album(id)
);

CREATE TABLE track_classification (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    track_id INTEGER NOT NULL,
    task TEXT NOT NULL,
    label TEXT NOT NULL,
    score REAL NOT NULL,
    FOREIGN KEY (track_id) REFERENCES track(id)
);

CREATE TABLE track_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    track_id INTEGER NOT NULL,
    tempo REAL,
    loudness REAL,
    energy REAL,
    FOREIGN KEY (track_id) REFERENCES track(id)
);

CREATE TABLE track_lyrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    track_id INTEGER NOT NULL,
    lyrics TEXT,
    FOREIGN KEY (track_id) REFERENCES track(id)
);

CREATE VIEW album_averages AS
SELECT
    track.album_id,
    AVG(track_metrics.tempo) as avg_tempo,
    AVG(track_metrics.loudness) as avg_loudness,
    AVG(track_metrics.energy) as avg_energy
FROM track_metrics
JOIN track ON track_metrics.track_id = track.id
GROUP BY album_id;