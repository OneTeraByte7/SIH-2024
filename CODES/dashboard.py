from flask import Flask, render_template_string, request, redirect, url_for, flash
import dash
import dash_core_components as dcc
import dash_html_components as html
import dash_bootstrap_components as dbc
from dash.dependencies import Input, Output
import plotly.express as px
import pandas as pd
import pymongo
import datetime

# Flask app initialization
app = Flask(__name__)
app.secret_key = "supersecretkey"

# MongoDB connection
client = pymongo.MongoClient("mongodb://localhost:27017/")
attendance_db = client['attendance_db']
check_in_collection = attendance_db['Check-In']
check_out_collection = attendance_db['Check-Out']
gps_db = client['GPS']
mark_collection = gps_db['mark']
leave_collection = attendance_db['leave_applications']

# Fetch data from MongoDB
check_in_data = list(check_in_collection.find())
check_out_data = list(check_out_collection.find())
gps_data = list(mark_collection.find())

# Convert to DataFrame
check_in_df = pd.DataFrame(check_in_data)
check_out_df = pd.DataFrame(check_out_data)
gps_df = pd.DataFrame(gps_data)

# Merge Check-In and Check-Out data
attendance_df = pd.merge(check_in_df, check_out_df, on=['employee_id', 'date', 'day'], suffixes=('_in', '_out'))

# Convert time columns to datetime
attendance_df['check_in_time'] = pd.to_datetime(attendance_df['check_in_time'])
attendance_df['check_out_time'] = pd.to_datetime(attendance_df['check_out_time'])

# Calculate working hours
attendance_df['working_hours'] = (attendance_df['check_out_time'] - attendance_df['check_in_time']).dt.total_seconds() / 3600
# Initialize Dash app
dash_app = dash.Dash(__name__, server=app, url_base_pathname='/dashboard/', external_stylesheets=[dbc.themes.DARKLY])

# Layout for Dash app
dash_app.layout = dbc.Container([
    dbc.Row([
        dbc.Col(html.H1("Employee Data Dashboard", className="text-center text-light mb-4"), width=12)
    ]),
    dbc.Row([
        dbc.Col(dcc.Dropdown(
            id='employee-dropdown',
            options=[{'label': f'Employee {i}', 'value': i} for i in attendance_df['employee_id'].unique()],
            placeholder="Select an Employee",
            className="mb-4"
        ), width=12)
    ]),
    dbc.Row([
        dbc.Col(dcc.Graph(id='working-hours-bar-chart'), width=12)
    ]),
    dbc.Row([
        dbc.Col(dcc.Graph(id='total-hours-pie-chart'), width=12)
    ]),
    dbc.Row([
        dbc.Col(dcc.Graph(id='attendance-line-chart'), width=12)
    ]),
    dbc.Row([
        dbc.Col(html.H3("GeoScape", className="text-center text-light mt-4"), width=12)
    ])
], fluid=True, className="bg-dark")

@dash_app.callback(
    [Output('working-hours-bar-chart', 'figure'),
     Output('total-hours-pie-chart', 'figure'),
     Output('attendance-line-chart', 'figure')],
    [Input('employee-dropdown', 'value')]
)
def update_dashboard(selected_employee):
    if selected_employee is None:
        filtered_df = attendance_df
    else:
        filtered_df = attendance_df[attendance_df['employee_id'] == selected_employee]
    
    # Bar Chart: Working Hours per Day
    bar_chart = px.bar(filtered_df, x='date', y='working_hours', title='Working Hours per Day', 
                       labels={'date': 'Date', 'working_hours': 'Working Hours'},
                       template='plotly_dark')
    
    # Pie Chart: Total Working Hours per Employee
    total_hours = attendance_df.groupby('employee_id')['working_hours'].sum().reset_index()
    pie_chart = px.pie(total_hours, values='working_hours', names='employee_id', title='Total Working Hours per Employee',
                       template='plotly_dark')

    # Line Chart: Attendance Over Time
    line_chart = px.line(filtered_df, x='date', y='working_hours', title='Attendance Over Time', 
                         labels={'date': 'Date', 'working_hours': 'Working Hours'},
                         template='plotly_dark')
    
    return bar_chart, pie_chart, line_chart
@app.route('/')
def home():
    return render_template_string("""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>Home</title>
        <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
    </head>
    <body class="bg-dark text-light">
        <div class="container">
            <h1 class="text-center">Welcome to the Boss Dashboard</h1>
            <div class="list-group">
                <a href="{{ url_for('attendance') }}" class="list-group-item list-group-item-dark">Mark Attendance</a>
                <a href="{{ url_for('geofence') }}" class="list-group-item list-group-item-dark">Manage Geofence</a>
                <a href="{{ url_for('leave') }}" class="list-group-item list-group-item-dark">Leave Applications</a>
                <a href="{{ url_for('data') }}" class="list-group-item list-group-item-dark">View Data</a>
                <a href="/dashboard/" class="list-group-item list-group-item-dark">Dashboard</a>
            </div>
        </div>
    </body>
    </html>
    """)

@app.route('/attendance', methods=['GET', 'POST'])
def attendance():
    if request.method == 'POST':
        employee_id = request.form['employee_id']
        date = request.form['date']
        day = request.form['day']
        check_in_time = request.form['check_in_time']
        check_out_time = request.form['check_out_time']
        
        check_in_collection.insert_one({'employee_id': employee_id, 'date': date, 'day': day, 'check_in_time': check_in_time})
        check_out_collection.insert_one({'employee_id': employee_id, 'date': date, 'day': day, 'check_out_time': check_out_time})
        
        flash('Attendance marked successfully!', 'success')
        return redirect(url_for('attendance'))
    
    return render_template_string("""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>Mark Attendance</title>
        <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
    </head>
    <body class="bg-dark text-light">
        <div class="container">
            <h1 class="text-center">Mark Attendance</h1>
            <form method="post" action="{{ url_for('attendance') }}">
                <div class="form-group">
                    <label for="employee_id">Employee ID</label>
                    <input type="text" class="form-control" id="employee_id" name="employee_id" required>
                </div>
                <div class="form-group">
                    <label for="date">Date</label>
                    <input type="date" class="form-control" id="date" name="date" required>
                </div>
                <div class="form-group">
                    <label for="day">Day</label>
                    <input type="text" class="form-control" id="day" name="day" required>
                </div>
                <div class="form-group">
                    <label for="check_in_time">Check-In Time</label>
                    <input type="time" class="form-control" id="check_in_time" name="check_in_time" required>
                </div>
                <div class="form-group">
                    <label for="check_out_time">Check-Out Time</label>
                    <input type="time" class="form-control" id="check_out_time" name="check_out_time" required>
                </div>
                <button type="submit" class="btn btn-primary">Submit</button>
            </form>
        </div>
    </body>
    </html>
    """)

@app.route('/geofence')
def geofence():
    return render_template_string("""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>Manage Geofence</title>
        <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
    </head>
    <body class="bg-dark text-light">
        <div class="container">
            <h1 class="text-center">Manage Geofence</h1>
            <table class="table table-dark table-striped">
                <thead>
                    <tr>
                        <th>Employee ID</th>
                        <th>Latitude</th>
                        <th>Longitude</th>
                        <th>Date</th>
                        <th>Time</th>
                    </tr>
                </thead>
                <tbody>
                    {% for item in data %}
                    <tr>
                        <td>{{ item['employee_id'] }}</td>
                        <td>{{ item['latitude'] }}</td>
                        <td>{{ item['longitude'] }}</td>
                        <td>{{ item['date'] }}</td>
                        <td>{{ item['time'] }}</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </body>
    </html>
    """, data=gps_df.to_dict('records'))
@app.route('/leave', methods=['GET', 'POST'])
def leave():
    if request.method == 'POST':
        employee_id = request.form['employee_id']
        start_date = request.form['start_date']
        end_date = request.form['end_date']
        reason = request.form['reason']
        
        leave_collection.insert_one({'employee_id': employee_id, 'start_date': start_date, 'end_date': end_date, 'reason': reason})
        
        flash('Leave application submitted!', 'success')
        return redirect(url_for('leave'))
    
    return render_template_string("""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>Leave Applications</title>
        <link rel="stylesheet" href="{{ url_for(filename='style.css') }}">
    </head>
    <body class="bg-dark text-light">
        <div class="container">
            <h1 class="text-center">Leave Applications</h1>
            <form method="post" action="{{ url_for('leave') }}">
                <div class="form-group">
                    <label for="employee_id">Employee ID</label>
                    <input type="text" class="form-control" id="employee_id" name="employee_id" required>
                </div>
                <div class="form-group">
                    <label for="start_date">Start Date</label>
                    <input type="date" class="form-control" id="start_date" name="start_date" required>
                </div>
                <div class="form-group">
                    <label for="end_date">End Date</label>
                    <input type="date" class="form-control" id="end_date" name="end_date" required>
                </div>
                <div class="form-group">
                    <label for="reason">Reason</label>
                    <textarea class="form-control" id="reason" name="reason" rows="3" required></textarea>
                </div>
                <button type="submit" class="btn btn-primary">Submit</button>
            </form>
        </div>
    </body>
    </html>
    """)

@app.route('/data')
def data():
    return render_template_string("""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>View Data</title>
        <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
    </head>
    <body class="bg-dark text-light">
        <div class="container">
            <h1 class="text-center">View Data</h1>
            <table class="table table-dark table-striped">
                <thead>
                    <tr>
                        <th>Employee ID</th>
                        <th>Date</th>
                        <th>Day</th>
                        <th>Check-In Time</th>
                        <th>Check-Out Time</th>
                        <th>Working Hours</th>
                    </tr>
                </thead>
                <tbody>
                    {% for item in data %}
                    <tr>
                        <td>{{ item['employee_id'] }}</td>
                        <td>{{ item['date'] }}</td>
                        <td>{{ item['day'] }}</td>
                        <td>{{ item['check_in_time'] }}</td>
                        <td>{{ item['check_out_time'] }}</td>
                        <td>{{ item['working_hours'] }}</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </body>
    </html>
    """, data=attendance_df.to_dict('records'))
if __name__ == '__main__':
    app.run(debug=True)
