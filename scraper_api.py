import os
import sys
from deep_translator import GoogleTranslator
import pandas as pd
import io
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import dataclasses

# Add the downloads folder to sys.path so we can import the user's script
DOWNLOADS_DIR = r"c:\Users\KALEEM FARHAT\Downloads"
if DOWNLOADS_DIR not in sys.path:
    sys.path.append(DOWNLOADS_DIR)

try:
    from google_maps_scraper_updated import MapsScraper, get_cities_for_country
except ImportError as e:
    print(f"Error importing google_maps_scraper_updated: {e}")
    sys.exit(1)

app = Flask(__name__)
CORS(app)

@app.route('/api/scrape', methods=['POST'])
def scrape():
    data = request.json
    industry = data.get('industry')
    location = data.get('location')
    limit = int(data.get('limit', 5))
    
    if not industry or not location:
        return jsonify({"error": "Industry and location are required"}), 400

    scraper = MapsScraper(headless=True)
    try:
        results_objs = scraper.search(industry, location, max_results=limit)
        results = [dataclasses.asdict(obj) for obj in results_objs]
        return jsonify({"status": "success", "data": results})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        scraper.close()

@app.route('/api/translate', methods=['POST'])
def translate():
    if 'file' not in request.files:
        return jsonify({"error": "No file uploaded"}), 400
    
    file = request.files['file']
    if not file.filename.endswith(('.xlsx', '.xls')):
        return jsonify({"error": "Invalid file format. Please upload an Excel file."}), 400
    
    try:
        df = pd.read_excel(file)
        if len(df.columns) < 2:
            return jsonify({"error": "Excel file must have at least 2 columns"}), 400
        
        translator = GoogleTranslator(source='auto', target='ur')
        
        # Limit to first 50 rows for web demo to avoid timeouts
        df_subset = df.head(50)
        
        col1, col2 = df.columns[0], df.columns[1]
        translated_data = []
        
        for index, row in df_subset.iterrows():
            h = str(row[col1]) if pd.notna(row[col1]) else ""
            d = str(row[col2]) if pd.notna(row[col2]) else ""
            
            h_tr = translator.translate(h) if h else ""
            d_tr = translator.translate(d) if d else ""
            
            translated_data.append({
                "English Heading": h,
                "Urdu Heading": h_tr,
                "English Details": d,
                "Urdu Details": d_tr
            })
            
        output_df = pd.DataFrame(translated_data)
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            output_df.to_excel(writer, index=False)
        output.seek(0)
        
        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name='translated_results.xlsx'
        )
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

import qrcode
import base64
from io import BytesIO

@app.route('/api/merge-excel', methods=['POST'])
def merge_excel():
    # ... existing code ...
    if 'files' not in request.files:
        return jsonify({"error": "No files uploaded"}), 400
    
    files = request.files.getlist('files')
    if not files or len(files) < 2:
        return jsonify({"error": "Please select at least 2 Excel files to merge"}), 400
    
    try:
        all_dfs = []
        for file in files:
            if file.filename.endswith(('.xlsx', '.xls')):
                df = pd.read_excel(file)
                all_dfs.append(df)
        
        if not all_dfs:
            return jsonify({"error": "No valid Excel files found"}), 400
        
        merged_df = pd.concat(all_dfs, ignore_index=True)
        
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            merged_df.to_excel(writer, index=False)
        output.seek(0)
        
        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name='merged_files.xlsx'
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/generate-qr', methods=['POST'])
def generate_qr():
    data = request.json
    text = data.get('text')
    if not text:
        return jsonify({"error": "No text or URL provided"}), 400
    
    try:
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(text)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        
        buffered = BytesIO()
        img.save(buffered, format="PNG")
        img_str = base64.b64encode(buffered.getvalue()).decode()
        
        return jsonify({"status": "success", "image": img_str})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/')
def home():
    return jsonify({"message": "API is running", "status": "ok"})

if __name__ == '__main__':
    print("Starting Scraper & Translator API on port 5001...")
    app.run(host='0.0.0.0', port=5001, debug=False)
