import os
import pandas as pd
from flask import Flask, request, send_file, render_template, jsonify
from pymongo import MongoClient
from werkzeug.utils import secure_filename
import openpyxl
import numpy as np

app = Flask(__name__)

# Configurations
UPLOAD_FOLDER = 'uploads'
OUTPUT_FOLDER = 'outputs'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['OUTPUT_FOLDER'] = OUTPUT_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB limit

# MongoDB Setup
try:
    client = MongoClient('mongodb://localhost:27017/')
    db = client['college_automation']
    raw_collection = db['raw_data']
    processed_collection = db['processed_results']
except Exception as e:
    print(f"Error connecting to MongoDB: {e}")

# Ensure folders exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

def calculate_grade(score):
    if score >= 90: return 'A'
    elif score >= 75: return 'B'
    elif score >= 50: return 'C'
    else: return 'Fail'

def process_data(marks_path, attendance_path, assignment_path):
    # Load files
    def load_file(path):
        if path.endswith('.csv'):
            return pd.read_csv(path)
        else:
            return pd.read_excel(path)

    df_marks = load_file(marks_path)
    df_attendance = load_file(attendance_path)
    df_assignment = load_file(assignment_path)

    # Basic Cleaning: Strip column names
    df_marks.columns = df_marks.columns.str.strip()
    df_attendance.columns = df_attendance.columns.str.strip()
    df_assignment.columns = df_assignment.columns.str.strip()

    # Validation: Check for Student_ID
    if 'Student_ID' not in df_marks.columns or 'Student_ID' not in df_attendance.columns or 'Student_ID' not in df_assignment.columns:
        raise ValueError("All files must contain 'Student_ID' column.")

    # Merge
    merged_df = df_marks.merge(df_attendance, on='Student_ID', how='inner')
    merged_df = merged_df.merge(df_assignment, on='Student_ID', how='inner')

    # Ensure necessary columns for calculation exist
    # Expecting: Marks, Attendance, Assignment (or similar)
    # We will try to guess or use standard names from requirements
    # Final Score = (Marks * 0.7) + (Attendance * 0.1) + (Assignment * 0.2)
    
    # Mapping logic for flexible column names if needed
    col_marks = 'Marks' if 'Marks' in merged_df.columns else None
    col_attendance = 'Attendance' if 'Attendance' in merged_df.columns else None
    col_assignment = 'Assignment' if 'Assignment' in merged_df.columns else None

    if not all([col_marks, col_attendance, col_assignment]):
        # Try to find columns if names are slightly different (e.g. 'marks', 'attendance_pct')
        # For simplicity in this version, we expect exact names or very close
        raise ValueError("Missing required data columns: 'Marks', 'Attendance', 'Assignment'")

    # Processing
    merged_df['Final_Score'] = (merged_df[col_marks] * 0.7) + \
                               (merged_df[col_attendance] * 0.1) + \
                               (merged_df[col_assignment] * 0.2)
    
    merged_df['Grade'] = merged_df['Final_Score'].apply(calculate_grade)
    merged_df['Status'] = merged_df['Final_Score'].apply(lambda x: 'Pass' if x >= 50 else 'Fail')

    return merged_df

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_files():
    if 'files' not in request.files:
        return jsonify({'error': 'No files uploaded'}), 400

    uploaded_files = request.files.getlist('files')
    if not uploaded_files or uploaded_files[0].filename == '':
        return jsonify({'error': 'No files selected'}), 400

    dataframes = []
    for file in uploaded_files:
        filename = secure_filename(file.filename)
        path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(path)
        
        try:
            if filename.endswith('.csv'):
                df = pd.read_csv(path)
            else:
                df = pd.read_excel(path)
            
            df.columns = df.columns.str.strip()
            # Force Student_ID to string if it exists for consistent merging
            if 'Student_ID' in df.columns:
                df['Student_ID'] = df['Student_ID'].astype(str).str.strip()
            dataframes.append(df)
        except Exception as e:
            print(f"Error reading {filename}: {e}")

    if not dataframes:
        return jsonify({'error': 'Could not read any valid data from uploaded files'}), 400

    try:
        # --- Smart Column Engine ---
        # Normalize column names for searching
        
        # 1. Identify Identity Key (ID)
        id_patterns = ['student_id', 'id', 'student id', 'roll', 'uid', 'identity']
        
        # 2. Intelligent Merge Loop
        final_df = dataframes[0]
        
        for next_df in dataframes[1:]:
            # Find best merge key
            key = None
            for p in id_patterns:
                key_next = next((c for c in next_df.columns if p in c.lower()), None)
                key_final = next((c for c in final_df.columns if p in c.lower()), None)
                if key_next and key_final:
                    key = key_final
                    next_df.rename(columns={key_next: key}, inplace=True)
                    # Ensure same type for merging
                    final_df[key] = final_df[key].astype(str).str.strip()
                    next_df[key] = next_df[key].astype(str).str.strip()
                    break
            
            if key:
                # High-performance Outer Merge
                final_df = pd.merge(final_df, next_df, on=key, how='outer', suffixes=('', '_new'))
                
                # Smart Consolidation: Merge similar columns and resolve conflicts
                for col in list(final_df.columns):
                    if col.endswith('_new'):
                        base_col = col.replace('_new', '')
                        if base_col in final_df.columns:
                            # Prefer non-null values
                            final_df[base_col] = final_df[base_col].fillna(final_df[col])
                            final_df.drop(columns=[col], inplace=True)
                        else:
                            final_df.rename(columns={col: base_col}, inplace=True)
            else:
                # Fallback: Index-based concat if no key found (not recommended but safe)
                final_df = pd.concat([final_df, next_df], axis=1)

        # 3. Clean up and Standardize
        # Remove empty columns and hidden indices
        final_df = final_df.loc[:, ~final_df.columns.str.contains('^Unnamed')]
        final_df = final_df.drop(columns=[c for c in final_df.columns if 'index' in c.lower() and c != 'index'], errors='ignore')

        # 4. Global Column Deduplication (Fuzzy)
        standard_maps = {
            'Name': ['name', 'full name', 'student name', 'candidate'],
            'Marks': ['marks', 'score', 'total', 'points', 'result', 'internal'],
            'Attendance': ['attendance', 'presence', 'absent', 'percent'],
            'Assignment': ['assignment', 'project', 'lab', 'homework', 'task']
        }

        # Apply standardized mapping
        for target, patterns in standard_maps.items():
            matches = [c for c in final_df.columns if any(p in c.lower() for p in patterns) and c != target]
            if matches:
                primary = next((c for c in final_df.columns if c == target), matches[0])
                for other in matches:
                    if other != primary:
                        final_df[primary] = final_df[primary].fillna(final_df[other])
                        final_df.drop(columns=[other], inplace=True)
                final_df.rename(columns={primary: target}, inplace=True)

        # Ensure numeric values for key metrics
        for col in ['Marks', 'Attendance', 'Assignment']:
            if col in final_df.columns:
                final_df[col] = pd.to_numeric(final_df[col], errors='coerce').fillna(0)

        # Dynamic Analysis & Stat Generation
        stats = {
            'bar': {'labels': [], 'data': [], 'label': 'Metric'},
            'pie': {'labels': ['Pass', 'Fail'], 'data': [0, 0]},
            'line': {'labels': [], 'data': []}
        }

        # Case 1: Marks Analysis
        marks_col = next((c for c in final_df.columns if 'Marks' in c or 'Score' in c), None)
        if marks_col:
            final_df[marks_col] = pd.to_numeric(final_df[marks_col], errors='coerce').fillna(0)
            # Bar Chart: Top 5 Students
            name_col = next((c for c in final_df.columns if 'Name' in c), 'Student_ID')
            top_5 = final_df.nlargest(5, marks_col)
            stats['bar'] = {
                'labels': top_5[name_col].astype(str).tolist(),
                'data': top_5[marks_col].tolist(),
                'label': 'Student Marks'
            }
            # Pie Chart: Pass/Fail
            pass_count = int(len(final_df[final_df[marks_col] >= 50]))
            fail_count = int(len(final_df) - pass_count)
            stats['pie']['data'] = [pass_count, fail_count]

        # Case 2: Attendance Analysis
        attn_col = next((c for c in final_df.columns if 'Attendance' in c or 'Presence' in c), None)
        if attn_col:
            final_df[attn_col] = pd.to_numeric(final_df[attn_col], errors='coerce').fillna(0)
            if not stats['bar']['labels']: # If no marks, use attendance for bar chart
                top_5 = final_df.nlargest(5, attn_col)
                name_col = next((c for c in final_df.columns if 'Name' in c), 'Student_ID')
                stats['bar'] = {
                    'labels': top_5[name_col].astype(str).tolist(),
                    'data': top_5[attn_col].tolist(),
                    'label': 'Attendance %'
                }
            
        # Case 3: Assignment/Project Analysis
        asgn_col = next((c for c in final_df.columns if any(k in c.lower() for k in ['assignment', 'project', 'lab'])), None)
        if asgn_col:
            final_df[asgn_col] = pd.to_numeric(final_df[asgn_col], errors='coerce').fillna(0)
            if not stats['bar']['labels'] and not marks_col:
                top_5 = final_df.nlargest(5, asgn_col)
                name_col = next((c for c in final_df.columns if 'Name' in c), 'Student_ID')
                stats['bar'] = {
                    'labels': top_5[name_col].astype(str).tolist(),
                    'data': top_5[asgn_col].tolist(),
                    'label': 'Assignment Scores'
                }

        # --- Performance Calculation (Weighted) ---
        # Formula: 70% Marks + 10% Attendance + 20% Assignment (if available)
        if marks_col:
            m_weight = 0.7 if (attn_col or asgn_col) else 1.0
            a_weight = 0.1 if (marks_col and asgn_col) else (0.3 if marks_col and not asgn_col else 0.0)
            p_weight = 0.2 if (marks_col and attn_col) else (0.3 if marks_col and not attn_col else 0.0)
            
            # Simple weighted sum based on what's available
            final_df['Final_Score'] = (final_df[marks_col] * 0.7)
            if attn_col: final_df['Final_Score'] += (final_df[attn_col] * 0.1)
            else: final_df['Final_Score'] += (final_df[marks_col] * 0.1) # Redistribute if missing
            
            if asgn_col: final_df['Final_Score'] += (final_df[asgn_col] * 0.2)
            else: final_df['Final_Score'] += (final_df[marks_col] * 0.2) # Redistribute if missing
            
            final_df['Grade'] = final_df['Final_Score'].apply(lambda x: 'A' if x >= 90 else ('B' if x >= 75 else ('C' if x >= 50 else 'Fail')))
            final_df['Status'] = final_df['Final_Score'].apply(lambda x: 'Pass' if x >= 50 else 'Fail')

        # Case 4: Date/Trend Analysis
        date_col = next((c for c in final_df.columns if any(k in c.lower() for k in ['date', 'time', 'month', 'year', 'day'])), None)
        if date_col and (marks_col or attn_col):
            try:
                target_col = marks_col if marks_col else attn_col
                final_df[date_col] = pd.to_datetime(final_df[date_col], errors='coerce')
                trend_df = final_df.dropna(subset=[date_col])
                if not trend_df.empty:
                    trend = trend_df.groupby(trend_df[date_col].dt.date)[target_col].mean().reset_index()
                    stats['line'] = {
                        'labels': [str(d) for d in trend[date_col]],
                        'data': trend[target_col].tolist(),
                        'label': f'Average {target_col} Over Time'
                    }
            except Exception as e: print(f"Trend error: {e}")
        
        # Fallback Trend
        if not stats['line']['labels'] and (marks_col or attn_col):
            target_col = marks_col if marks_col else attn_col
            subset = final_df.sort_values(by=target_col, ascending=True).tail(20)
            name_col = next((c for c in final_df.columns if 'Name' in c), 'Student_ID')
            stats['line'] = {
                'labels': subset[name_col].astype(str).tolist(),
                'data': subset[target_col].tolist(),
                'label': f'{target_col} Distribution'
            }

        # --- Advanced Insight Engine ---
        insights = []
        if marks_col:
            avg_m = final_df[marks_col].mean()
            max_m = final_df[marks_col].max()
            top_stud = final_df.loc[final_df[marks_col].idxmax(), 'Name' if 'Name' in final_df.columns else id_col]
            
            insights.append(f"📊 Academic Excellence: {top_stud} leads with a score of {max_m:.1f}")
            insights.append(f"📈 System Average: Overall class performance is {avg_m:.2f}")
            
            pass_rate = (len(final_df[final_df[marks_col] >= 50]) / len(final_df)) * 100
            insights.append(f"✅ Success Metric: {pass_rate:.1f}% of students crossed the threshold")

            # Risk Detection
            at_risk = final_df[final_df[marks_col] < 40]
            if not at_risk.empty:
                insights.append(f"⚠️ Critical Alert: {len(at_risk)} students are currently below 40% (At-Risk)")

        if attn_col:
            avg_a = final_df[attn_col].mean()
            insights.append(f"🕒 Presence Audit: Average attendance stands at {avg_a:.1f}%")
            
            # Correlation Analysis (Marks vs Attendance)
            if marks_col:
                correlation = final_df[marks_col].corr(final_df[attn_col])
                if correlation > 0.6:
                    insights.append("💡 Discovery: Strong positive correlation found between attendance and marks")
                elif correlation < 0.2:
                    insights.append("🔍 Observation: Performance seems independent of attendance in this dataset")

        if asgn_col:
            avg_p = final_df[asgn_col].mean()
            low_asgn = final_df[final_df[asgn_col] < (avg_p * 0.5)]
            if not low_asgn.empty:
                insights.append(f"📝 Submission Check: {len(low_asgn)} students have outlier low assignment scores")

        # --- Flexible Column Detection ---
        name_col = next((c for c in final_df.columns if 'name' in c.lower()), 'Name')
        id_col = next((c for c in final_df.columns if 'id' in c.lower() and 'student' in c.lower()), 'Student_ID')
        marks_col = next((c for c in final_df.columns if any(k in c.lower() for k in ['marks', 'score'])), None)
        asgn_col = next((c for c in final_df.columns if any(k in c.lower() for k in ['assignment', 'project', 'lab'])), None)
        attn_col = next((c for c in final_df.columns if 'attendance' in c.lower()), None)

        # Standardize Column Order (Force this exact sequence)
        cols_priority = [name_col, id_col, asgn_col, marks_col, 'Grade', 'Final_Score', 'Status']
        available_cols = [c for c in cols_priority if c and c in final_df.columns]
        other_cols = [c for c in final_df.columns if c not in available_cols and c != '_id']
        # Strictly reorder
        final_df = final_df[available_cols + other_cols]
        print(f"Final Columns Order: {final_df.columns.tolist()}")

        # --- Achievement Generation ---
        achievements = []
        if not final_df.empty:
            if marks_col:
                top_scorer = final_df.loc[final_df[marks_col].idxmax()]
                achievements.append({
                    'title': 'Academic Gold Medalist',
                    'student': top_scorer[name_col],
                    'value': f"{top_scorer[marks_col]} Marks",
                    'icon': 'fa-trophy'
                })
            
            if attn_col:
                perfect_attn = final_df[final_df[attn_col] >= 95]
                if not perfect_attn.empty:
                    hero = perfect_attn.iloc[0]
                    achievements.append({
                        'title': 'Attendance Hero',
                        'student': hero[name_col],
                        'value': f"{hero[attn_col]}% Presence",
                        'icon': 'fa-medal'
                    })
            
            if asgn_col:
                top_asgn = final_df.loc[final_df[asgn_col].idxmax()]
                achievements.append({
                    'title': 'Project Champion',
                    'student': top_asgn[name_col],
                    'value': f"{top_asgn[asgn_col]} Score",
                    'icon': 'fa-star'
                })

        # Save to MongoDB & Response Data
        records = final_df.replace({np.nan: None}).to_dict('records')
        processed_collection.delete_many({})
        if records:
            processed_collection.insert_many(records)
            for record in records:
                if '_id' in record: record['_id'] = str(record['_id'])

        # Strict Column Filtering: Only show what was provided + calculated results
        cols_priority = [name_col, id_col, asgn_col, marks_col, attn_col, 'Grade', 'Final_Score', 'Status']
        # Filter out None and columns that don't exist in the dataframe
        final_cols = [c for c in cols_priority if c and c in final_df.columns]
        
        # Strictly reorder and filter
        final_df = final_df[final_cols]
        
        # Output Excel
        output_filename = 'Analyzed_Data_Report.xlsx'
        output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)
        final_df.to_excel(output_path, index=False)

        # Save to MongoDB & Response Data
        records = final_df.replace({np.nan: None}).to_dict('records')
        processed_collection.delete_many({})
        if records:
            processed_collection.insert_many(records)
            for record in records:
                if '_id' in record: record['_id'] = str(record['_id'])

        return jsonify({
            'message': 'Analysis Complete',
            'download_url': f'/download/{output_filename}',
            'data': records[:20],
            'stats': stats,
            'insights': insights,
            'achievements': achievements
        })


    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/history', methods=['GET'])
def get_history():
    try:
        records = list(processed_collection.find({}))
        for record in records:
            if '_id' in record: record['_id'] = str(record['_id'])
        return jsonify(records)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/download/<filename>')
def download_file(filename):
    return send_file(os.path.join(app.config['OUTPUT_FOLDER'], filename), as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True)
