from flask import Flask, render_template, request
import requests
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

API_KEY = os.getenv("API_KEY")

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/submit', methods=['POST'])
def submit():
    crop = request.form['crop']

    # Example API (replace with your real API)
    url = f"https://api.example.com/price?crop={crop}"

    headers = {
        "Authorization": f"Bearer {API_KEY}"
    }

    response = requests.get(url, headers=headers)

    data = response.json()

    # Assume API returns a "price" field
    price = data.get("price", "N/A")

    return f"Crop: {crop} | Price: {price}"

if __name__ == '__main__':
    app.run(debug=True, port=5001)