from contextlib import closing

from .config import INIT, MAX_DF, MAX_ITER, MIN_DF, MODELS_PATH, MODEL_VERSION, N_TOPICS, RANDOM_STATE, RANDOM_STATE, SUBLINEAR_TF, TOPIC_LABELS
from .modelling import get_top_words, score_coherence, normalize_weights, save_model, load_model, weights_to_long
from .data import load_remix_tracks, load_tracks
from .preprocess import preprocess_lyric
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import NMF
import numpy as np
import sqlite3
import sys
import pandas as pd
from gensim.corpora import Dictionary
from sklearn import __version__ as sklearn_version
import json


def main():
    # part one: setup and fitting
    # first check if the model version already exists in the database
    if (MODELS_PATH / MODEL_VERSION).exists():
        print(f"Model version {MODEL_VERSION} already exists. Exiting.")
        sys.exit(1)

    # check if topic_model_run table has this model_version:
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM model_runs WHERE model_version = ?", (MODEL_VERSION,))
    count = cursor.fetchone()[0]    
    if count > 0:
        print(f"Model version {MODEL_VERSION} already exists in the database. Exiting.")
        sys.exit(1)
    conn.close()

    # load tracks and preprocess lyrics
    df = load_tracks()
    df["processed"] = df["lyrics"].apply(preprocess_lyric)

    # vectorize and fit NMF model
    vectorizer = TfidfVectorizer(
        min_df=MIN_DF,
        max_df=MAX_DF,
        sublinear_tf=SUBLINEAR_TF
    )
    X = vectorizer.fit_transform(df["processed"])

    nmf = NMF(
        n_components=N_TOPICS,
        init=INIT,
        random_state=RANDOM_STATE,
        max_iter=MAX_ITER,
    )
    W = nmf.fit_transform(X)

    # stop on zero rows (tracks with no lyrics or only stopwords)
    if np.any(W.sum(axis=1) == 0):
        print("Warning: Some tracks have no lyrics or only stopwords. Their topic weights will be all zeros.")
        # print the exact track IDs of the zero rows
        zero_rows = np.where(W.sum(axis=1) == 0)[0]
        print(f"Track IDs with zero rows: {df.iloc[zero_rows]['id'].tolist()}")
        print("Exiting to avoid saving a model with zero rows. Please check your data.")
        sys.exit(1)

    # temporarily print W shape and top words for each topic to verify the model is working
    feature_names = vectorizer.get_feature_names_out()
    top_words = get_top_words(nmf, feature_names)

    # part two: building the results
    # keep raw row sums, then normalize to sum to 1 for each track
    W_normalized = normalize_weights(W)
    # assert that the normalized weights sum to 1 for each track
    assert np.allclose(W_normalized.sum(axis=1), 1), "Normalized weights do not sum to 1 for all tracks."
    print("Normalized weights sum to 1 for all tracks.")

    # weights in long format
    weights_long = weights_to_long(W_normalized, df["track_id"].to_numpy(), MODEL_VERSION)
    # assert that the long format has the correct number of rows: n_tracks * n_topics
    assert len(weights_long) == len(df) * N_TOPICS, "Long format weights do not have the correct number of rows."

    print("Long format weights have the correct number of rows.")

    # fit strength data frame
    # a data frame with three columns: track_id (same .to_numpy()), model_version, fit_strength (the sum of the non-normalized weights for each track)
    fit_strength_df = pd.DataFrame({
        "track_id": df["track_id"].to_numpy(),
        "model_version": MODEL_VERSION,
        "fit_strength": W.sum(axis=1)
    })

    # coherence score
    texts = df["processed"].str.split().tolist()
    dictionary = Dictionary(texts)

    score, per_topic = score_coherence(top_words, texts, dictionary)
    print(f"Overall coherence score: {score}")

    if len(TOPIC_LABELS) != N_TOPICS:
        print(f"Warning: Number of topic labels ({len(TOPIC_LABELS)}) does not match number of topics ({N_TOPICS}). Labels will be set to None.")
    # topics dataframe
    topics_df = pd.DataFrame({
        "model_version": MODEL_VERSION,
        "topic": range(N_TOPICS),
        "label": TOPIC_LABELS if len(TOPIC_LABELS) == N_TOPICS else [None] * N_TOPICS,
        "description": [None] * N_TOPICS,
        "top_words": [", ".join(words) for words in top_words],
        "coherence_cv": per_topic
    })

    # run row and settings dict
    settings = {
        "min_df": MIN_DF,
        "max_df": MAX_DF,
        "sublinear_tf": SUBLINEAR_TF,
        "n_topics": N_TOPICS,
        "init": INIT,
        "random_state": RANDOM_STATE,
        "max_iter": MAX_ITER,
        "model_version": MODEL_VERSION,
        "number_of_tracks": len(df),
        "date": pd.Timestamp.now().strftime("%Y-%m-%d"),
        "sklearn_version": sklearn_version
    }

    settings = json.dumps(settings, indent=4)

    run_row = {
        "model_version": MODEL_VERSION,
        "n_topics": N_TOPICS,
        "n_tracks": len(df),
        "settings": settings,
        "coherence_cv": score
    }

    # part three: scoring the alternates
    remix_tracks = load_remix_tracks()

    if remix_tracks.empty:
        print("No remix tracks found. Skipping scoring of alternates.")
    else:
        remix_tracks["processed"] = remix_tracks["lyrics"].apply(preprocess_lyric)
        
        # transform but don't fit
        remix_X = vectorizer.transform(remix_tracks["processed"])
                
        remix_W = nmf.transform(remix_X)

        # zero sum check for remix tracks
        if np.any(remix_W.sum(axis=1) == 0):
            print("Warning: Some remix tracks have no lyrics or only stopwords. Their topic weights will be all zeros.")
            zero_rows = np.where(remix_W.sum(axis=1) == 0)[0]
            print(f"Remix Track IDs with zero rows: {remix_tracks.iloc[zero_rows]['track_id'].tolist()}")
            print("Exiting to avoid saving a model with zero rows for remix tracks. Please check your data.")
            sys.exit(1)

        # normalize weights for remix tracks
        remix_W_normalized = normalize_weights(remix_W)
        # assert that the normalized weights sum to 1 for each track
        assert np.allclose(remix_W_normalized.sum(axis=1), 1), "Normalized weights do not sum to 1 for all remix tracks."
        print("Normalized weights sum to 1 for all remix tracks.")

        # fit strength for remix tracks
        remix_fit_strength_df = pd.DataFrame({
            "track_id": remix_tracks["track_id"].to_numpy(),
            "model_version": MODEL_VERSION,
            "fit_strength": remix_W.sum(axis=1)
        })

        # reshape and combine
        remix_weights_long = weights_to_long(remix_W_normalized, remix_tracks["track_id"].to_numpy(), MODEL_VERSION)
        weights_all = pd.concat([weights_long, remix_weights_long], ignore_index=True)

        fit_strength_all = pd.concat([fit_strength_df, remix_fit_strength_df], ignore_index=True)
        # check no duplicate (track_id, topic) pairs in weights_all
        if weights_all.duplicated(subset=["track_id", "topic"]).any():
            print("Error: Duplicate (track_id, topic) pairs found in combined weights. Exiting.")
            sys.exit(1)

        # check no duplicate (track_id) in fit_strength_all
        if fit_strength_all.duplicated(subset=["track_id"]).any():
            print("Error: Duplicate track_id found in combined fit strength. Exiting.")
            sys.exit(1)

        print("Combined weights and fit strength have no duplicates. Ready for database insertion.")

    # part four: saving to database
    with closing(sqlite3.connect("data/music_analysis.db")) as conn:
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        
        with conn:
            # insert run row using named parameters
            cursor.execute("""
                INSERT INTO model_runs (model_version, n_topics, n_tracks, settings, coherence_cv)
                VALUES (:model_version, :n_topics, :n_tracks, :settings, :coherence_cv)
            """, {
                "model_version": run_row["model_version"],
                "n_topics": run_row["n_topics"],
                "n_tracks": run_row["n_tracks"],
                "settings": run_row["settings"],
                "coherence_cv": run_row["coherence_cv"]
            })

            # insert topics with ? placeholders
            cursor.executemany("""
                INSERT INTO model_topics (model_version, topic, label, description, top_words, coherence_cv)
                VALUES (?, ?, ?, ?, ?, ?)
            """, topics_df[["model_version", "topic", "label", "description", "top_words", "coherence_cv"]].values.tolist())

            # insert weights with ? placeholders
            cursor.executemany("""
                INSERT INTO model_weights (track_id, model_version, topic, weight)
                VALUES (?, ?, ?, ?)
            """, weights_all[["track_id", "model_version", "topic", "weight"]].values.tolist())

            # insert fit strength with ? placeholders
            cursor.executemany("""
                INSERT INTO fit_strength (track_id, model_version, fit_strength)
                VALUES (?, ?, ?)
            """, fit_strength_all[["track_id", "model_version", "fit_strength"]].values.tolist())


            # i don't know why i am json.loads here and json.dumps in the save_model function, but it works and i don't want to break it
            save_model(vectorizer, nmf, json.loads(settings), MODEL_VERSION)

    # print summary after the block with model versions and how many rows went into each table
    print(f"Model version {MODEL_VERSION} saved to database.")
    print(f"Inserted {len(topics_df)} rows into model_topics.")
    print(f"Inserted {len(weights_all)} rows into model_weights.")
    print(f"Inserted {len(fit_strength_all)} rows into fit_strength.")

    






if __name__ == "__main__":
    main()