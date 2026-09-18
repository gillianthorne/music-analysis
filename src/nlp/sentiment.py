import os
import json
from transformers import pipeline

classifier = pipeline(
    "sentiment-analysis", 
    model="SamLowe/roberta-base-go_emotions",
    top_k=None
)

file_path = "data/lyrics/taylor_swift/evermore/"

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
    with open("data/overarching_sentiments.json", "r") as f:
        sentiment_classifications = json.load(f)
    # go through every song and count how many moods appear in each song
    for label, score in sorted_results:
        print(label, score)

if __name__ == "__main__":
    for file in os.listdir(file_path):
        if file.endswith(".txt"):
            with open(os.path.join(file_path, file), "r") as f:
                lyrics = f.read()
                
            results = classify_lyrics(lyrics)
            merged_results = merge_results(results)
            normalized_results = normalize_results(merged_results, len(results))
            sorted_results = sort_results(normalized_results)
            # print(sorted_results)
            try:
                top_four = {k: v for k, v in list(sorted_results.items())[:4]}
                overarching_sentiment = get_overarching_sentiment(top_four)
            except Exception as err:
                print(f"Error getting overarching sentiment for {file}: {err}")
            # print(f"Results for {file}:")
            # for label, score in sorted_results.items():
            #     print(f"{label}: {score:.4f}")
