import sqlite3
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

DATABASE = 'campus_events.db'

def get_fresh_db():
    return sqlite3.connect(DATABASE, check_same_thread=False)

def init_db():
    db = get_fresh_db()
    c = db.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS Colleges 
                 (id INTEGER PRIMARY KEY, name TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS Students 
                 (id INTEGER PRIMARY KEY, name TEXT, college_id INTEGER)''')
    c.execute('''CREATE TABLE IF NOT EXISTS Events 
                 (id INTEGER PRIMARY KEY, name TEXT, description TEXT, type TEXT, 
                  college_id INTEGER, date TEXT, time TEXT, location TEXT, 
                  capacity INTEGER DEFAULT 50)''')
    c.execute('''CREATE TABLE IF NOT EXISTS Registrations 
                 (id INTEGER PRIMARY KEY, student_id INTEGER, event_id INTEGER, 
                  UNIQUE(student_id, event_id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS Attendances 
                 (id INTEGER PRIMARY KEY, registration_id INTEGER, attended BOOLEAN DEFAULT FALSE)''')
    c.execute('''CREATE TABLE IF NOT EXISTS Feedbacks 
                 (id INTEGER PRIMARY KEY, registration_id INTEGER, rating INTEGER)''')
    db.commit()
    db.close()

init_db()  # Run once on startup

@app.route('/seed_sample_data', methods=['POST'])
def seed_sample_data():
    db = get_fresh_db()
    c = db.cursor()
    try:
        # Colleges
        c.execute("INSERT OR IGNORE INTO Colleges (id, name) VALUES (1, 'College A')")
        # Students
        students = [
            (1, 'John Doe', 1),
            (2, 'Jane Smith', 1),
            (3, 'Alice Johnson', 1),
            (4, 'Bob Wilson', 1)
        ]
        for s in students:
            c.execute("INSERT OR IGNORE INTO Students (id, name, college_id) VALUES (?, ?, ?)", s)
        # Events
        events = [
            ('AI/ML Workshop: Building Modern Apps', 'Learn to build AI-powered apps using modern frameworks and tools. This hands-on workshop covers machine learning fundamentals and practical implementation.', 'Workshop', 1, '2025-09-15', '10:00 AM - 4:00 PM', 'Computer Lab 1', 50),
            ('HackCampus 2025 - 48 Hour Coding Challenge', 'The biggest hackathon of the year! Build innovative solutions to real-world problems. Prizes worth $1000 and internship opportunities.', 'Hackathon', 1, '2025-09-20', '6:00 PM (48 hours)', 'Innovation Center', 200),
            ('Career Guidance: Tech Industry Insights', 'Industry experts share insights about career opportunities in technology. Learn about different roles, skill requirements, and growth paths.', 'Seminar', 1, '2025-09-25', '2:00 PM - 3:00 PM', 'Auditorium', 100)
        ]
        for event in events:
            c.execute("INSERT OR IGNORE INTO Events (name, description, type, college_id, date, time, location, capacity) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", event)
        # Sample registrations for event 1
        sample_regs = [(1, 1), (2, 1), (3, 1)]
        for student_id, event_id in sample_regs:
            try:
                c.execute("INSERT INTO Registrations (student_id, event_id) VALUES (?, ?)", (student_id, event_id))
                reg_id = c.lastrowid
                c.execute("INSERT INTO Attendances (registration_id) VALUES (?)", (reg_id,))
                c.execute("INSERT INTO Feedbacks (registration_id) VALUES (?)", (reg_id,))
                if student_id == 1:
                    c.execute("UPDATE Attendances SET attended = TRUE WHERE registration_id = ?", (reg_id,))
                    c.execute("UPDATE Feedbacks SET rating = 4 WHERE registration_id = ?", (reg_id,))
            except sqlite3.IntegrityError:
                pass
        db.commit()
        return jsonify({'success': True, 'events_created': len(events)})
    finally:
        db.close()

@app.route('/students', methods=['GET'])
def get_students():
    db = get_fresh_db()
    c = db.cursor()
    c.execute("SELECT * FROM Students")
    columns = [desc[0] for desc in c.description]
    data = [dict(zip(columns, row)) for row in c.fetchall()]
    db.close()
    return jsonify(data)

@app.route('/events', methods=['GET'])
def get_events():
    db = get_fresh_db()
    c = db.cursor()
    c.execute("""
        SELECT e.*, COUNT(r.id) as reg_count 
        FROM Events e LEFT JOIN Registrations r ON e.id = r.event_id 
        GROUP BY e.id
    """)
    columns = [desc[0] for desc in c.description]
    events_list = [dict(zip(columns, row)) for row in c.fetchall()]
    for event in events_list:
        event['percentage'] = (event['reg_count'] / event['capacity'] * 100) if event['capacity'] > 0 else 0
    db.close()
    return jsonify(events_list)

@app.route('/my_registrations/<int:student_id>', methods=['GET'])
def my_registrations(student_id):
    db = get_fresh_db()
    c = db.cursor()
    c.execute("""
        SELECT e.* FROM Events e 
        JOIN Registrations r ON e.id = r.event_id 
        WHERE r.student_id = ?
    """, (student_id,))
    columns = [desc[0] for desc in c.description]
    data = [dict(zip(columns, row)) for row in c.fetchall()]
    db.close()
    return jsonify(data)

@app.route('/registrations/<int:event_id>', methods=['GET'])
def get_registrations(event_id):
    db = get_fresh_db()
    c = db.cursor()
    c.execute("""
        SELECT s.* FROM Students s 
        JOIN Registrations r ON s.id = r.student_id 
        WHERE r.event_id = ?
    """, (event_id,))
    columns = [desc[0] for desc in c.description]
    data = [dict(zip(columns, row)) for row in c.fetchall()]
    db.close()
    return jsonify(data)

@app.route('/create_event', methods=['POST'])
def create_event():
    data = request.json
    db = get_fresh_db()
    c = db.cursor()
    c.execute("""
        INSERT INTO Events (name, description, type, college_id, date, time, location, capacity) 
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data['name'], data['description'], data['type'], data['college_id'], 
        data['date'], data['time'], data['location'], data.get('capacity', 50)
    ))
    db.commit()
    event_id = c.lastrowid
    db.close()
    return jsonify({'event_id': event_id})

@app.route('/update_event', methods=['PUT'])
def update_event():
    data = request.json
    db = get_fresh_db()
    c = db.cursor()
    c.execute("""
        UPDATE Events SET name = ?, description = ?, type = ?, date = ?, time = ?, 
        location = ?, capacity = ? WHERE id = ?
    """, (
        data['name'], data['description'], data['type'], data['date'], 
        data['time'], data['location'], data['capacity'], data['id']
    ))
    db.commit()
    db.close()
    return jsonify({'success': True})

@app.route('/register_student', methods=['POST'])
def register_student():
    data = request.json
    event_id = data['event_id']
    student_id = data['student_id']
    db = get_fresh_db()
    c = db.cursor()
    # Check capacity
    c.execute("""
        SELECT COUNT(r.id) as reg_count, e.capacity 
        FROM Events e LEFT JOIN Registrations r ON e.id = r.event_id 
        WHERE e.id = ? GROUP BY e.id
    """, (event_id,))
    row = c.fetchone()
    if row is None:
        db.close()
        return jsonify({'error': 'Event not found'}), 404
    reg_count, capacity = row
    if reg_count >= capacity:
        db.close()
        return jsonify({'error': 'Event full (capacity reached)'}), 400
    try:
        c.execute("INSERT INTO Registrations (student_id, event_id) VALUES (?, ?)", (student_id, event_id))
        reg_id = c.lastrowid
        c.execute("INSERT INTO Attendances (registration_id) VALUES (?)", (reg_id,))
        c.execute("INSERT INTO Feedbacks (registration_id) VALUES (?)", (reg_id,))
        db.commit()
        db.close()
        return jsonify({'registration_id': reg_id})
    except sqlite3.IntegrityError:
        db.close()
        return jsonify({'error': 'Duplicate registration (student already registered)'}), 400

@app.route('/mark_attendance', methods=['POST'])
def mark_attendance():
    data = request.json
    db = get_fresh_db()
    c = db.cursor()
    c.execute("UPDATE Attendances SET attended = TRUE WHERE registration_id = ?", (data['registration_id'],))
    db.commit()
    db.close()
    return jsonify({'success': True})

@app.route('/add_feedback', methods=['POST'])
def add_feedback():
    data = request.json
    if not (1 <= data['rating'] <= 5):
        return jsonify({'error': 'Invalid rating (must be 1-5)'}), 400
    db = get_fresh_db()
    c = db.cursor()
    c.execute("UPDATE Feedbacks SET rating = ? WHERE registration_id = ?", (data['rating'], data['registration_id']))
    db.commit()
    db.close()
    return jsonify({'success': True})

@app.route('/total_registrations/<int:event_id>', methods=['GET'])
def total_registrations(event_id):
    db = get_fresh_db()
    c = db.cursor()
    c.execute("SELECT COUNT(*) FROM Registrations WHERE event_id = ?", (event_id,))
    total = c.fetchone()[0]
    db.close()
    return jsonify({'total': total})

@app.route('/attendance_percentage/<int:event_id>', methods=['GET'])
def attendance_percentage(event_id):
    db = get_fresh_db()
    c = db.cursor()
    c.execute("SELECT COUNT(*) FROM Registrations WHERE event_id = ?", (event_id,))
    total = c.fetchone()[0]
    c.execute("""
        SELECT COUNT(*) FROM Attendances a 
        JOIN Registrations r ON a.registration_id = r.id 
        WHERE r.event_id = ? AND a.attended = TRUE
    """, (event_id,))
    attended = c.fetchone()[0]
    percentage = (attended / total * 100) if total > 0 else 0
    db.close()
    return jsonify({'percentage': percentage})

@app.route('/average_feedback/<int:event_id>', methods=['GET'])
def average_feedback(event_id):
    db = get_fresh_db()
    c = db.cursor()
    c.execute("""
        SELECT AVG(f.rating) FROM Feedbacks f 
        JOIN Registrations r ON f.registration_id = r.id 
        WHERE r.event_id = ? AND f.rating IS NOT NULL
    """, (event_id,))
    avg = c.fetchone()[0] or 0
    db.close()
    return jsonify({'average': avg})

@app.route('/event_popularity', methods=['GET'])
def event_popularity():
    db = get_fresh_db()
    c = db.cursor()
    c.execute("""
        SELECT e.name, COUNT(r.id) as regs 
        FROM Events e LEFT JOIN Registrations r ON e.id = r.event_id 
        GROUP BY e.id ORDER BY regs DESC
    """)
    data = c.fetchall()
    db.close()
    return jsonify(data)

@app.route('/student_participation/<int:student_id>', methods=['GET'])
def student_participation(student_id):
    db = get_fresh_db()
    c = db.cursor()
    c.execute("""
        SELECT COUNT(*) FROM Attendances a 
        JOIN Registrations r ON a.registration_id = r.id 
        WHERE r.student_id = ? AND a.attended = TRUE
    """, (student_id,))
    attended = c.fetchone()[0]
    db.close()
    return jsonify({'attended': attended})

@app.route('/top_active_students', methods=['GET'])
def top_active_students():
    db = get_fresh_db()
    c = db.cursor()
    c.execute("""
        SELECT s.name, COUNT(*) as attended 
        FROM Attendances a JOIN Registrations r ON a.registration_id = r.id 
        JOIN Students s ON r.student_id = s.id 
        WHERE a.attended = TRUE GROUP BY r.student_id 
        ORDER BY attended DESC LIMIT 3
    """)
    data = c.fetchall()
    db.close()
    return jsonify(data)

@app.route('/flexible_report/<event_type>', methods=['GET'])
def flexible_report(event_type):
    db = get_fresh_db()
    c = db.cursor()
    c.execute("""
        SELECT e.name, COUNT(r.id) as regs 
        FROM Events e LEFT JOIN Registrations r ON e.id = r.event_id 
        WHERE e.type = ? GROUP BY e.id ORDER BY regs DESC
    """, (event_type,))
    data = c.fetchall()
    db.close()
    return jsonify(data)

@app.route('/total_events', methods=['GET'])
def total_events():
    db = get_fresh_db()
    c = db.cursor()
    c.execute("SELECT COUNT(*) FROM Events")
    total = c.fetchone()[0]
    db.close()
    return jsonify({'total': total})

@app.route('/total_registrations_all', methods=['GET'])
def total_registrations_all():
    db = get_fresh_db()
    c = db.cursor()
    c.execute("SELECT COUNT(*) FROM Registrations")
    total = c.fetchone()[0]
    db.close()
    return jsonify({'total': total})

@app.route('/average_attendance_all', methods=['GET'])
def average_attendance_all():
    db = get_fresh_db()
    c = db.cursor()
    c.execute("""
        SELECT AVG(attended_pct) FROM (
            SELECT (SUM(CASE WHEN a.attended = 1 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(r.id), 0)) as attended_pct
            FROM Registrations r 
            LEFT JOIN Attendances a ON r.id = a.registration_id 
            GROUP BY r.event_id
            HAVING COUNT(r.id) > 0
        ) sub
    """)
    avg = c.fetchone()[0] or 0
    db.close()
    return jsonify({'average': avg})

@app.route('/upcoming_events', methods=['GET'])
def upcoming_events():
    current_date = '2025-09-07'
    db = get_fresh_db()
    c = db.cursor()
    c.execute("SELECT COUNT(*) FROM Events WHERE date > ?", (current_date,))
    count = c.fetchone()[0]
    db.close()
    return jsonify({'count': count})

@app.route('/event_types_distribution', methods=['GET'])
def event_types_distribution():
    db = get_fresh_db()
    c = db.cursor()
    c.execute("SELECT type, COUNT(*) FROM Events GROUP BY type")
    data = c.fetchall()
    db.close()
    return jsonify(data)

if __name__ == '__main__':
    app.run(debug=True, use_reloader=False)