import sqlite3

from src.nlp.sentiment import sentiment_analysis


def main():
    # get all albums from the database
    conn = sqlite3.connect("music_analysis.db")
    cursor = conn.cursor()

    albums = cursor.execute("SELECT id FROM albums").fetchall()
    for album in albums:
        sentiment_analysis(album[0])

if __name__ == "__main__":
    main()
    
