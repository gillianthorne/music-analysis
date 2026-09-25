import argparse
import os
import sqlite3
import sys

from pymediainfo import MediaInfo

import sqlite3
from src.db.write_to_db import write_or_update_track_metrics, get_or_create_album, get_or_create_artist, get_or_create_track
from src.metadata.get_track_metadata import extract_track_metrics

def parse_args():
    """Parse and validate the command-line options used by this script.

    The folder mode needs both artist and album names so the extracted tracks
    can be attached to the correct records in the database. Artist and album
    values supplied without a folder are retained by argparse but have no
    effect on the current workflow, so the user is warned about them.
    """
    parser = argparse.ArgumentParser(description="Get tracklist and lyrics for an album.")
    parser.add_argument("--artist", required=False, help="The artist of the album.")
    parser.add_argument("--album", required=False, help="The name of the album.")
    parser.add_argument("--folder", required=False, help="The folder where the ripped album is stored.")
    args = parser.parse_args()

    # A folder identifies the audio files to process, while artist and album
    # identify the database records that should own the resulting metrics.
    if args.folder and (not args.artist or not args.album):
        parser.error("If --folder is provided, --artist and --album must also be provided.")

    # Keep this as a warning rather than an error for compatibility with the
    # existing command-line behavior. The values are ignored by main() when no
    # folder is supplied.
    if (args.artist or args.album) and not args.folder:
        print("--artist or --album provided without folder will be ignored.", file=sys.stderr)

    # Parse once more to return the same validated argument namespace. This is
    # intentionally kept unchanged from the original implementation.
    return parser.parse_args()

def get_tracklist_from_folder(folder):
    """Return sorted metadata for every FLAC file below ``folder``.

    MediaInfo supplies the track number, title, and duration embedded in each
    audio file. The returned dictionaries contain the fields required by the
    database helpers as well as the path needed for metric extraction.
    """
    tracklist = []

    # os.walk also visits nested directories, which allows a ripped album to
    # contain additional directory structure without special handling here.
    for root, dirs, files in os.walk(folder):
        for file in files:
            if file.endswith(".flac"):
                file_path = os.path.join(root, file)

                # MediaInfo exposes container and stream metadata through its
                # track objects. The first track is the one containing the
                # audio-file metadata used by this script.
                mediainfo = MediaInfo.parse(file_path)
                metadata = mediainfo.tracks[0].to_data()
                tracklist.append({
                    "position": metadata["track_name_position"],
                    "title": metadata["title"],
                    # duration is in the format of "00:00:00.000", we want to get the mm:ss part and remove the milliseconds
                    "duration": metadata["other_duration"][-1][3:8],
                    "file_path": file_path
                })

    # Directory traversal order is not guaranteed, so sort explicitly by the
    # embedded track position before writing records to the database.
    return sorted(tracklist, key=lambda x: x["position"])  # sort by track


def main():
    """Extract and persist metrics for every FLAC track in an album folder."""
    args = parse_args()
    folder = args.folder
    artist = args.artist
    album = args.album

    # The database path is relative to the project root, so this script should
    # be launched from that root (for example, ``python -m ...`` there).
    conn = sqlite3.connect("data/music_analysis.db")

    # Read the album's embedded metadata first, then ensure its artist and
    # album rows exist so each track can reference the correct album ID.
    tracklist = get_tracklist_from_folder(folder)
    artist_id = get_or_create_artist(conn, artist.replace("_", " "))
    album_id = get_or_create_album(conn, album.replace("_", " "), artist_id)

    for track in tracklist:
        # Create or reuse the track row before storing metrics that reference
        # that row through its primary key.
        track_id = get_or_create_track(conn, track, album_id)

        # Metric extraction operates on the source audio file. The database
        # helper handles inserting a new metric record or updating an existing
        # one for this track.
        metrics = extract_track_metrics(track["file_path"])
        write_or_update_track_metrics(conn, track_id, metrics)
        print(f"Track metrics written to database for track: {track['title']}")


if __name__ == "__main__":
    main()