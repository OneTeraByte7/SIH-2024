import cv2
import base64
from pymongo import MongoClient
from flask import Flask, render_template_string, request, redirect, url_for, Response
import time

# Initialize Flask app
app = Flask(__name__)

# MongoDB connection
client = MongoClient('mongodb://localhost:27017/')
db = client['attendance_db']
collection = db['Register']

# Global variables
employee_id = None
camera = None  # Camera will be initialized only when needed
capture_face = False  # Flag to indicate when to capture the face

# Haar Cascade for face detection
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

def save_face_data(employee_id, face_img):
    """
    Save face data to MongoDB.
    """
    try:
        # Encode the face image to base64
        _, buffer = cv2.imencode('.jpg', face_img)
        face_data = base64.b64encode(buffer).decode('utf-8')

        # Save face data to MongoDB
        collection.insert_one({"employee_id": employee_id, "face_data": face_data})
        return True
    except Exception as e:
        print(f"Error saving face data: {e}")
        return False

def generate_frames():
    """
    Generate video frames for the Flask video feed.
    """
    global camera, capture_face, employee_id
    camera = cv2.VideoCapture(0)  # Initialize camera here

    while True:
        success, frame = camera.read()
        if not success:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))

        # Draw a blue rectangle around the detected face
        for (x, y, w, h) in faces:
            cv2.rectangle(frame, (x, y), (x + w, y + h), (255, 0, 0), 2)

        # Check if the user has pressed Enter to capture the face
        if capture_face:
            for (x, y, w, h) in faces:
                if save_face_data(employee_id, frame[y:y + h, x:x + w]):
                    capture_face = False  # Reset the capture flag
                    break

            # Stop the webcam feed after capturing the face
            camera.release()
            cv2.destroyAllWindows()
            break

        ret, buffer = cv2.imencode('.jpg', frame)
        frame = buffer.tobytes()
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')

@app.route('/video_feed')
def video_feed():
    """
    Route for the live video feed.
    """
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/capture_face', methods=['POST'])
def trigger_capture():
    """
    Route to trigger face capture.
    """
    global capture_face
    capture_face = True
    return '', 204  # Return an empty response

@app.route('/', methods=['GET', 'POST'])
def home():
    """
    Home route for employee ID input.
    """
    global employee_id
    if request.method == 'POST':
        if 'employee_id' in request.form:
            employee_id = request.form['employee_id']
            if employee_id:
                return redirect(url_for('register'))
            else:
                return redirect(url_for('error'))

    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Face Registration</title>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body {
                background-color: #121212;
                color: #ffffff;
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                display: flex;
                justify-content: center;
                align-items: center;
                height: 100vh;
                margin: 0;
            }
            .container {
                text-align: center;
                background-color: #1e1e1e;
                padding: 20px;
                border-radius: 10px;
                box-shadow: 0 0 20px rgba(0,0,0,0.5);
            }
            input[type="text"], button {
                padding: 10px;
                margin: 10px 0;
                border: none;
                border-radius: 5px;
            }
            input[type="text"] {
                width: calc(100% - 24px);
                background-color: #333333;
                color: #ffffff;
            }
            button {
                background-color: #6200ea;
                color: #ffffff;
                cursor: pointer;
                transition: background-color 0.3s;
            }
            button:hover {
                background-color: #3700b3;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Face Registration</h1>
            <form method="POST">
                <label for="employee_id">Enter Employee ID:</label><br>
                <input type="text" id="employee_id" name="employee_id" required><br>
                <button type="submit">Register</button>
            </form>
        </div>
    </body>
    </html>
    ''')

@app.route('/register')
def register():
    """
    Route for the registration page.
    """
    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Face Registration</title>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body {
                background-color: #121212;
                color: #ffffff;
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                display: flex;
                justify-content: center;
                align-items: center;
                height: 100vh;
                margin: 0;
            }
            .container {
                text-align: center;
                background-color: #1e1e1e;
                padding: 20px;
                border-radius: 10px;
                box-shadow: 0 0 20px rgba(0,0,0,0.5);
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Registering Face...</h1>
            <img src="{{ url_for('video_feed') }}" width="100%">
            <p>Press Enter to capture your face.</p>
        </div>
        <script>
            document.addEventListener('keydown', function(event) {
                if (event.key === 'Enter') {
                    fetch('/capture_face', { method: 'POST' })
                        .then(response => {
                            if (response.ok) {
                                alert('Face captured successfully!');
                                window.location.href = "{{ url_for('success') }}"; // Redirect to success page
                            }
                        });
                }
            });
        </script>
    </body>
    </html>
    ''')

@app.route('/success')
def success():
    """
    Route for successful face registration.
    """
    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Face Registration Success</title>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body {
                background-color: #121212;
                color: #ffffff;
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                display: flex;
                justify-content: center;
                align-items: center;
                height: 100vh;
                margin: 0;
            }
            .container {
                text-align: center;
                background-color: #1e1e1e;
                padding: 20px;
                border-radius: 10px;
                box-shadow: 0 0 20px rgba(0,0,0,0.5);
            }
            button {
                padding: 10px;
                margin: 10px 0;
                border: none;
                border-radius: 5px;
                background-color: #6200ea;
                color: #ffffff;
                cursor: pointer;
                transition: background-color 0.3s;
            }
            button:hover {
                background-color: #3700b3;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Face Registered Successfully!</h1>
            <a href="{{ url_for('home') }}">
                <button>Back to Registration</button>
            </a>
        </div>
    </body>
    </html>
    ''')

@app.route('/error')
def error():
    """
    Route for registration error.
    """
    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Face Registration Error</title>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body {
                background-color: #121212;
                color: #ffffff;
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                display: flex;
                justify-content: center;
                align-items: center;
                height: 100vh;
                margin: 0;
            }
            .container {
                text-align: center;
                background-color: #1e1e1e;
                padding: 20px;
                border-radius: 10px;
                box-shadow: 0 0 20px rgba(0,0,0,0.5);
            }
            button {
                padding: 10px;
                margin: 10px 0;
                border: none;
                border-radius: 5px;
                background-color: #6200ea;
                color: #ffffff;
                cursor: pointer;
                transition: background-color 0.3s;
            }
            button:hover {
                background-color: #3700b3;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Error: Employee ID not provided!</h1>
            <a href="{{ url_for('home') }}">
                <button>Back to Registration</button>
            </a>
        </div>
    </body>
    </html>
    ''')

if __name__ == '__main__':
    app.run(debug=True)