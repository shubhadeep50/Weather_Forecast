from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import requests
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'supersecretkey'

API_KEY = '1374ddf3e2d83051132462d80818b9c0'

# === DATABASE INIT ===
def init_db():
    with sqlite3.connect("weather.db") as conn:
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        username TEXT UNIQUE,
                        password TEXT
                    )''')
        c.execute('''CREATE TABLE IF NOT EXISTS history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER,
                        city TEXT,
                        temperature REAL,
                        description TEXT,
                        date TEXT,
                        FOREIGN KEY(user_id) REFERENCES users(id)
                    )''')
        conn.commit()

init_db()

# === HOME PAGE ===
@app.route('/')
def home():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('index.html', username=session['username'])

# === LOGIN ===
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        with sqlite3.connect("weather.db") as conn:
            c = conn.cursor()
            c.execute("SELECT * FROM users WHERE username=?", (username,))
            user = c.fetchone()

        if user and check_password_hash(user[2], password):
            session['user_id'] = user[0]
            session['username'] = user[1]
            flash("Login successful!", "success")
            return redirect('/')
        else:
            flash("Invalid username or password", "error")
    return render_template('login.html')

# === REGISTER ===
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = generate_password_hash(request.form['password'])

        try:
            with sqlite3.connect("weather.db") as conn:
                c = conn.cursor()
                c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
                conn.commit()
            flash("Registration successful! Please log in.", "success")
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash("Username already taken", "error")
    return render_template('register.html')

# === LOGOUT ===
@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully", "success")
    return redirect(url_for('login'))

# === WEATHER API ROUTE ===
@app.route('/weather', methods=['POST'])
def weather():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    data = request.get_json()
    city = data.get('city')
    lat = data.get('lat')
    lon = data.get('lon')

    if city:
        url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={API_KEY}&units=metric"
    elif lat and lon:
        url = f"http://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={API_KEY}&units=metric"
    else:
        return jsonify({'error': 'No location provided'}), 400

    response = requests.get(url).json()

    if response.get("cod") != 200:
        return jsonify({'error': response.get("message", "Error fetching weather")}), 400

    weather_data = {
        "city": response["name"],
        "temperature": response["main"]["temp"],
        "description": response["weather"][0]["description"],
        "icon": response["weather"][0]["icon"],
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    # Save history
    with sqlite3.connect("weather.db") as conn:
        c = conn.cursor()
        c.execute("INSERT INTO history (user_id, city, temperature, description, date) VALUES (?, ?, ?, ?, ?)",
                  (session['user_id'], weather_data["city"], weather_data["temperature"], weather_data["description"], weather_data["date"]))
        conn.commit()

    # Simple fake forecast for graph demo
    forecast = [{"date": f"Day {i+1}", "temp": weather_data["temperature"] + i - 2} for i in range(5)]

    return jsonify({"weather": weather_data, "forecast": forecast})

# === HISTORY PAGE ===
@app.route('/history')
def history():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    with sqlite3.connect("weather.db") as conn:
        c = conn.cursor()
        c.execute("SELECT city, temperature, description, date FROM history WHERE user_id=? ORDER BY date DESC", (session['user_id'],))
        rows = c.fetchall()

    return render_template('history.html', history=rows, username=session['username'])

# === RESET HISTORY ===
@app.route('/reset_history', methods=['POST'])
def reset_history():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    with sqlite3.connect("weather.db") as conn:
        c = conn.cursor()
        c.execute("DELETE FROM history WHERE user_id=?", (session['user_id'],))
        conn.commit()
    flash("History cleared", "success")
    return redirect(url_for('history'))

# === RUN APP ===
if __name__ == '__main__':
    app.run(debug=True)
