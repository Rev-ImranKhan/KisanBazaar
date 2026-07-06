import os
from werkzeug.utils import secure_filename
from flask import current_app
from PIL import Image
import uuid

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']

def save_image(file):
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        unique_name = f"{uuid.uuid4().hex}_{filename}"
        upload_path = current_app.config['UPLOAD_FOLDER']
        os.makedirs(upload_path, exist_ok=True)
        filepath = os.path.join(upload_path, unique_name)
        img = Image.open(file)
        img.thumbnail((800, 600))
        img.save(filepath)
        return unique_name
    return None

INDIAN_STATES = [
    'Andhra Pradesh', 'Arunachal Pradesh', 'Assam', 'Bihar', 'Chhattisgarh',
    'Goa', 'Gujarat', 'Haryana', 'Himachal Pradesh', 'Jharkhand', 'Karnataka',
    'Kerala', 'Madhya Pradesh', 'Maharashtra', 'Manipur', 'Meghalaya', 'Mizoram',
    'Nagaland', 'Odisha', 'Punjab', 'Rajasthan', 'Sikkim', 'Tamil Nadu',
    'Telangana', 'Tripura', 'Uttar Pradesh', 'Uttarakhand', 'West Bengal',
    'Delhi', 'Jammu & Kashmir', 'Ladakh'
]

TRANSPORT_RATES = {
    'tempo':    {'rate_per_km': 12, 'capacity': '1-2 tons',  'emoji': '🛺'},
    'mini_van': {'rate_per_km': 18, 'capacity': '500-800 kg','emoji': '🚐'},
    'truck':    {'rate_per_km': 25, 'capacity': '5-10 tons', 'emoji': '🚛'},
}

def calculate_transport_cost(distance_km, transport_type):
    rate = TRANSPORT_RATES.get(transport_type, {}).get('rate_per_km', 15)
    return round(distance_km * rate, 2)
