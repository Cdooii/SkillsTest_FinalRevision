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
        # Updated schema to include author and copyright_year
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                author TEXT,
                copyright_year INTEGER,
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
    result = [dict(row) for row in rows]
    return jsonify(result)

@app.route('/api/search', methods=['POST'])
def search():
    data = request.get_json()
    search_id = data.get('id')
    title = data.get('title')
    author = data.get('author')
    
    cur = get_db().cursor()
    
    query = "SELECT * FROM books WHERE 1=1"
    params = []
    
    if search_id:
        query += " AND id = ?"
        params.append(search_id)
    if title:
        query += " AND title LIKE ?"
        params.append('%' + title + '%')
    if author:
        query += " AND author LIKE ?"
        params.append('%' + author + '%')
        
    # If no criteria provided, return nothing (or all, but for search, filtering is expected)
    if not params:
        return jsonify({"status": "error", "message": "Please provide an ID, Title, or Author to search."})

    cur.execute(query, params)
    rows = cur.fetchall()
    
    if rows:
        return jsonify({"status": "success", "data": [dict(row) for row in rows], "message": "Record(s) found"})
    else:
        return jsonify({"status": "error", "message": "No records found"})

@app.route('/api/sort', methods=['POST'])
def sort_books():
    data = request.get_json()
    sort_by = data.get('sort_by')
    sort_order = data.get('sort_order', 'ASC') # Default to ASC
    
    # Map frontend keys to SQL column names
    column_map = {
        'id': 'id',
        'title': 'title',         # New mapping
        'author': 'author',        
        'copyright_year' : 'copyright_year',
        'price': 'price',
        'quantity': 'quantity'
    }
    
    sql_column = column_map.get(sort_by, 'id') # Default sort by ID
    sql_order = 'DESC' if sort_order.upper() == 'DESC' else 'ASC'
    
    # Special handling for Title/Author: sort by Author, then Title
    if sort_by == 'title_author':
        order_clause = f"ORDER BY author {sql_order}, title {sql_order}"
    else:
        order_clause = f"ORDER BY {sql_column} {sql_order}"

    try:
        cur = get_db().cursor()
        cur.execute(f"SELECT * FROM books {order_clause}")
        rows = cur.fetchall()
        return jsonify([dict(row) for row in rows])
    except Exception as e:
        return jsonify({"status": "error", "message": f"Sorting error: {str(e)}"})


@app.route('/api/add', methods=['POST'])
def add():
    data = request.get_json()
    try:
        db = get_db()
        cur = db.cursor()
        cur.execute(
            """INSERT INTO books (
                id, title, author, copyright_year, edition, price, quantity
            ) VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (data['id'], data['title'], data['author'], data['copyright_year'], 
             data['edition'], data['price'], data['quantity'])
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
        cur.execute("""
            UPDATE books 
            SET title=?, author=?, copyright_year=?, edition=?, price=?, quantity=?
            WHERE id=?
        """, (data['title'], data['author'], data['copyright_year'], data['edition'], 
              data['price'], data['quantity'], data['id']))
        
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
    # Initialize the database. If the table already exists, it will not be recreated.
    # NOTE: If you run this and want to see the new columns, you must manually delete books.db
    # or rename it, then run app.py again to create the new schema.
    init_db()  
    app.run(debug=True)