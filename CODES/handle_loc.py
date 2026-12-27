from flask import Flask, request, jsonify

app = Flask(__name__)

stored_locations = []

@app.route('/location', methods=['POST'])
def store_location():
    try:
        data = request.get_json()
        lat = data.get('lat')
        lon = data.get('lon')
        if lat is not None and lon is not None:
            stored_locations.append({'lat': lat, 'lon': lon})
            return jsonify({'status': 'success'})
        else:
            return jsonify({'status': 'failure', 'message': 'Invalid data'}), 400
    except Exception as e:
        return jsonify({'status': 'failure', 'message': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)
