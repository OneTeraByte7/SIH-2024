import cv2
import numpy as np
from datetime import datetime
from pymongo import MongoClient
import base64

# MongoDB connection setup
client = MongoClient('mongodb://localhost:27017/')
db = client['attendance_db']
register_collection = db['Register']
checkout_collection = db['Check-Out']

def load_registered_faces():
    face_data = []
    face_ids = []
    for record in register_collection.find():
        employee_id = record['employee_id']
        face_data_base64 = record['face_data']
        face_data_bytes = base64.b64decode(face_data_base64)
        face_img = np.frombuffer(face_data_bytes, dtype=np.uint8)
        face_img = cv2.imdecode(face_img, cv2.IMREAD_GRAYSCALE)
        face_data.append(face_img)
        face_ids.append(employee_id)
    return face_data, face_ids

def has_checked_out_today(employee_id):
    today = datetime.now().strftime('%Y-%m-%d')
    record = checkout_collection.find_one({"employee_id": employee_id, "date": today})
    return record is not None

def mark_employee_checkout(employee_id, marked_attendance):
    if employee_id not in marked_attendance and not has_checked_out_today(employee_id):
        try:
            now = datetime.now()
            date = now.strftime('%Y-%m-%d')
            day = now.strftime('%A')
            check_out = now.strftime('%H:%M:%S')
            checkout_collection.insert_one({
                "employee_id": employee_id,
                "date": date,
                "day": day,
                "check_out_time": check_out
            })
            marked_attendance.add(employee_id)
            print(f'Checkout marked for Employee ID: {employee_id}')
            return 'Check-out marked successfully', (0, 255, 0)  # Green box
        except Exception as e:
            print(f"Error inserting into MongoDB: {e}")
            return f"Error inserting into MongoDB: {e}", (0, 0, 255)  # Red box
    else:
        message = "Checked-Out Already"
        print(message)
        return message, (0, 0, 255)  # Red box

def compare_faces(face_img, registered_face):
    # Use histogram comparison for faster face matching
    face_img_hist = cv2.calcHist([face_img], [0], None, [256], [0, 256])
    registered_face_hist = cv2.calcHist([registered_face], [0], None, [256], [0, 256])
    comparison = cv2.compareHist(face_img_hist, registered_face_hist, cv2.HISTCMP_CORREL)
    return comparison

def mark_attendance():
    cap = cv2.VideoCapture(0)
    marked_attendance = set()
    face_data, face_ids = load_registered_faces()

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Failed to grab frame")
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))

        for (x, y, w, h) in faces:
            face_img = gray[y:y+h, x:x+w]

            # Show blue box while comparing faces
            cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 0, 0), 2)  # Blue box
            cv2.imshow('Attendance', frame)

            for registered_face, employee_id in zip(face_data, face_ids):
                registered_face = cv2.resize(registered_face, (200, 200))
                comparison = compare_faces(face_img, registered_face)
                if comparison > 0.8:  # Adjust threshold as needed
                    message, color = mark_employee_checkout(employee_id, marked_attendance)
                    cv2.putText(frame, message, (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)  # Increased font size
                    cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)  # Green box
                    cv2.imshow('Attendance', frame)
                    cv2.waitKey(3000)  # Wait for 3 seconds
                    cap.release()
                    cv2.destroyAllWindows()
                    print(message)
                    return

        # Display the resulting frame
        cv2.imshow('Attendance', frame)

        # Press 'Enter' to quit
        if cv2.waitKey(1) & 0xFF == 13:  # 13 is the Enter key
            break

    # Release the camera and close windows
    cap.release()
    cv2.destroyAllWindows()

if __name__ == '__main__':
    mark_attendance()
