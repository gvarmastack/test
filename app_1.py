from flask import Flask, request, jsonify
import psycopg2
import json

app = Flask(__name__)

def get_db():
    return psycopg2.connect(
        dbname="law_db",
        user="postgres",
        password="Gauri@2004",
        host="localhost",
        port="5432"
    )

@app.route("/upload", methods=["POST"])
def upload_json():
    if "file" not in request.files:
        return {"error": "JSON file required"}, 400

    file = request.files["file"]

    # Safe decode
    raw = file.read().decode("utf-8", errors="ignore")
    data = json.loads(raw)

    if not isinstance(data, list):
        return {"error": "Expected a list of chapters"}, 400

    conn = get_db()
    cur = conn.cursor()

    for chapter in data:
        if chapter.get("type") != "chapter":
            continue

        cur.execute(
            """
            INSERT INTO chapters (type, number, title)
            VALUES (%s, %s, %s)
            RETURNING id
            """,
            (
                chapter["type"],
                chapter["number"],
                chapter["title"]
            )
        )

        chapter_id = cur.fetchone()[0]

        for sec in chapter.get("sections", []):
            if sec.get("type") != "section":
                continue

            cur.execute(
                """
                INSERT INTO sections (chapter_id, type, number, title, text)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    chapter_id,
                    sec["type"],
                    sec["number"],
                    sec.get("title"),
                    sec.get("text")
                )
            )

    conn.commit()
    cur.close()
    conn.close()

    return jsonify({"status": "JSON inserted successfully"}), 200

@app.route("/chapters", methods=["GET"])
def get_chapters():
    conn=get_db()
    cur=conn.cursor()
    
    cur.execute("SELECT id, type, number, title FROM chapters")
    rows=cur.fetchall()
    
    result=[
        {'id':r[0],'numbers':r[2],'title':r[3]}
        for r in rows
    ]
    cur.close()
    conn.close()
    return jsonify(result), 200


@app.route("/sections", methods=["GET"])
def get_sections():
    chapter_id = request.args.get("chapter_id")

    if not chapter_id:
        return {"error": "chapter_id is required"}, 400

    conn = get_db()
    cur = conn.cursor()

    cur.execute(
        """
        SELECT id, type, number, title, text
        FROM sections
        WHERE chapter_id = %s
        ORDER BY id
        """,
        (chapter_id,)
    )

    rows = cur.fetchall()
    cur.close()
    conn.close()

    print("ROWS FETCHED:", len(rows))  # 🔍 server-side truth

    return jsonify([
        {
            "id": r[0],
            "type": r[1],
            "number": r[2],
            "title": r[3],
            "text": r[4]
        }
        for r in rows
    ])

if __name__ == "__main__":
    app.run(debug=True)
