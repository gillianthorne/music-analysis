import os
import json
import sqlite3
from transformers import pipeline

from src.db.read_from_db import get_lyrics_and_track_ids_by_album_id
from src.db.write_to_db import write_or_update_track_classification

# Load the emotion classifier once when the module starts so all lyric chunks
# in an album share the same model instance.
classifier = pipeline(
    "sentiment-analysis", 
    model="SamLowe/roberta-base-go_emotions",
    top_k=None
)

album_name = "reputation"
artist_name = "taylor_swift"
lyric_file_path = os.path.join("data", "lyrics", artist_name, album_name)
sentiment_file_path = os.path.join("data", "overarching_sentiments.json")

def split_lyrics(lyrics):
    """Split lyrics into non-empty chunks suitable for model inference.

    Blank lines are treated as verse boundaries. Longer verses are divided
    into smaller line-based chunks so each classifier request stays within a
    manageable input size.
    """
    # Preserve verse boundaries where possible, then split only verses that
    # exceed the configured maximum chunk length.
    split_by_verse = lyrics.split("\n\n")

    # This is a line limit rather than a token limit. It can be adjusted if the
    # model's tokenizer produces inputs that are too large or too small.
    split_break = 8

    properly_split_lyrics = []
    for lyric in split_by_verse:
        # Ignore empty verse blocks created by repeated blank lines.
        if lyric == "":
            continue

        # Split each verse into lines so long verses can be divided without
        # losing their original order.
        split_with_newline = lyric.split("\n")
        if len(split_with_newline) > split_break:
            # Produce consecutive chunks of at most split_break lines.
            split_with_newline = [split_with_newline[i:i + split_break] for i in range(0, len(split_with_newline), split_break)]
            for chunk in split_with_newline:
                properly_split_lyrics.append("\n".join(chunk))
        else:
            # Keep short verses intact so their local context is preserved.
            properly_split_lyrics.append(lyric)
    return properly_split_lyrics

def classify_lyrics(lyrics):
    """Classify each lyric chunk and return its emotion score list."""
    split_lyrics_list = split_lyrics(lyrics)
    results = []
    for lyric in split_lyrics_list:
        # The classifier returns one list of label scores for each input
        # string; retain that result for later aggregation across the track.
        result = classifier(lyric)
        results.append(result[0])
    return results

def merge_results(results):
    """Sum scores for matching emotion labels across lyric chunks."""
    merged_results = {}
    for result in results:
        for r in result:
            label = r["label"]
            score = r["score"]
            if label in merged_results:
                merged_results[label] += score
            else:
                merged_results[label] = score

    return merged_results

def normalize_results(merged_results, result_length):
    """Average each accumulated score over the number of lyric chunks."""
    normalized_results = {}
    for label, score in merged_results.items():
        normalized_results[label] = score / result_length
    return normalized_results

def sort_results(normalized_results):
    """Return emotion scores ordered from highest to lowest confidence."""
    sorted_results = dict(sorted(normalized_results.items(), key=lambda item: item[1], reverse=True))
    return sorted_results

def get_overarching_sentiment(sorted_results):
    """Map top emotion labels to broader sentiment categories.

    The mapping in ``overarching_sentiments.json`` groups detailed model
    emotions into higher-level categories. Each matching detailed label adds
    one count to its broader category.
    """
    # Load the grouping configuration at call time so the current JSON file is
    # used whenever overarching sentiment is calculated.
    with open(sentiment_file_path, "r") as f:
        sentiment_classifications = json.load(f)

    # Count how many of the selected detailed emotions belong to each broader
    # sentiment category.
    sentiments = {}
    for mood in sorted_results.keys():
        for sentiment, moods in sentiment_classifications.items():
            if mood in moods:
                if sentiment in sentiments.keys():
                    sentiments[sentiment] += 1
                else:
                    sentiments[sentiment] = 1

    # Return the category counts in descending order using the same record
    # shape as the other classification results stored in the database.
    sorted_sentiments = dict(sorted(sentiments.items(), key=lambda item: item[1], reverse=True))
    sorted_sentiments_list = [{"task": "overarching_sentiment", "label": k, "score": v} for k, v in sorted_sentiments.items()]
    return sorted_sentiments_list

def sentiment_analysis(album_id):
    """Run lyric sentiment analysis for every track in an album."""
    # Fetch lyrics together with their track IDs so each classification can be
    # written back to the correct database row.
    conn = sqlite3.connect("data/music_analysis.db")
    lyrics = get_lyrics_and_track_ids_by_album_id(conn, album_id)
    for lyric, track_id in lyrics:
        results = classify_lyrics(lyric)
        merged_results = merge_results(results)
        normalized_results = normalize_results(merged_results, len(results))
        sorted_results = sort_results(normalized_results)
        try:
            # Store every detailed emotion, while using only the ten highest
            # scoring labels to derive the broader sentiment categories.
            all_results = [{"task": "sentiment", "label": k, "score": v} for k, v in sorted_results.items()]
            for result in all_results:
                try:
                    write_or_update_track_classification(conn, track_id, result)
                except Exception as err:
                    print(f"Error writing sentiment result to database: {err}")

            # Limit the mapping input to the track's ten strongest emotions.
            top_results = {k: v for k, v in list(sorted_results.items())[:10]}
            try:
                overarching_sentiment = get_overarching_sentiment(top_results)
                print(f"Overarching sentiment for track ID {track_id}: {overarching_sentiment}")
                for overarching_result in overarching_sentiment:
                    write_or_update_track_classification(conn, track_id, overarching_result)
            except Exception as err:
                print(f"Error writing overarching sentiment to database: {err}")

        except Exception as err:
            print(f"Error getting overarching sentiment: {err}")

if __name__ == "__main__":
    # Analyze each requested album independently so a failure in one album is
    # reported without preventing later album IDs from being attempted.
    album_ids = [4]
    for album_id in album_ids:
        print(f"Performing sentiment analysis for album ID {album_id}...")
        try:
            sentiment_analysis(album_id)
            print(f"Sentiment analysis completed for album ID {album_id}.")
        except Exception as e:
            print(f"An error occurred while performing sentiment analysis for album ID {album_id}. It will have to be handled separately. Error: {e}")
