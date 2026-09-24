def get_track_id_by_file(conn, file_path):
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM track WHERE file_name = ?", (file_path,))
    result = cursor.fetchone()
    if result:
        return result[0]  # Return the track's ID
    else:
        return None  # Return None if the track is not found

def get_lyrics_and_track_ids_by_album_id(conn, album_id):
    cursor = conn.cursor()
    cursor.execute("SELECT lyrics_clean, track_id FROM track_lyrics WHERE track_id IN (SELECT id FROM track WHERE album_id = ?)", (album_id,))
    results = cursor.fetchall()
    return [(result[0], result[1]) for result in results]

def get_track_by_album_id(conn, album_id):
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, track_number, duration_s FROM track WHERE album_id = ?", (album_id,))
    results = cursor.fetchall()
    return [{"id": result[0], "title": result[1], "position": result[2], "duration": result[3]} for result in results]