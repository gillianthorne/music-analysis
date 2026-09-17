import json
import sys

from dotenv import load_dotenv
import os
import requests
import pyinputplus as pyip

load_dotenv(".env")
KEY = os.getenv("DISCOG_KEY")
SECRET = os.getenv("DISCOG_SECRET")

# change this before you select an album, this is just a placeholder for the path to write the tracklist to
def ask_for_artist():
    artist = input("What artist are you looking for? ")
    return artist

# step 1: get the album id
def ask_for_album():
    album = input("What album are you looking for? ")
    return album

def get_album_choices(album):
    url = f"https://api.discogs.com/database/search?query={album}&type=release&format=cd&key={KEY}&secret={SECRET}&per_page=10"
    result = requests.get(url)
    data = result.json()

    # if nothing is found, we end early.
    if len(data) == 0:
        print("No matches found.")
        sys.exit()

    records = {f"{record["title"]} ({record["year"]}, {record["country"]}) - CATNO {record["catno"]}": record["id"] for record in data["results"][0:10]}

    return records

def choose_record(records):
    record_list = list(records.keys())
    record_list.append("None of these.")

    # prompt the user to select the 
    selected_record = pyip.inputMenu(choices=record_list, prompt="Which album would you like to select? Use number input. \n", numbered=True)

    if selected_record == "None of these.":
        print("No records selected. Try again with a different query.")
        sys.exit()

    return records[selected_record]


# step 2: get the track listings

def get_tracklist(release_id):
    url = f"https://api.discogs.com/releases/{release_id}"
    result = requests.get(url)
    data = result.json()

    # something goes wrong, throw a warning, quit
    if len(data) == 0:
        print("Something went wrong, no data for that record exists.")
        sys.exit()

    return data["tracklist"]

def transform_tracklist(tracklist):
    # transform the tracklist into a list of dicts with the position, title, and duration
    transformed_tracklist = []
    for track in tracklist:
        transformed_tracklist.append({
            "position": track["position"],
            "title": track["title"],
            "duration": track["duration"]
        })
    return transformed_tracklist
    
def write_tracklist_to_file(tracklist, artist, album):
    # format the artist and album names to match the tracklist path so the only two variables that need to be changed are the artist and album names
    artist_formatted = artist.lower().replace(" ", "_")
    album_formatted = album.lower().replace(" ", "_")
    tracklist_path = f"data/tracklists/{artist_formatted}/{album_formatted}.json"

    # make sure the directory exists
    os.makedirs(os.path.dirname(tracklist_path), exist_ok=True)

    # write the tracklist to a file
    with open(tracklist_path, "w") as f:
        json.dump(tracklist, f)


if __name__ == "__main__":
    artist = ask_for_artist()
    album = ask_for_album()
    records = get_album_choices(album)
    release_id = choose_record(records)
    tracklist = get_tracklist(release_id)
    transformed_tracklist = transform_tracklist(tracklist)
    write_tracklist_to_file(transformed_tracklist, artist, album)