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
    file_name TEXT NOT NULL,
    tempo REAL,
    key TEXT,
    loudness REAL,
    energy REAL,
    danceability REAL,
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

CREATE VIEW album_averages AS
SELECT
    album_id,
    AVG(tempo) as avg_tempo,
    AVG(loudness) as avg_loudness,
    AVG(energy) as avg_energy,
    AVG(danceability) as avg_danceability
FROM track
GROUP BY album_id;