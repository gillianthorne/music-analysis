import argparse
import os
import sqlite3
import sys

from pymediainfo import MediaInfo

import sqlite3
from src.db.write_to_db import write_or_update_track_metrics, get_or_create_album, get_or_create_artist, get_or_create_track
from src.metadata.get_track_metadata import extract_track_metrics

def parse_args():
    parser = argparse.ArgumentParser(description="Get tracklist and lyrics for an album.")
    parser.add_argument("--artist", required=False, help="The artist of the album.")
    parser.add_argument("--album", required=False, help="The name of the album.")
    parser.add_argument("--folder", required=False, help="The folder where the ripped album is stored.")
    args = parser.parse_args()
    if args.folder and (not args.artist or not args.album):
        parser.error("If --folder is provided, --artist and --album must also be provided.")
    if (args.artist or args.album) and not args.folder:
        print("--artist or --album provided without folder will be ignored.", file=sys.stderr)
    return parser.parse_args()

def get_tracklist_from_folder(folder):
    tracklist = []

    for root, dirs, files in os.walk(folder):
        for file in files:
            if file.endswith(".flac"):
                file_path = os.path.join(root, file)
                mediainfo = MediaInfo.parse(file_path)
                metadata = mediainfo.tracks[0].to_data()
                tracklist.append({
                    "position": metadata["track_name_position"],
                    "title": metadata["title"],
                    # duration is in the format of "00:00:00.000", we want to get the mm:ss part and remove the milliseconds
                    "duration": metadata["other_duration"][-1][3:8],
                    "file_path": file_path
                })
    return sorted(tracklist, key=lambda x: x["position"])  # sort by track


def main():
    args = parse_args()
    folder = args.folder
    artist = args.artist
    album = args.album

    conn = sqlite3.connect("data/music_analysis.db")


    tracklist = get_tracklist_from_folder(folder)
    artist_id = get_or_create_artist(conn, artist.replace("_", " "))
    album_id = get_or_create_album(conn, album.replace("_", " "), artist_id)

    for track in tracklist:
        track_id = get_or_create_track(conn, track, album_id)
        metrics = extract_track_metrics(track["file_path"])
        write_or_update_track_metrics(conn, track_id, metrics)
        print(f"Track metrics written to database for track: {track['title']}")


if __name__ == "__main__":
    main()