from flask import Flask, request, render_template, redirect, url_for, flash, jsonify, make_response
from datetime import datetime, timedelta
from database import TimeDatabase
from cross_day_analyzer import CrossDayTimeAnalyzer
from schedule_importer import ScheduleImporter

# --- Helper Functions ---
def format_schedule(schedule):
    """Format schedule for display"""
    if not schedule or schedule.get('is_off_day'):
        return "OFF"
    
    start = schedule['start_time']
    end = schedule['end_time']
    overnight = " (Overnight)" if schedule.get('is_overnight') else ""
    return f"{start} - {end}{overnight}"

def format_duration(hours):
    """Format duration in hours to hours:minutes"""
    if hours == 0:
        return "0:00"
    
    hours_int = int(hours)
    minutes = int((hours - hours_int) * 60)
    return f"{hours_int}:{minutes:02d}"

def extract_detailed_punch_data(date_str, db, schedule):
    """Extract detailed punch and overtime information for monthly report using new data structure"""
    
    # Get daily summary (pre-calculated actual times)
    daily_summary = db.get_daily_summary(date_str)
    
    # Get punch intervals that belong to this date
    punch_intervals = db.get_punch_intervals(date_str)
    
    result = {
        'schedule_start': schedule.get('start_time', '') if schedule and not schedule.get('is_off_day') else '',
        'schedule_end': schedule.get('end_time', '') if schedule and not schedule.get('is_off_day') else '',
        'actual_start': '',
        'actual_end': '',
        'overtime_periods': []
    }
    
    # Use pre-calculated actual times from daily summary
    if daily_summary:
        result['actual_start'] = daily_summary.get('actual_clock_in', '')
        result['actual_end'] = daily_summary.get('actual_clock_out', '')
    
    # Extract overtime periods from intervals that belong to this date
    overtime_periods = []
    for in_time, out_time, interval_type, duration, belongs_to in punch_intervals:
        if belongs_to == date_str and interval_type in ['overtime_before', 'overtime_after']:
            overtime_periods.append({
                'start': in_time,
                'end': out_time,
                'type': interval_type,
                'duration': duration
            })
    
    # Sort overtime periods by start time
    overtime_periods.sort(key=lambda x: x['start'])
    result['overtime_periods'] = overtime_periods
    
    return result


# --- Database ---late, request, redirect, url_for, flash, jsonify, make_response
from database import TimeDatabase
from schedule_importer import ScheduleImporter
from time_analyzer import TimeAnalyzer
from cross_day_analyzer import CrossDayTimeAnalyzer
from punch_processor import PunchProcessor
from datetime import datetime, timedelta
import json

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'  # Change this in production

# Initialize database and punch processor
db = TimeDatabase()
punch_processor = PunchProcessor(db)

# --- Helper Functions ---
def format_schedule(schedule):
    """Format schedule for display"""
    if not schedule or schedule.get('is_off_day'):
        return "OFF"
    
    start = schedule['start_time']
    end = schedule['end_time']
    overnight = " (Overnight)" if schedule.get('is_overnight') else ""
    return f"{start} - {end}{overnight}"

def format_duration(hours):
    """Format duration in hours to hours:minutes"""
    if hours == 0:
        return "0:00"
    
    hours_int = int(hours)
    minutes = int((hours - hours_int) * 60)
    return f"{hours_int}:{minutes:02d}"

def filter_punches_for_daily_report(current_date, raw_punches, db):
    """
    Filter punches for daily report to exclude punches that belong to previous day's overnight shift
    
    Args:
        current_date: Date being reported on
        raw_punches: Raw punches from database for current_date
        db: Database instance
    
    Returns:
        Filtered list of punches that actually belong to current_date's shift
    """
    # Check if there's a previous day overnight shift
    current_date_obj = datetime.strptime(current_date, "%Y-%m-%d")
    prev_date_obj = current_date_obj - timedelta(days=1)
    prev_date_str = prev_date_obj.strftime("%Y-%m-%d")
    
    prev_schedule = db.get_schedule(prev_date_str)
    
    # If no previous overnight shift, return all punches
    if not prev_schedule or not prev_schedule.get('is_overnight'):
        return raw_punches
    
    # Get current day's schedule
    current_schedule = db.get_schedule(current_date)
    
    # If current day is also an overnight shift starting today, return all punches
    if current_schedule and current_schedule.get('is_overnight'):
        return raw_punches
    
    # If current day is OFF or regular day shift, we need to filter out punches 
    # that might belong to previous overnight shift
    
    # For OFF days, use special logic to filter OUT punches that complete previous overnight shift
    if current_schedule and current_schedule.get('is_off_day'):
        # For OFF days, any OUT punch within reasonable time after previous shift end
        # should be considered as completing the previous overnight shift
        prev_end_time = prev_schedule.get('end_time')  # e.g., '06:00'
        
        if prev_end_time:
            # Parse previous shift end time on current date
            prev_shift_end = datetime.strptime(f"{current_date} {prev_end_time}", "%Y-%m-%d %H:%M")
            
            # Filter out OUT punches that are likely completing previous overnight shift
            filtered_punches = []
            for punch_type, punch_time in raw_punches:
                if punch_type == 'out':
                    punch_dt = datetime.strptime(f"{current_date} {punch_time}", "%Y-%m-%d %H:%M")
                    # If OUT punch is within 8 hours after scheduled end of previous shift, filter it out
                    time_after_prev_end = (punch_dt - prev_shift_end).total_seconds() / 3600
                    if 0 <= time_after_prev_end <= 8:  # Within 8 hours after previous shift should have ended
                        continue  # Skip this punch (belongs to previous overnight shift)
                filtered_punches.append((punch_type, punch_time))
            
            return filtered_punches
    
    # For non-OFF days, apply the consecutive shift rule logic
    _, overtime_for_previous = CrossDayTimeAnalyzer._apply_consecutive_shift_rule(
        current_date, db, raw_punches, current_schedule
    )
    
    # Remove punches that were moved to previous shift
    filtered_punches = []
    overtime_punch_times = set()
    
    # Collect punch times that belong to previous shift
    for ot_interval in overtime_for_previous:
        overtime_punch_times.add(ot_interval['in_time'])
        overtime_punch_times.add(ot_interval['out_time'])
    
    # Filter out punches that belong to previous shift
    for punch_type, punch_time in raw_punches:
        if punch_time not in overtime_punch_times:
            filtered_punches.append((punch_type, punch_time))
    
    return filtered_punches

def create_analysis_structure(daily_summary, display_intervals, schedule, date):
    """Create backward-compatible analysis structure for template"""
    
    # Determine status
    if daily_summary and daily_summary.get('total_worked', 0) > 0:
        if schedule and not schedule.get('is_off_day'):
            status = 'WORK_DAY'
        else:
            status = 'OFF_DAY_WORK'
    else:
        status = 'NO_WORK'
    
    # Determine schedule type
    if schedule and schedule.get('is_overnight'):
        schedule_type = 'OVERNIGHT'
    elif schedule and schedule.get('is_off_day'):
        schedule_type = 'OFF'
    else:
        schedule_type = 'REGULAR'
    
    # Convert intervals to analysis format
    intervals = []
    for in_time, out_time, interval_type, duration, belongs_to in display_intervals:
        intervals.append({
            'type': interval_type,
            'in_time': in_time,
            'out_time': out_time,
            'duration': duration,
            'description': {
                'valid_work': 'Valid work time',
                'overtime_before': 'Overtime before shift',
                'overtime_after': 'Overtime after shift',
                'offday_work': 'Work on off day'
            }.get(interval_type, interval_type)
        })
    
    # Create summary from daily_summary
    summary = {
        'valid_hours': daily_summary.get('valid_hours', 0) if daily_summary else 0,
        'overtime_before': daily_summary.get('overtime_before', 0) if daily_summary else 0,
        'overtime_after': daily_summary.get('overtime_after', 0) if daily_summary else 0,
        'offday_hours': daily_summary.get('offday_hours', 0) if daily_summary else 0,
        'late_minutes': daily_summary.get('late_minutes', 0) if daily_summary else 0,
        'early_leave_minutes': daily_summary.get('early_leave_minutes', 0) if daily_summary else 0,
        'gaps_minutes': 0,  # Not tracked in new system
        'total_worked': daily_summary.get('total_worked', 0) if daily_summary else 0
    }
    
    return {
        'status': status,
        'schedule_type': schedule_type,
        'shift_dates': [date],  # For overnight shifts, we'd need to add next day
        'intervals': intervals,
        'summary': summary
    }


# --- Health Check Routes for OpenShift ---
@app.route("/health")
def health_check():
    """Health check endpoint for OpenShift liveness probe"""
    try:
        # Simple database connectivity check
        db.get_all_schedules()
        return jsonify({"status": "healthy", "timestamp": datetime.now().isoformat()}), 200
    except Exception as e:
        return jsonify({"status": "unhealthy", "error": str(e), "timestamp": datetime.now().isoformat()}), 503

@app.route("/ready")
def readiness_check():
    """Readiness check endpoint for OpenShift readiness probe"""
    try:
        # More comprehensive check
        db.get_all_schedules()
        db.get_all_punches()
        return jsonify({"status": "ready", "timestamp": datetime.now().isoformat()}), 200
    except Exception as e:
        return jsonify({"status": "not_ready", "error": str(e), "timestamp": datetime.now().isoformat()}), 503

# --- Routes ---
@app.route("/")
def index():
    schedules = db.get_all_schedules()
    punches = db.get_all_punches()
    
    # Format schedules for display
    formatted_schedules = {}
    for date, schedule in schedules.items():
        formatted_schedules[date] = format_schedule(schedule)
    
    return render_template("index.html", 
                         schedules=formatted_schedules, 
                         punches=punches,
                         raw_schedules=schedules)

@app.route("/add_punch", methods=["POST"])
def add_punch():
    date = request.form["date"]
    punch_type = request.form["etype"]
    punch_time = request.form["time"]

    # Add punch to database (for raw storage)
    db.add_punch(date, punch_type, punch_time)
    
    # Process punch event using new flowchart logic
    punch_processor.process_punch_event(date, punch_type, punch_time)
    
    flash(f"Punch added successfully! Analysis updated.", "success")
    return redirect(url_for("index"))

@app.route("/report/<date>")
def report(date):
    schedule = db.get_schedule(date)
    
    # Get processed data from new tables
    daily_summary = db.get_daily_summary(date)
    punch_intervals = db.get_punch_intervals(date)
    
    # Filter intervals to only show those that belong to this date
    display_intervals = [
        (in_time, out_time, interval_type, duration, belongs_to)
        for in_time, out_time, interval_type, duration, belongs_to in punch_intervals
        if belongs_to == date
    ]
    
    # Create backward-compatible analysis structure for template
    analysis = create_analysis_structure(daily_summary, display_intervals, schedule, date)
    
    # Calculate navigation dates
    date_obj = datetime.strptime(date, "%Y-%m-%d")
    prev_date = (date_obj - timedelta(days=1)).strftime("%Y-%m-%d")
    next_date = (date_obj + timedelta(days=1)).strftime("%Y-%m-%d")
    
    return render_template("report.html", 
                         date=date, 
                         analysis=analysis,
                         daily_summary=daily_summary,
                         punch_intervals=display_intervals,
                         schedule=schedule,
                         schedule_formatted=format_schedule(schedule),
                         raw_punches=[], # Empty for new system
                         prev_date=prev_date,
                         next_date=next_date)

@app.route("/upload_schedule", methods=["GET", "POST"])
def upload_schedule():
    if request.method == "POST":
        if 'csv_file' not in request.files:
            flash("No file selected", "error")
            return redirect(url_for("upload_schedule"))
        
        file = request.files['csv_file']
        if file.filename == '':
            flash("No file selected", "error")
            return redirect(url_for("upload_schedule"))
        
        if file:
            try:
                csv_content = file.read().decode('utf-8')
                schedules = ScheduleImporter.parse_csv_content(csv_content)
                
                # Import schedules to database
                imported_count = 0
                for schedule in schedules:
                    db.add_schedule(
                        schedule['date'],
                        schedule['start_time'],
                        schedule['end_time'],
                        schedule['is_off_day']
                    )
                    imported_count += 1
                
                flash(f"Successfully imported {imported_count} schedules", "success")
                return redirect(url_for("index"))
                
            except Exception as e:
                flash(f"Error importing CSV: {str(e)}", "error")
                return redirect(url_for("upload_schedule"))
    
    # Generate sample CSV for download
    sample_csv = ScheduleImporter.generate_sample_csv()
    
    return render_template("upload_schedule.html", sample_csv=sample_csv)

@app.route("/download_sample_csv")
def download_sample_csv():
    csv_content = ScheduleImporter.generate_sample_csv()
    
    response = make_response(csv_content)
    response.headers["Content-Disposition"] = "attachment; filename=sample_schedule.csv"
    response.headers["Content-Type"] = "text/csv"
    
    return response

@app.route("/monthly_report")
def monthly_report():
    # Get current month or requested month
    month = request.args.get('month', datetime.now().strftime('%Y-%m'))
    
    try:
        year, month_num = map(int, month.split('-'))
        start_date = datetime(year, month_num, 1)
        
        # Calculate end of month
        if month_num == 12:
            end_date = datetime(year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = datetime(year, month_num + 1, 1) - timedelta(days=1)
        
    except ValueError:
        flash("Invalid month format", "error")
        return redirect(url_for("index"))
    
    # Generate month options for dropdown - FIXED VERSION
    month_options = []
    current_year = datetime.now().year
    current_month = datetime.now().month
    
    # Generate 6 months back and 6 months forward
    for i in range(-6, 7):
        # Calculate target month and year
        target_month = current_month + i
        target_year = current_year
        
        # Handle year overflow/underflow
        while target_month > 12:
            target_month -= 12
            target_year += 1
        while target_month < 1:
            target_month += 12
            target_year -= 1
        
        option_date = datetime(target_year, target_month, 1)
        month_value = option_date.strftime('%Y-%m')
        
        month_options.append({
            'value': month_value,
            'label': option_date.strftime('%B %Y'),
            'selected': month_value == month
        })
    
    # Collect data for the month
    monthly_data = []
    totals = {
        'valid_hours': 0,
        'overtime_before': 0,
        'overtime_after': 0,
        'offday_hours': 0,
        'late_days': 0,
        'early_leave_days': 0,
        'total_worked': 0
    }
    
    current_date = start_date
    while current_date <= end_date:
        date_str = current_date.strftime('%Y-%m-%d')
        
        schedule = db.get_schedule(date_str)
        analysis = CrossDayTimeAnalyzer.analyze_cross_day_shift(date_str, db, schedule)
        
        # Get punch count for display
        punches_day1 = db.get_punches(date_str)
        punch_count = len(punches_day1)
        
        # For overnight shifts, also count next day punches
        if schedule and schedule.get('is_overnight'):
            next_date_obj = datetime.strptime(date_str, "%Y-%m-%d") + timedelta(days=1)
            next_date_str = next_date_obj.strftime("%Y-%m-%d")
            punches_day2 = db.get_punches(next_date_str)
            punch_count += len(punches_day2)
        
        # Extract detailed punch data
        punch_details = extract_detailed_punch_data(date_str, db, schedule)
        
        daily_data = {
            'date': date_str,
            'weekday': current_date.strftime('%A'),
            'schedule': format_schedule(schedule),
            'punch_count': punch_count,
            'analysis': analysis,
            'punch_details': punch_details
        }
        
        monthly_data.append(daily_data)
        
        # Add to totals
        summary = analysis['summary']
        totals['valid_hours'] += summary['valid_hours']
        totals['overtime_before'] += summary['overtime_before']
        totals['overtime_after'] += summary['overtime_after']
        totals['offday_hours'] += summary['offday_hours']
        totals['total_worked'] += summary['total_worked']
        
        if summary['late_minutes'] > 0:
            totals['late_days'] += 1
        if summary['early_leave_minutes'] > 0:
            totals['early_leave_days'] += 1
        
        current_date += timedelta(days=1)
    
    return render_template("monthly_report.html", 
                         month=month,
                         month_display=start_date.strftime('%B %Y'),
                         monthly_data=monthly_data,
                         totals=totals,
                         month_options=month_options,
                         format_duration=format_duration)

@app.route("/clear_data", methods=["POST"])
def clear_data():
    """Clear all data (for testing)"""
    db.clear_all_data()
    flash("All data cleared successfully", "success")
    return redirect(url_for("index"))

@app.route("/api/analysis/<date>")
def api_analysis(date):
    """API endpoint for real-time analysis"""
    punches = db.get_punches(date)
    schedule = db.get_schedule(date)
    analysis = TimeAnalyzer.analyze_day_comprehensive(date, punches, schedule)
    
    return jsonify(analysis)

@app.route("/punch_detail/<date>")
def punch_detail(date):
    """Detailed punch management page"""
    punches = db.get_punches(date)
    
    # Calculate navigation dates
    date_obj = datetime.strptime(date, "%Y-%m-%d")
    prev_date = (date_obj - timedelta(days=1)).strftime("%Y-%m-%d")
    next_date = (date_obj + timedelta(days=1)).strftime("%Y-%m-%d")
    
    return render_template("punch_detail.html",
                         date=date,
                         punches=punches,
                         prev_date=prev_date,
                         next_date=next_date)

@app.route("/delete_punch/<date>/<punch_type>/<punch_time>")
def delete_punch(date, punch_type, punch_time):
    """Delete a specific punch record"""
    try:
        # Delete the punch from database
        db.delete_punch(date, punch_type, punch_time)
        
        # Recalculate analysis for the affected date
        schedule = db.get_schedule(date)
        analysis = CrossDayTimeAnalyzer.analyze_cross_day_shift(date, db, schedule)
        db.update_analysis_result(date, analysis['summary'])
        
        # If it's an overnight shift, also update the next day
        if schedule and schedule.get('is_overnight'):
            next_date_obj = datetime.strptime(date, "%Y-%m-%d") + timedelta(days=1)
            next_date = next_date_obj.strftime("%Y-%m-%d")
            next_schedule = db.get_schedule(next_date)
            
            if not (next_schedule and next_schedule.get('is_overnight')):
                next_analysis = CrossDayTimeAnalyzer.analyze_cross_day_shift(next_date, db, next_schedule)
                db.update_analysis_result(next_date, next_analysis['summary'])
        
        flash(f"Punch deleted successfully! ({punch_type.upper()} at {punch_time})", "success")
        
    except Exception as e:
        flash(f"Error deleting punch: {str(e)}", "error")
    
    return redirect(url_for("punch_detail", date=date))


# --- Run ---
if __name__ == "__main__":
    import os
    # OpenShift compatibility: Use environment variables for host and port
    host = os.getenv('FLASK_RUN_HOST', '0.0.0.0')
    port = int(os.getenv('FLASK_RUN_PORT', os.getenv('PORT', 8080)))
    debug = os.getenv('FLASK_DEBUG', 'False').lower() in ['true', '1', 'on']
    
    print(f"Starting Flask app on {host}:{port} (debug={debug})")
    app.run(debug=debug, host=host, port=port)
