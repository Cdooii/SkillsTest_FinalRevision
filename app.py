import sqlite3
from flask import Flask, render_template, request, jsonify, g

app = Flask(__name__)
DATABASE = 'books.db'

# --- Database Helper Functions ---
def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        # Return rows as dictionaries for easier JSON conversion
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    """Initializes the database with the required table."""
    with app.app_context():
        db = get_db()
        cursor = db.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                edition TEXT,
                price REAL,
                quantity INTEGER
            )
        ''')
        db.commit()

# --- Routes ---

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/all', methods=['GET'])
def get_all():
    cur = get_db().cursor()
    cur.execute("SELECT * FROM books")
    rows = cur.fetchall()
    # Convert row objects to list of dicts
    result = [dict(row) for row in rows]
    return jsonify(result)

@app.route('/api/search', methods=['POST'])
def search():
    data = request.get_json()
    search_id = data.get('id')
    
    cur = get_db().cursor()
    
    if search_id:
        cur.execute("SELECT * FROM books WHERE id=?", (search_id,))
    else:
        # Fallback: search by title if ID is empty
        title = data.get('title')
        cur.execute("SELECT * FROM books WHERE title LIKE ?", ('%' + title + '%',))
        
    rows = cur.fetchall()
    
    if rows:
        return jsonify({"status": "success", "data": [dict(row) for row in rows], "message": "Record found"})
    else:
        return jsonify({"status": "error", "message": "No records found"})

@app.route('/api/add', methods=['POST'])
def add():
    data = request.get_json()
    try:
        db = get_db()
        cur = db.cursor()
        cur.execute(
            "INSERT INTO books (id, title, edition, price, quantity) VALUES (?, ?, ?, ?, ?)",
            (data['id'], data['title'], data['edition'], data['price'], data['quantity'])
        )
        db.commit()
        return jsonify({"status": "success", "message": "Book added successfully!"})
    except sqlite3.IntegrityError:
        return jsonify({"status": "error", "message": "Error: ID already exists."})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

@app.route('/api/update', methods=['POST'])
def update():
    data = request.get_json()
    try:
        db = get_db()
        cur = db.cursor()
        # Update based on ID
        cur.execute("""
            UPDATE books 
            SET title=?, edition=?, price=?, quantity=?
            WHERE id=?
        """, (data['title'], data['edition'], data['price'], data['quantity'], data['id']))
        
        if cur.rowcount == 0:
            return jsonify({"status": "error", "message": "ID not found, cannot update."})
            
        db.commit()
        return jsonify({"status": "success", "message": "Book updated successfully!"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

@app.route('/api/delete', methods=['POST'])
def delete():
    data = request.get_json()
    book_id = data.get('id')
    try:
        db = get_db()
        cur = db.cursor()
        cur.execute("DELETE FROM books WHERE id=?", (book_id,))
        
        if cur.rowcount == 0:
            return jsonify({"status": "error", "message": "ID not found."})
            
        db.commit()
        return jsonify({"status": "success", "message": "Book deleted successfully!"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

if __name__ == '__main__':
    init_db()  # Ensure DB exists on startup
    app.run(debug=True)