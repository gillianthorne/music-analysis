import os
import json
import sqlite3
from transformers import pipeline

from src.db.read_from_db import get_lyrics_and_track_ids_by_album_id
from src.db.write_to_db import write_or_update_track_classification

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
    # split the lyrics by verse, then split each verse by line, and if the verse is longer than 12 lines, we split it into chunks of 12 lines each
    split_by_verse = lyrics.split("\n\n")

    # i can tweak the split break if something goes wrong, such as if 12 lines is too many tokens
    split_break = 8

    properly_split_lyrics = []
    # loop through each verse
    for lyric in split_by_verse:
        # if it's an empty line, skip it
        if lyric == "":
            continue
        # split the verse by line
        split_with_newline = lyric.split("\n")
        # if the verse is longer than 12 lines, we split it into chunks of 12 lines each
        if len(split_with_newline) > split_break:
            # split at 12 lines if the verse is longer than two lines
            split_with_newline = [split_with_newline[i:i + split_break] for i in range(0, len(split_with_newline), split_break)]
            for chunk in split_with_newline:
                properly_split_lyrics.append("\n".join(chunk))
        # otherwise append as-is
        else:
            properly_split_lyrics.append(lyric)
    return properly_split_lyrics

def classify_lyrics(lyrics):
    # split the lyrics into chunks of 12 lines each, then classify each chunk and return the results
    split_lyrics_list = split_lyrics(lyrics)
    results = []
    for lyric in split_lyrics_list:
        result = classifier(lyric)
        results.append(result[0])
    return results

def merge_results(results):
    # merge the results into a single dict with the label as the key and the score as the value, with all scores added together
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
    # normalize the results by averaging out the scores
    normalized_results = {}
    for label, score in merged_results.items():
        normalized_results[label] = score / result_length
    return normalized_results

def sort_results(normalized_results):
    # sort the results by score in descending order
    sorted_results = dict(sorted(normalized_results.items(), key=lambda item: item[1], reverse=True))
    return sorted_results

def get_overarching_sentiment(sorted_results):
    with open(sentiment_file_path, "r") as f:
        sentiment_classifications = json.load(f)

    # go through every song and count how many moods appear in each song
    sentiments = {}
    for mood in sorted_results.keys():
        for sentiment, moods in sentiment_classifications.items():
            if mood in moods:
                if sentiment in sentiments.keys():
                    sentiments[sentiment] += 1
                else:
                    sentiments[sentiment] = 1

    sorted_sentiments = dict(sorted(sentiments.items(), key=lambda item: item[1], reverse=True))
    sorted_sentiments_list = [{"task": "overarching_sentiment", "label": k, "score": v} for k, v in sorted_sentiments.items()]
    return sorted_sentiments_list

def sentiment_analysis(album_id):
    conn = sqlite3.connect("data/music_analysis.db")
    lyrics = get_lyrics_and_track_ids_by_album_id(conn, album_id)
    for lyric, track_id in lyrics:
        results = classify_lyrics(lyric)
        merged_results = merge_results(results)
        normalized_results = normalize_results(merged_results, len(results))
        sorted_results = sort_results(normalized_results)
        try:
            # we need all results for the database then top 10 results for the overarching sentiment
            # they're created differently because the overarching sentiment is based on the top 10 results, but we want to store all results in the database
            all_results = [{"task": "sentiment", "label": k, "score": v} for k, v in sorted_results.items()]
            for result in all_results:
                try:
                    write_or_update_track_classification(conn, track_id, result)
                except Exception as err:
                    print(f"Error writing sentiment result to database: {err}")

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
    album_ids = [4]
    for album_id in album_ids:
        print(f"Performing sentiment analysis for album ID {album_id}...")
        try:
            sentiment_analysis(album_id)
            print(f"Sentiment analysis completed for album ID {album_id}.")
        except Exception as e:
            print(f"An error occurred while performing sentiment analysis for album ID {album_id}. It will have to be handled separately. Error: {e}")
