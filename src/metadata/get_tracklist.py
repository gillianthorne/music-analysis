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
artist = "Taylor Swift"
artist_formatted = artist.lower().replace(" ", "_")

# step 1: get the album id

# ask the user for their album, add it to the url query, and use requests to get it
album = input("What album are you looking for? ")
album_formatted = album.lower().replace(" ", "_")
url = f"https://api.discogs.com/database/search?query={album}&type=release&format=cd&key={KEY}&secret={SECRET}&per_page=10"
result = requests.get(url)
data = result.json()

# if nothing is found, we end early.
if len(data) == 0:
    print("No matches found.")
    sys.exit()

# dict keys: ['country', 'year', 'format', 'label', 'type', 'genre', 'style', 'id', 'barcode', 'master_id', 'master_url', 'uri', 'catno', 'title', 'thumb', 'cover_image', 'resource_url', 'community', 'format_quantity', 'formats']

# i'm creating a dict that has the selectable string with its corresponding id - this allows pyinputplus to select the
# record and then can use that value to get the corresponding id
records = {f"{record["title"]} ({record["year"]}, {record["country"]}) - CATNO {record["catno"]}": record["id"] for record in data["results"][0:10]}

# record_list to pick from, plus an option for none of the above
record_list = list(records.keys())
record_list.append("None of these.")

# prompt the user to select the 
selected_record = pyip.inputMenu(choices=record_list, prompt="Which album would you like to select? Use number input. \n", numbered=True)

# if they're all wrong, end early.
if selected_record == "None of these.":
    print("No records selected. Try again with a different query.")
    sys.exit()

# and then we get our proper record id
release_id = records[selected_record]

# step 2: get the track listings
url = f"https://api.discogs.com/releases/{release_id}"
result = requests.get(url)
data = result.json()

# something goes wrong, throw a warning, quit
if len(data) == 0:
    print("Something went wrong, no data for that record exists.")
    sys.exit()

# get the tracks and restructure them
tracklist = data["tracklist"]
my_tracklist = []
for track in tracklist:
    my_tracklist.append({
        "position": track["position"],
        "title": track["title"],
        "duration": track["duration"]
    })

# write them to a file (i'll edit this path every time)
with open(f"data/tracklists/{artist_formatted}/{album_formatted}.json", "w") as f:
    json.dump(my_tracklist, f)

# and we're done!
print("Tracklist written.")