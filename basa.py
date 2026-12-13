import sqlite3

DB = "sinamo.db"


def sinamo_db():
    conn = sqlite3.connect(DB)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS movies (
            id INTEGER PRIMARY KEY,
            title TEXT,
            kind TEXT DEFAULT 'film',
            trailer_file_id TEXT,
            trailer_caption TEXT,
            movie_file_id TEXT,
            movie_caption TEXT
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS episodes (
            movie_id INTEGER,
            num INTEGER,
            file_id TEXT,
            caption TEXT,
            PRIMARY KEY (movie_id, num)
        )
    ''')
    # Базаи кӯҳна: сутунҳои нав илова мешаванд, филмҳои пештара нест намешаванд
    cols = [r[1] for r in conn.execute("PRAGMA table_info(movies)")]
    if "title" not in cols:
        conn.execute("ALTER TABLE movies ADD COLUMN title TEXT")
    if "kind" not in cols:
        conn.execute("ALTER TABLE movies ADD COLUMN kind TEXT DEFAULT 'film'")
    conn.commit()
    conn.close()


# ---------------- Филм / сериал ----------------

def add_movie_db(movie_id: int, title: str, kind: str, trailer_file_id: str,
                trailer_caption: str, movie_file_id: str, movie_caption: str):
    conn = sqlite3.connect(DB)
    conn.execute(
        "INSERT INTO movies (id, title, kind, trailer_file_id, trailer_caption, movie_file_id, movie_caption) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (movie_id, title, kind, trailer_file_id, trailer_caption, movie_file_id, movie_caption)
    )
    conn.commit()
    conn.close()


def clear_movie_id(movie_id: int) -> bool:
    conn = sqlite3.connect(DB)
    conn.execute("DELETE FROM episodes WHERE movie_id = ?", (movie_id,))
    cur = conn.execute("DELETE FROM movies WHERE id = ?", (movie_id,))
    conn.commit()
    deleted = cur.rowcount > 0
    conn.close()
    return deleted


def find_movie_db(movie_id: int):
    # Сатр: 0 id, 1 trailer_file_id, 2 trailer_caption, 3 movie_file_id,
    #       4 movie_caption, 5 title, 6 kind
    conn = sqlite3.connect(DB)
    row = conn.execute(
        "SELECT id, trailer_file_id, trailer_caption, movie_file_id, movie_caption, title, kind "
        "FROM movies WHERE id = ?",
        (movie_id,)
    ).fetchone()
    conn.close()
    return row


def update_movie_db(movie_id: int, side: str, new_item: str) -> bool:
    if side not in ("title", "trailer_file_id", "trailer_caption", "movie_file_id", "movie_caption"):
        return False
    conn = sqlite3.connect(DB)
    cur = conn.execute(f"UPDATE movies SET {side} = ? WHERE id = ?", (new_item, movie_id))
    conn.commit()
    updated = cur.rowcount > 0
    conn.close()
    return updated


def count_movies() -> int:
    conn = sqlite3.connect(DB)
    n = conn.execute("SELECT COUNT(*) FROM movies").fetchone()[0]
    conn.close()
    return n


def get_movies_page(page: int, per_page: int = 10):
    conn = sqlite3.connect(DB)
    rows = conn.execute(
        "SELECT id, title, kind FROM movies ORDER BY id LIMIT ? OFFSET ?",
        (per_page, page * per_page)
    ).fetchall()
    conn.close()
    return rows


# ---------------- Қисмҳои сериал ----------------

def add_episode_db(movie_id: int, num: int, file_id: str, caption: str):
    conn = sqlite3.connect(DB)
    conn.execute(
        "INSERT INTO episodes (movie_id, num, file_id, caption) VALUES (?, ?, ?, ?)",
        (movie_id, num, file_id, caption)
    )
    conn.commit()
    conn.close()


def count_episodes(movie_id: int) -> int:
    conn = sqlite3.connect(DB)
    n = conn.execute("SELECT COUNT(*) FROM episodes WHERE movie_id = ?", (movie_id,)).fetchone()[0]
    conn.close()
    return n


def get_episode_db(movie_id: int, num: int):
    conn = sqlite3.connect(DB)
    row = conn.execute(
        "SELECT file_id, caption FROM episodes WHERE movie_id = ? AND num = ?",
        (movie_id, num)
    ).fetchone()
    conn.close()
    return row


def update_episode_db(movie_id: int, num: int, file_id: str, caption: str) -> bool:
    conn = sqlite3.connect(DB)
    cur = conn.execute(
        "UPDATE episodes SET file_id = ?, caption = ? WHERE movie_id = ? AND num = ?",
        (file_id, caption, movie_id, num)
    )
    conn.commit()
    updated = cur.rowcount > 0
    conn.close()
    return updated


def delete_episode_db(movie_id: int, num: int) -> bool:
    """Қисмро нест мекунад ва қисмҳои баъдиро аз нав рақам мегузорад (1, 2, 3...)."""
    conn = sqlite3.connect(DB)
    rows = conn.execute(
        "SELECT num, file_id, caption FROM episodes WHERE movie_id = ? ORDER BY num",
        (movie_id,)
    ).fetchall()
    keep = [(f, c) for n, f, c in rows if n != num]
    if len(keep) == len(rows):
        conn.close()
        return False
    conn.execute("DELETE FROM episodes WHERE movie_id = ?", (movie_id,))
    for new_num, (file_id, caption) in enumerate(keep, start=1):
        conn.execute(
            "INSERT INTO episodes (movie_id, num, file_id, caption) VALUES (?, ?, ?, ?)",
            (movie_id, new_num, file_id, caption)
        )
    conn.commit()
    conn.close()
    return True