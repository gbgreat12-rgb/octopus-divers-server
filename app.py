"""
Octopus Divers — PDF Fill Server
Receives form JSON → fills the registration PDF → returns the filled PDF bytes
as base64 so Apps Script can save it to Google Drive.
"""
import os, io, json, base64, traceback
from flask import Flask, request, jsonify
from fill_pdf import fill_pdf

app = Flask(__name__)

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'service': 'Octopus Divers PDF Server'})

@app.route('/fill-pdf', methods=['POST'])
def fill_pdf_endpoint():
    try:
        data = request.get_json(force=True)
        if not data:
            return jsonify({'error': 'No JSON body received'}), 400

        template_path = os.path.join(os.path.dirname(__file__), 'registration_template.pdf')

        # Fill the PDF into a buffer
        output_buf = io.BytesIO()
        fill_pdf(data, template_path, output_buf)
        output_buf.seek(0)

        pdf_b64 = base64.b64encode(output_buf.read()).decode('utf-8')
        return jsonify({'pdf': pdf_b64, 'status': 'ok'})

    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port)
