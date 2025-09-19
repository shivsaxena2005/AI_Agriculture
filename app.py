from flask import Flask, render_template, request, redirect, url_for, flash
import os
import requests
from dotenv import load_dotenv
from PIL import Image
from werkzeug.utils import secure_filename
import uuid
import base64
import random
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'
load_dotenv()
# Configuration
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# DeepLeaf API Configuration
API_KEY = "feed_the_world_Q8GVdHWFV-mZzzWM1_jNDqU_Us-ZVL93EufRyAXQeso"
DEEPLEAF_URL = "https://api.deepleaf.io/analyze"

# Create upload directory if it doesn't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ========================
# 🖼 Validate + Resize Image
# ========================
def validate_and_resize(image_path):
    img = Image.open(image_path)
    width, height = img.size
    print("Original size:", width, "x", height)

    # If too small, resize to minimum 256x256
    if width < 200 or height < 200:
        img = img.resize((256, 256))
        new_path = "resized_" + os.path.basename(image_path)
        new_path = os.path.join(os.path.dirname(image_path), new_path)
        img.save(new_path)
        print("Image resized to:", img.size)
        return new_path
    # If too big, resize to max 2000x2000
    elif width > 2000 or height > 2000:
        img.thumbnail((2000, 2000))
        new_path = "resized_" + os.path.basename(image_path)
        new_path = os.path.join(os.path.dirname(image_path), new_path)
        img.save(new_path)
        print("Image resized to:", img.size)
        return new_path
    else:
        return image_path

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Mock data generators
def get_iot_data():
    return {
        'soil_health': {
            'ph': round(random.uniform(6.0, 7.5), 1),
            'nutrients': random.choice(['Optimal', 'Good', 'Fair']),
            'moisture': random.randint(60, 85)
        },
        'plant_health': {
            'growth': random.choice(['Healthy', 'Good', 'Moderate']),
            'stress': random.choice(['None', 'Low', 'Moderate'])
        },
        'weather_alert': {
            'type': random.choice(['Frost Advisory', 'Heavy Rain Warning', 'Heat Wave Alert']),
            'warning': random.choice([
                'Potential frost advisory in 48 hours',
                'Heavy rainfall expected in 24 hours',
                'High temperatures expected this week'
            ])
        }
    }

def get_growth_predictions():
    return {
        'planting': {
            'window': 'March 15 - April 15',
            'optimal_date': 'March 28'
        },
        'harvesting': {
            'window': 'July 15 - August 15',
            'estimated_date': 'July 28'
        },
        'yield': {
            'expected': random.randint(1000, 1500),
            'progress': random.randint(70, 95)
        }
    }

def get_crop_varieties():
    return [
        {
            'name': 'Drought-Resistant Maize',
            'description': 'High yield in arid conditions',
            'icon': '🌽',
            'color': 'teal'
        },
        {
            'name': 'Hybrid Tomato',
            'description': 'Resistant to common diseases',
            'icon': '🍅',
            'color': 'green'
        },
        {
            'name': 'Organic Wheat',
            'description': 'Grows well in nutrient-rich soil',
            'icon': '🌾',
            'color': 'brown'
        }
    ]

def get_market_data():
    commodities = [
        {'name': 'Wheat', 'market': 'Delhi', 'price': random.randint(2000, 2500), 'arrivals': random.randint(4000, 6000), 'time': '10:30 AM'},
        {'name': 'Rice', 'market': 'Mumbai', 'price': random.randint(1800, 2200), 'arrivals': random.randint(3500, 5000), 'time': '11:00 AM'},
        {'name': 'Cotton', 'market': 'Ahmedabad', 'price': random.randint(6000, 7000), 'arrivals': random.randint(2500, 3500), 'time': '10:45 AM'},
        {'name': 'Soybean', 'market': 'Indore', 'price': random.randint(4000, 4500), 'arrivals': random.randint(2000, 3000), 'time': '11:15 AM'},
        {'name': 'Sugarcane', 'market': 'Lucknow', 'price': random.randint(250, 350), 'arrivals': random.randint(8000, 12000), 'time': '10:00 AM'},
    ]
    return commodities

# Routes
@app.route('/')
def dashboard():
    iot_data = get_iot_data()
    predictions = get_growth_predictions()
    
    return render_template('dashboard.html', 
                           iot_data=iot_data,
                           predictions=predictions)

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        flash('No file selected')
        return redirect(request.url)
    
    file = request.files['file']
    
    if file.filename == '':
        flash('No file selected')
        return redirect(url_for('dashboard'))
    
    if file and allowed_file(file.filename):
        # Generate unique filename and save file
        filename = str(uuid.uuid4()) + '.' + file.filename.rsplit('.', 1)[1].lower()
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Process with Plant.ID API
        try:
            # The Plant.ID API documentation suggests converting images to base64
            # and sending them in a JSON body.
            with open(filepath, "rb") as img_file:
                # Read image and encode as base64
                image_bytes = img_file.read()
                base64_image = base64.b64encode(image_bytes).decode('utf-8')

            headers = {
                "Content-Type": "application/json",
                "Api-Key": os.getenv("PLANT_ID_API_KEY")  # Use the new API key variable
            }

            json_data = {
                "images": [base64_image],
                "latitude": 26.2183,
                "longitude": 75.7860,
                # Request a specific plant ID and disease details
                "details": ["description", "treatment", "preventive_measures"]
            }
            PLANT_ID_URL = "https://api.plant.id/v2/health_assessment"
            response = requests.post(PLANT_ID_URL, json=json_data, headers=headers)

            if response.status_code == 200:
                api_result = response.json()
                # Plant.ID API response structure is different
                if 'predicted_diagnoses' in api_result and api_result['predicted_diagnoses']:
                    # Get the most likely diagnosis
                    main_diagnosis = api_result['predicted_diagnoses'][0]
                    
                    diagnosis_result = {
                        'disease': main_diagnosis.get('common_name', 'Unknown'),
                        'confidence': f"{main_diagnosis.get('diagnosis_likelihood', 'Unknown').capitalize()}",
                        'severity': f"{api_result.get('crop_health', 'Unknown').capitalize()}",
                        'treatment': ", ".join(main_diagnosis.get('treatment_chemical', []) + main_diagnosis.get('treatment_organic', [])),
                        'prevention': ", ".join(main_diagnosis.get('preventive_measures', []))
                    }
                else:
                    # Fallback if no diagnosis is found
                    raise Exception("No disease diagnosis found in API response.")
            else:
                raise Exception(f"API Error: {response.status_code} - {response.text}")
                    
        except Exception as e:
            print(f"Error processing image: {e}")
            flash(f"Error analyzing image: {e}")
            # Use mock data as fallback in case of an error
            diagnosis_result = {
                'disease': 'Early Blight (Fallback)',
                'severity': '75%',
                'confidence': '92%',
                'treatment': 'Apply copper-based fungicide',
                'prevention': 'Ensure proper plant spacing and ventilation'
            }
        
        return render_template('dashboard.html', 
                               uploaded_image=filename,
                               diagnosis_result=diagnosis_result,
                               iot_data=get_iot_data(),
                               predictions=get_growth_predictions())
    else:
        flash('Invalid file type. Please upload PNG, JPG, JPEG, or GIF files.')
        return redirect(url_for('dashboard'))

@app.route('/iot')
def iot_monitoring():
    iot_data = get_iot_data()
    predictions = get_growth_predictions()
    crop_varieties = get_crop_varieties()
    
    return render_template('iot_monitoring_growthing.html', 
                           iot_data=iot_data,
                           predictions=predictions,
                           crop_varieties=crop_varieties)

@app.route('/market')
def market_dashboard():
    market_data = get_market_data()
    
    # Calculate price trends
    wheat_trend = {
        'change': '+2.5%',
        'direction': 'up',
        'last_30_days': '+2.5%'
    }
    
    return render_template('market_dashboard.html', 
                           market_data=market_data,
                           wheat_trend=wheat_trend)

@app.route('/disease')
def diseas():
    return render_template('diseas.html')

@app.route('/refresh-data')
def refresh_data():
    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    app.run(debug=True, port=5000)