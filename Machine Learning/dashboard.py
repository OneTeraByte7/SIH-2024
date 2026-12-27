from flask import Flask, render_template_string
from pymongo import MongoClient
import pandas as pd
import plotly.express as px
from datetime import datetime
from jinja2 import Template

app = Flask(__name__)

# MongoDB configuration
client = MongoClient('mongodb://localhost:27017/')
db = client['GPS']
collection = db['mark']

def get_employee_data():
    # Query MongoDB and convert to DataFrame
    data = list(collection.find({}))
    df = pd.DataFrame(data)
    
    # Convert time fields to datetime
    time_fields = ['check_in_time', 'check_out_time']
    for field in time_fields:
        if field in df:
            df[field] = pd.to_datetime(df[field], errors='coerce')
    
    # Calculate duration in hours
    if all(col in df for col in ['check_in_time', 'check_out_time']):
        df['duration'] = (df['check_out_time'] - df['check_in_time']).dt.total_seconds() / 3600
    
    return df

@app.route('/')
def dashboard():
    df = get_employee_data()
    
    # Create visualizations
    graphs = []
    
    # 1. Employee Check-in Distribution
    if 'employee_id' in df:
        emp_counts = df['employee_id'].value_counts().reset_index()
        fig1 = px.pie(emp_counts, values='count', names='employee_id', 
                     title='Employee Check-in Distribution')
        graphs.append(fig1.to_html(full_html=False))
    
    # 2. Daily Check-in Time Distribution
    if 'check_in_time' in df:
        df['check_in_hour'] = df['check_in_time'].dt.hour
        fig2 = px.histogram(df, x='check_in_hour', nbins=24, 
                          title='Daily Check-in Time Distribution')
        graphs.append(fig2.to_html(full_html=False))
    
    # 3. Location Map Visualization
    if all(col in df for col in ['latitude', 'longitude']):
        fig3 = px.scatter_mapbox(df, lat='latitude', lon='longitude',
                               color='employee_id', zoom=1,
                               mapbox_style='open-street-map',
                               title='Employee Check-in Locations')
        graphs.append(fig3.to_html(full_html=False))
    
    # 4. Average Duration per Employee
    if 'duration' in df and 'employee_id' in df:
        duration_avg = df.groupby('employee_id')['duration'].mean().reset_index()
        fig4 = px.bar(duration_avg, x='employee_id', y='duration',
                     title='Average Duration per Employee (Hours)')
        graphs.append(fig4.to_html(full_html=False))
    
    # 5. Check-ins per Day
    if 'day' in df:
        day_counts = df['day'].value_counts().reset_index()
        fig5 = px.bar(day_counts, x='day', y='count', 
                     title='Check-ins per Day of Week')
        graphs.append(fig5.to_html(full_html=False))

    # HTML Template
    template_str = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Employee Tracking Dashboard</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
        <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
    </head>
    <body>
        <div class="container-fluid">
            <h1 class="my-4 text-center">Employee Tracking Dashboard</h1>
            
            <!-- Summary Stats -->
            <div class="row mb-4">
                <div class="col-md-4">
                    <div class="card bg-primary text-white">
                        <div class="card-body">
                            <h5>Total Check-ins</h5>
                            <h2>{{ total_checkins }}</h2>
                        </div>
                    </div>
                </div>
                <div class="col-md-4">
                    <div class="card bg-success text-white">
                        <div class="card-body">
                            <h5>Unique Employees</h5>
                            <h2>{{ unique_employees }}</h2>
                        </div>
                    </div>
                </div>
                <div class="col-md-4">
                    <div class="card bg-info text-white">
                        <div class="card-body">
                            <h5>Average Duration</h5>
                            <h2>{{ avg_duration|round(2) }} hrs</h2>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Visualizations -->
            {% for graph in graphs %}
            <div class="row mb-4">
                <div class="col-12">
                    <div class="card shadow">
                        <div class="card-body">
                            <div class="graph">{{ graph|safe }}</div>
                        </div>
                    </div>
                </div>
            </div>
            {% endfor %}
        </div>
    </body>
    </html>
    """

    # Calculate summary stats
    stats = {
        'total_checkins': len(df),
        'unique_employees': df['employee_id'].nunique() if 'employee_id' in df else 0,
        'avg_duration': df['duration'].mean() if 'duration' in df else 0,
        'graphs': graphs
    }

    return render_template_string(template_str, **stats)

if __name__ == '__main__':
    app.run(debug=True, port=5000)