import pandas as pd
from pymongo import MongoClient
from datetime import datetime, timedelta

# MongoDB connection setup
client = MongoClient('mongodb://localhost:27017/')
db = client['attendance_db']
checkin_collection = db['Check-In']
checkout_collection = db['Check-Out']

def get_weekly_data():
    # Get the current date and calculate the start of the week (Monday)
    today = datetime.now()
    start_of_week = today - timedelta(days=today.weekday())
    
    # Fetch check-in and check-out data for the current week
    checkins = list(checkin_collection.find({"date": {"$gte": start_of_week.strftime('%Y-%m-%d')}}))
    checkouts = list(checkout_collection.find({"date": {"$gte": start_of_week.strftime('%Y-%m-%d')}}))
    
    # Convert data to DataFrame for easier manipulation
    checkin_df = pd.DataFrame(checkins)
    checkout_df = pd.DataFrame(checkouts)
    
    # Merge check-in and check-out data on employee_id and date
    merged_df = pd.merge(checkin_df, checkout_df, on=["employee_id", "date"], suffixes=('_in', '_out'))
    
    # Calculate total working hours
    merged_df['check_in_time'] = pd.to_datetime(merged_df['check_in_time'], format='%H:%M:%S')
    merged_df['check_out_time'] = pd.to_datetime(merged_df['check_out_time'], format='%H:%M:%S')
    merged_df['working_hours'] = (merged_df['check_out_time'] - merged_df['check_in_time']).dt.total_seconds() / 3600
    
    # Calculate average check-in and check-out times
    avg_checkin_time = merged_df.groupby('employee_id')['check_in_time'].mean().dt.time
    avg_checkout_time = merged_df.groupby('employee_id')['check_out_time'].mean().dt.time
    total_working_hours = merged_df.groupby('employee_id')['working_hours'].sum()
    
    # Create a summary DataFrame
    summary_df = pd.DataFrame({
        'total_working_hours': total_working_hours,
        'average_check_in_time': avg_checkin_time,
        'average_check_out_time': avg_checkout_time
    })
    
    return summary_df

if __name__ == '__main__':
    weekly_data = get_weekly_data()
    print(weekly_data)