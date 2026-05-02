import pandas as pd
import os

# Create sample data
data_marks = {
    'Student_ID': ['S101', 'S102', 'S103', 'S104', 'S105'],
    'Name': ['Alice', 'Bob', 'Charlie', 'David', 'Eve'],
    'Marks': [85, 92, 45, 78, 60]
}

data_attendance = {
    'Student_ID': ['S101', 'S102', 'S103', 'S104', 'S105'],
    'Attendance': [95, 88, 70, 92, 85]
}

data_assignment = {
    'Student_ID': ['S101', 'S102', 'S103', 'S104', 'S105'],
    'Assignment': [90, 85, 50, 80, 75]
}

# Create CSVs
pd.DataFrame(data_marks).to_csv('sample_marks.csv', index=False)
pd.DataFrame(data_attendance).to_csv('sample_attendance.csv', index=False)
pd.DataFrame(data_assignment).to_csv('sample_assignment.csv', index=False)

print("Sample files created: sample_marks.csv, sample_attendance.csv, sample_assignment.csv")
