from flask import Flask, render_template_string, redirect, url_for, request
from pymongo import MongoClient
from bson import ObjectId

app = Flask(__name__)

# Connect to MongoDB
client = MongoClient('mongodb://localhost:27017/')
db = client['leave_db']
collection = db['leave_applications']

@app.route('/')
def index():
    leave_applications = list(collection.find())
    html_code = '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Leave Applications</title>
        <style>
            body {
                background-color: #121212;
                color: #FFFFFF;
                font-family: Arial, sans-serif;
                margin: 0;
                padding: 20px;
            }
            h1 {
                text-align: center;
                color: #00FF7F;
            }
            table {
                width: 100%;
                border-collapse: collapse;
                margin-top: 20px;
            }
            th, td {
                padding: 15px;
                text-align: left;
                border-bottom: 1px solid #444;
            }
            th {
                background-color: #333;
                color: #00FF7F;
            }
            tr:hover {
                background-color: #333;
            }
            .btn {
                padding: 10px 20px;
                margin: 5px;
                text-decoration: none;
                color: white;
                border-radius: 5px;
                text-align: center;
                display: inline-block;
            }
            .btn-accept {
                background-color: #28a745; /* Green */
            }
            .btn-reject {
                background-color: #dc3545; /* Red */
            }
            .btn-edit {
                background-color: #ffc107; /* Yellow */
            }
        </style>
    </head>
    <body>
        <h1>Leave Applications</h1>
        <table>
            <thead>
                <tr>
                    <th>Employee ID</th>
                    <th>Employee Name</th>
                    <th>Start Date</th>
                    <th>End Date</th>
                    <th>Reason</th>
                    <th>Status</th>
                    <th>Actions</th>
                </tr>
            </thead>
            <tbody>
                {% for application in applications %}
                <tr>
                    <td>{{ application.employee_id }}</td>
                    <td>{{ application.name }}</td>
                    <td>{{ application.start_date }}</td>
                    <td>{{ application.end_date }}</td>
                    <td>{{ application.reason }}</td>
                    <td>{{ application.status }}</td>
                    <td>
                        {% if application.status == 'Pending' %}
                        <a href="{{ url_for('accept', id=application._id) }}" class="btn btn-accept">Accept</a>
                        <a href="{{ url_for('reject', id=application._id) }}" class="btn btn-reject">Reject</a>
                        {% else %}
                        No actions available
                        {% endif %}
                        <a href="{{ url_for('edit_status', id=application._id) }}" class="btn btn-edit">Edit Status</a>
                    </td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </body>
    </html>
    '''
    return render_template_string(html_code, applications=leave_applications)

@app.route('/accept/<string:id>')
def accept(id):
    collection.update_one({'_id': ObjectId(id)}, {'$set': {'status': 'Accepted'}})
    return redirect(url_for('index'))

@app.route('/reject/<string:id>')
def reject(id):
    collection.update_one({'_id': ObjectId(id)}, {'$set': {'status': 'Rejected'}})
    return redirect(url_for('index'))

@app.route('/edit_status/<string:id>', methods=['GET', 'POST'])
def edit_status(id):
    if request.method == 'POST':
        new_status = request.form['status']
        collection.update_one({'_id': ObjectId(id)}, {'$set': {'status': new_status}})
        return redirect(url_for('index'))
    
    leave_application = collection.find_one({'_id': ObjectId(id)})
    html_code = '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Edit Status</title>
        <style>
            body {
                background-color: #121212;
                color: #FFFFFF;
                font-family: Arial, sans-serif;
                margin: 0;
                padding: 20px;
            }
            h1 {
                text-align: center;
                color: #00FF7F;
            }
            .container {
                max-width: 600px;
                margin: 0 auto;
                background-color: #333;
                padding: 20px;
                border-radius: 10px;
            }
            .btn {
                padding: 10px 20px;
                margin: 5px;
                text-decoration: none;
                color: white;
                border-radius: 5px;
                text-align: center;
                display: inline-block;
            }
            .btn-save {
                background-color: #28a745; /* Green */
            }
            .btn-cancel {
                background-color: #dc3545; /* Red */
            }
            label {
                display: block;
                margin: 10px 0;
            }
            select {
                width: 100%;
                padding: 10px;
                margin: 10px 0;
            }
        </style>
    </head>
    <body>
        <h1>Edit Status</h1>
        <div class="container">
            <form method="post">
                <label for="status">Status:</label>
                <select id="status" name="status">
                    <option value="Pending" {% if leave_application.status == 'Pending' %}selected{% endif %}>Pending</option>
                    <option value="Accepted" {% if leave_application.status == 'Accepted' %}selected{% endif %}>Accepted</option>
                    <option value="Rejected" {% if leave_application.status == 'Rejected' %}selected{% endif %}>Rejected</option>
                </select>
                <button type="submit" class="btn btn-save">Save</button>
                <a href="{{ url_for('index') }}" class="btn btn-cancel">Cancel</a>
            </form>
        </div>
    </body>
    </html>
    '''
    return render_template_string(html_code, leave_application=leave_application)

if __name__ == '__main__':
    app.run(debug=True)
