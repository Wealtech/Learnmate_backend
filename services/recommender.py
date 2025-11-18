# services/recommender.py
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from db import get_connection
import pymysql

def _fetch_material_texts(db=None):
    close_conn = False
    if db is None:
        db = get_connection()
        close_conn = True
    try:
        with db.cursor(pymysql.cursors.DictCursor) as cur:
            cur.execute("SELECT material_id, title, description, tags FROM materials WHERE status='active'")
            rows = cur.fetchall()
    finally:
        if close_conn:
            db.close()
    items = []
    for r in rows:
        text = " ".join(filter(None, [r.get('title','') or '', r.get('description','') or '', r.get('tags','') or '']))
        items.append((r['material_id'], text))
    return items


def recommendations_for_student(student_id, top_n=10, db=None):
    """
    Simple content-based recommendations based on student's selected courses.
    Returns list of material_ids sorted by relevance.
    """
    close_conn = False
    if db is None:
        db = get_connection()
        close_conn = True
    try:
        with db.cursor(pymysql.cursors.DictCursor) as cur:
            cur.execute("SELECT course_id FROM student_courses WHERE student_id=%s", (student_id,))
            selected = cur.fetchall()
            course_ids = [r['course_id'] for r in selected]
            if not course_ids:
                # fallback: return most recent materials
                cur.execute("SELECT material_id FROM materials WHERE status='active' ORDER BY upload_date DESC LIMIT %s", (top_n,))
                return [r['material_id'] for r in cur.fetchall()]

            # fetch candidate materials that match those courses
            format_ids = ",".join(["%s"]*len(course_ids))
            sql = f"SELECT material_id, title, description, tags FROM materials WHERE course_id IN ({format_ids}) AND status='active'"
            cur.execute(sql, tuple(course_ids))
            rows = cur.fetchall()
    finally:
        if close_conn:
            db.close()

    if not rows:
        return []

    docs = []
    ids = []
    for r in rows:
        ids.append(r['material_id'])
        docs.append(" ".join(filter(None, [r['title'] or '', r['description'] or '', r['tags'] or ''])))

    # vectorize
    vectorizer = TfidfVectorizer(stop_words='english', max_features=2000)
    X = vectorizer.fit_transform(docs)

    # as a naive "profile" create an average vector of docs (here we simply rank by tfidf magnitude)
    # better: use student's previous positive interactions; for now sort by cosine to average doc vector
    profile = X.mean(axis=0)
    sims = cosine_similarity(X, profile)
    sims = np.array(sims).reshape(-1)
    order = sims.argsort()[::-1]
    top_indices = order[:top_n]
    return [ids[i] for i in top_indices]
# Example usage:
# recommended_ids = recommendations_for_student(student_id=1, top_k=5)

#NEW CODEBASE

def fetch_user_courses(db, student_id):
    with db.cursor(pymysql.cursors.DictCursor) as cur:
        cur.execute("SELECT course_id FROM student_courses WHERE student_id=%s", (student_id,))
        rows = cur.fetchall()
    return [r['course_id'] for r in rows]


def fetch_course_texts(db, course_ids):
    # return list of text describing each course (title + description)
    if not course_ids:
        return []
    placeholders = ",".join(["%s"]*len(course_ids))
    with db.cursor(pymysql.cursors.DictCursor) as cur:
        cur.execute(f"SELECT course_id, title, description FROM courses WHERE course_id IN ({placeholders})", tuple(course_ids))
        return cur.fetchall()