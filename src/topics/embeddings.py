from contextlib import closing
import sys
from pathlib import Path
import pandas as pd
from sentence_transformers import SentenceTransformer, __version__ as sentence_transformers_version
from src.topics.data import load_tracks, load_tracks_for_embeddings
import numpy as np
from .config import MODEL_NAME, PROJECT_ROOT, CHUNK_LIMIT, OVERLAP_LINES, EMBEDDING_VERSION
import sqlite3

def chunk_lyrics(lyrics, overlap_lines, st_model):
    # 1. split on line breaks and drop any empty lines
    lines = lyrics.split("\n")
    lines = [line for line in lines if line.strip()]

    # 2. count each line with model.tokenizer, passing in add_special_tokens=False
    line_lengths = [len(st_model.tokenizer.encode(line, add_special_tokens=False)) for line in lines]

    # group lines into chunks of about 380 words (or less) then start the next chunk "overlap" lines back
    chunks = []
    current_chunk = []
    current_length = 0
    for i, (line, length) in enumerate(zip(lines, line_lengths)):
        if current_length + length > CHUNK_LIMIT and current_chunk:
            chunks.append("\n".join(current_chunk))
            current_chunk = current_chunk[-overlap_lines:]  # keep the last "overlap_lines" lines
            current_length = sum(len(st_model.tokenizer.encode(line, add_special_tokens=False)) for line in current_chunk)
        current_chunk.append(line)
        current_length += length
    if current_chunk:
        chunks.append("\n".join(current_chunk))

    return chunks

# An embedding function that takes those chunks, embeds them all in one model.encode(...) call, averages the vectors weighted by the word-piece counts, and scales the result to length 1 (divide by its np.linalg.norm).
def embed_lyrics(lyrics, st_model, overlap_lines=4):
    chunks = chunk_lyrics(lyrics, overlap_lines=overlap_lines, st_model=st_model)
    embeddings = st_model.encode(chunks, convert_to_numpy=True)

    # weight each embedding by the number of word pieces in its chunk
    chunk_lengths = [len(st_model.tokenizer.encode(chunk, add_special_tokens=False)) for chunk in chunks]

    # average the embeddings weighted by the chunk lengths
    avg_embedding = average_and_normalize(embeddings, weight=np.array(chunk_lengths))
    
    return avg_embedding

def average_and_normalize(vectors, weight = None):
    # take a 2d array of vector
    if weight is not None:
        weighted_vectors = vectors * weight[:, np.newaxis]
        avg_vector = np.sum(weighted_vectors, axis=0) / np.sum(weight)
    else:
        avg_vector = np.mean(vectors, axis=0)

    # normalize to length 1
    avg_vector /= np.linalg.norm(avg_vector)
    return avg_vector

def vector_to_blob(vector):
    # convert a 1d numpy array to a blob for sqlite3
    return np.asarray(vector, dtype=np.float32).tobytes()

def blob_to_vector(blob):
    # convert a blob from sqlite3 to a 1d numpy array
    return np.frombuffer(blob, dtype=np.float32)

def load_embedding_model(model_name=MODEL_NAME):
    """Load a sentence-transformers model."""
    return SentenceTransformer(model_name)

def main():
    # make sure EMBEDDING_VERSION does not exist in the database yet
    db_path = PROJECT_ROOT / "data" / "music_analysis.db"
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        # select a row from embedding_runs where embedding_version = EMBEDDING_VERSION to test if this embedding has been run before 
        cursor.execute("SELECT * FROM embedding_runs WHERE embedding_version = ?", (EMBEDDING_VERSION,))
        if cursor.fetchone() is not None:
            print(f"Embedding version {EMBEDDING_VERSION} already exists in the database. Exiting.")
            sys.exit(1)

    # load the model
    tracks = load_tracks_for_embeddings(db_path=db_path)

    model = load_embedding_model()

    # embed every track
    embeddings = []
    for index, row in tracks.iterrows():
        track_id = row["track_id"]
        lyrics = row["lyrics"]
        embedding = embed_lyrics(lyrics, model, overlap_lines=OVERLAP_LINES)
        # if a row has zero chunks, print its track ID and exit
        if embedding is None:
            print(f"Track ID {track_id} has no chunks after chunking. Exiting.")
            sys.exit(1)
        embeddings.append(embedding)
        print(f"Embedded track {index + 1}/{len(tracks)} (track_id={track_id})")

    # stack and check
    # np.vstack the list of vectors into an array
    embeddings_array = np.vstack(embeddings)
    # assert the shape is (n_tracks, embedding_dim)
    assert embeddings_array.shape[0] == tracks.shape[0], f"Expected {tracks.shape[0]} embeddings, got {embeddings_array.shape[0]}"
    # assert every row has length 1 (np.linalg.norm)
    norms = np.linalg.norm(embeddings_array, axis=1)
    assert np.allclose(norms, 1), "Not all embeddings are normalized to length 1"

    # album and artist vectors
    # load album_counted_track view joining to album to get artist_id into a dataframe
    album_tracks_query = """
    SELECT album_counted_track.album_id, 
        album.artist_id, 
        album_counted_track.track_id
    FROM album_counted_track
    JOIN album ON album_counted_track.album_id = album.id
    """
    with sqlite3.connect(db_path) as conn:
        album_tracks_df = pd.read_sql_query(album_tracks_query, conn)

    # map each track_id to its row in the vector array
    # a dictionary built with dict(zip(track_ids, range(len(track_ids)))) where track_ids is the list of track IDs in the same order as the embeddings array
    track_id_to_index = dict(zip(tracks["track_id"], range(len(tracks))))

    # group the dataframe by album_id
    album_groups = album_tracks_df.groupby("album_id")

    # turn each group's track_ids into row numbers with the dictionary, select the rows from my vector array, and pass them to average_and_normalize without weights
    album_embeddings = {}
    for album_id, group in album_groups:
        track_ids = group["track_id"].tolist()
        row_indices = [track_id_to_index[track_id] for track_id in track_ids if track_id in track_id_to_index]
        album_vectors = embeddings_array[row_indices]
        album_embedding = average_and_normalize(album_vectors)
        album_embeddings[album_id] = album_embedding

    # check the number of albums equals the distinct album_ids in the dataframe
    assert len(album_embeddings) == album_tracks_df["album_id"].nunique(), f"Expected {album_tracks_df['album_id'].nunique()} album embeddings, got {len(album_embeddings)}"
    # check every album vector has length 1
    album_norms = np.linalg.norm(np.vstack(list(album_embeddings.values())), axis=1)
    assert np.allclose(album_norms, 1), "Not all album embeddings are normalized to length 1"

    # artist vectors
    # group the dataframe by artist_id
    artist_groups = album_tracks_df.groupby("artist_id")

    # turn each group's track_ids into row numbers with the dictionary, select the rows from my vector array, and pass them to average_and_normalize without weights
    artist_embeddings = {}
    for artist_id, group in artist_groups:
        track_ids = group["track_id"].tolist()
        row_indices = [track_id_to_index[track_id] for track_id in track_ids if track_id in track_id_to_index]
        artist_vectors = embeddings_array[row_indices]
        artist_embedding = average_and_normalize(artist_vectors)
        artist_embeddings[artist_id] = artist_embedding

    # check the number of artists equals the distinct artist_ids in the dataframe
    assert len(artist_embeddings) == album_tracks_df["artist_id"].nunique(), f"Expected {album_tracks_df['artist_id'].nunique()} artist embeddings, got {len(artist_embeddings)}"

    # test run
    # print number of album and artist vectors
    print(f"Generated {len(album_embeddings)} album embeddings and {len(artist_embeddings)} artist embeddings.")
    # dot product of two taylor swift albums (reputation and the tortured poets department) to see if they are similar
    # rep id: 10
    # ttpd id: 27
    rep_vector = album_embeddings[10]
    ttpd_vector = album_embeddings[27]
    similarity = np.dot(rep_vector, ttpd_vector)
    print(f"Dot product of Taylor Swift albums (reputation and the tortured poets department): {similarity:.4f}")

    # compare taylor swift and green day
    # taylor swift id: 5
    # green day id: 8
    taylor_vector = artist_embeddings[5]
    green_day_vector = artist_embeddings[8]
    similarity = np.dot(taylor_vector, green_day_vector)
    print(f"Dot product of Taylor Swift and Green Day: {similarity:.4f}")

    # build settings dict with model name, max_tokens, overlap_lines, version, date, number of tracks, and sentence_transformers version
    settings = {
        "model_name": MODEL_NAME,
        "max_tokens": CHUNK_LIMIT,
        "overlap_lines": OVERLAP_LINES,
        "version": EMBEDDING_VERSION,
        "n_tracks": len(tracks),
        "sentence_transformers_version": sentence_transformers_version,
    }

    # connect and turn on foreign keys
    with closing(sqlite3.connect(db_path)) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        cursor = conn.cursor()

        with conn:
            runs_insert = "INSERT INTO embedding_runs (embedding_version, model_name, max_tokens, overlap_lines, n_tracks, settings) VALUES (?, ?, ?, ?, ?, ?)"
            cursor.execute(runs_insert, (EMBEDDING_VERSION, MODEL_NAME, CHUNK_LIMIT, OVERLAP_LINES, len(tracks), str(settings)))
            print(f"Inserted {cursor.rowcount} rows into embedding_runs.")

            track_insert = "INSERT INTO track_embedding (track_id, embedding_version, vector, n_chunks) VALUES (?, ?, ?, ?)"
            cursor.executemany(track_insert, [(row["track_id"], EMBEDDING_VERSION, vector_to_blob(embedding), len(chunk_lyrics(row["lyrics"], overlap_lines=OVERLAP_LINES, st_model=model))) for index, row in tracks.iterrows() for embedding in [embeddings[index]]])
            print(f"Inserted {cursor.rowcount} rows into track_embeddings.")

            album_insert = "INSERT INTO album_embedding (album_id, embedding_version, vector, n_tracks) VALUES (?, ?, ?, ?)"
            cursor.executemany(album_insert, [(album_id, EMBEDDING_VERSION, vector_to_blob(embedding), len(album_groups.get_group(album_id))) for album_id, embedding in album_embeddings.items()])
            print(f"Inserted {cursor.rowcount} rows into album_embeddings.")

            artist_insert = "INSERT INTO artist_embedding (artist_id, embedding_version, vector, n_tracks) VALUES (?, ?, ?, ?)"
            cursor.executemany(artist_insert, [(artist_id, EMBEDDING_VERSION, vector_to_blob(embedding), len(artist_groups.get_group(artist_id))) for artist_id, embedding in artist_embeddings.items()])
            print(f"Inserted {cursor.rowcount} rows into artist_embeddings.")

            conn.commit()

    
        
            
if __name__ == "__main__":
    main()

