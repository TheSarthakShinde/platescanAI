import os
import sqlite3
import json
from datetime import datetime
from flask import Flask, render_template, request, jsonify, g
from google import genai
from PIL import Image
import pydantic
from dotenv import load_dotenv

load_dotenv() # This loads your key from the .env file automatically

client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

app = Flask(__name__)

# Initialize Gemini Client (Replace with your actual API key string)
# client = genai.Client(api_key="")

DATABASE = 'database.db'

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        db.execute('''
            CREATE TABLE IF NOT EXISTS scans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                food_name TEXT,
                portion_size TEXT,
                calories INTEGER,
                protein INTEGER,
                carbs INTEGER,
                fats INTEGER,
                fiber INTEGER,
                sugar INTEGER,
                sodium INTEGER,
                health_score INTEGER,
                health_status TEXT,
                detected_items TEXT,
                tags TEXT,
                tip TEXT,
                timestamp TEXT
            )
        ''')
        db.commit()

init_db()

# Pydantic schema matching the dashboard elements exactly
class FoodAnalysis(pydantic.BaseModel):
    food_name: str
    portion_size: str
    calories: int
    protein_grams: int
    carbs_grams: int
    fats_grams: int
    fiber_grams: int
    sugar_grams: int
    sodium_mg: int
    health_score: int
    health_status: str # e.g., "Good Choice"
    detected_items: list[str]
    health_tags: list[str]
    tip: str

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/analyze", methods=["POST"])
def analyze():
    if "food_image" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400
    
    file = request.files["food_image"]
    
    try:
        image = Image.open(file.stream)
        
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[image, "Analyze this food plate, estimate health score out of 100, identify individual items, and provide structured nutritional data."],
            config={
                "response_mime_type": "application/json",
                "response_schema": FoodAnalysis,
            },
        )
        
        parsed_data = json.loads(response.text)

        # Save scan to SQLite database
        db = get_db()
        db.execute('''
            INSERT INTO scans (food_name, portion_size, calories, protein, carbs, fats, fiber, sugar, sodium, health_score, health_status, detected_items, tags, tip, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            parsed_data['food_name'],
            parsed_data['portion_size'],
            parsed_data['calories'],
            parsed_data['protein_grams'],
            parsed_data['carbs_grams'],
            parsed_data['fats_grams'],
            parsed_data['fiber_grams'],
            parsed_data['sugar_grams'],
            parsed_data['sodium_mg'],
            parsed_data['health_score'],
            parsed_data['health_status'],
            ",".join(parsed_data['detected_items']),
            ",".join(parsed_data['health_tags']),
            parsed_data['tip'],
            datetime.now().strftime("%Y-%m-%d %H:%M")
        ))
        db.commit()
        
        return jsonify(parsed_data), 200, {'Content-Type': 'application/json'}
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/stats", methods=["GET"])
def get_stats():
    db = get_db()
    cursor = db.execute("SELECT SUM(calories) as total_cals, SUM(protein) as total_protein, SUM(carbs) as total_carbs, SUM(fats) as total_fats FROM scans")
    row = cursor.fetchone()
    return jsonify({
        "total_calories": row["total_cals"] or 0,
        "total_protein": row["total_protein"] or 0,
        "total_carbs": row["total_carbs"] or 0,
        "total_fats": row["total_fats"] or 0
    })

if __name__ == "__main__":
    app.run(debug=True)

