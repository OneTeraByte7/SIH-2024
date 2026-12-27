from flask import Flask, render_template_string, request, redirect, url_for, jsonify
from pymongo import MongoClient

app = Flask(__name__)

# MongoDB client setup
client = MongoClient('mongodb://localhost:27017/')
db = client.leave_db
leave_applications = db.leave_applications

# CSS for dark theme
styles = """
body {
    background-color: #121212;
    color: #e0e0e0;
    font-family: Arial, sans-serif;
}

.container {
    max-width: 500px;
    margin: 50px auto;
    padding: 20px;
    background-color: #1e1e1e;
    border-radius: 8px;
    box-shadow: 0 2px 10px rgba(0, 0, 0, 0.3);
}

form input, form select, form textarea {
    width: 100%;
    padding: 10px;
    margin: 10px 0;
    background-color: #333;
    border: 1px solid #444;
    color: #e0e0e0;
    border-radius: 4px;
}

button {
    background-color: #00c853;
    border: none;
    color: white;
    padding: 10px 20px;
    cursor: pointer;
    border-radius: 4px;
    font-size: 16px;
    margin: 10px 0;
    width: 100%;
    display: block;
    text-align: center;
}

.success-message {
    color: #00c853;
    text-align: center;
    margin-top: 20px;
}


"""

# HTML template
template = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Apply for Leave</title>
    <style>{{ styles }}</style>
</head>
<body>
    <div class="container">
        <h2>Apply for Leave</h2>
        <form action="/apply_leave" method="post">
            <label for="employee_id">Employee ID:</label>
            <input type="text" id="employee_id" name="employee_id" required>

            <label for="name">Name:</label>
            <input type="text" id="name" name="name" required>

            <label for="email">Email:</label>
            <input type="email" id="email" name="email" required>

            <label for="start_date">Start Date:</label>
            <input type="date" id="start_date" name="start_date" required>

            <label for="end_date">End Date:</label>
            <input type="date" id="end_date" name="end_date" required>

            <label for="reason">Reason:</label>
            <textarea id="reason" name="reason" rows="4" required></textarea>

            <button type="submit">Submit</button>
        </form>
        {% if message %}
        <p class="success-message">{{ message }}</p>
        {% endif %}
    </div>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(template, styles=styles)

@app.route('/apply_leave', methods=['POST'])
def apply_leave():
    employee_id = request.form['employee_id']
    name = request.form['name']
    email = request.form['email']
    start_date = request.form['start_date']
    end_date = request.form['end_date']
    reason = request.form['reason']

    # Store the data in the MongoDB collection
    leave_application = {
        'employee_id': employee_id,
        'name': name,
        'email': email,
        'start_date': start_date,
        'end_date': end_date,
        'reason': reason,
        'status': 'Pending'
    }
    leave_applications.insert_one(leave_application)

    return render_template_string(template, styles=styles, message="Leave Application Submitted Successfully !!")

@app.route('/view_leave_applications')
def view_leave_applications():
    applications = list(leave_applications.find({}, {'_id': 0}))
    return jsonify(applications)

if __name__ == '__main__':
    app.run(debug=True)
