import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# 1. Marks Only
data_marks = {
    'Student_ID': ['S101', 'S102', 'S103', 'S104', 'S105', 'S106'],
    'Name': ['Alice', 'Bob', 'Charlie', 'David', 'Eve', 'Frank'],
    'Marks': [85, 92, 45, 78, 60, 88]
}
pd.DataFrame(data_marks).to_csv('marks_only.csv', index=False)

# 2. Attendance with Dates (Trend Analysis)
dates = [datetime(2026, 1, 1) + timedelta(days=i) for i in range(10)]
data_trend = []
for d in dates:
    for s_id in ['S101', 'S102', 'S103']:
        data_trend.append({
            'Date': d.strftime('%Y-%m-%d'),
            'Student_ID': s_id,
            'Attendance': np.random.choice([0, 100]),
            'Marks': np.random.randint(40, 100) # Daily quiz marks for trend
        })
pd.DataFrame(data_trend).to_csv('attendance_trends.csv', index=False)

# 3. Simple Attendance
data_attn = {
    'Student_ID': ['S101', 'S102', 'S103', 'S104', 'S105'],
    'Attendance': [95, 80, 40, 99, 75]
}
pd.DataFrame(data_attn).to_csv('attendance_simple.csv', index=False)

print("Complex samples generated: marks_only.csv, attendance_trends.csv, attendance_simple.csv")
