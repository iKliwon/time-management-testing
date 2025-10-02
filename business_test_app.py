"""
Business Analysis Web Interface
Test the system through a web interface before making changes
"""

from flask import Flask, render_template, request, jsonify, redirect, url_for
from database import TimeDatabase
from punch_processor import PunchProcessor
import os

app = Flask(__name__)

# Use a test database for business analysis
TEST_DB = 'business_test.db'

@app.route('/business_test')
def business_test():
    """Business testing interface"""
    return render_template('business_test.html')

@app.route('/test_scenario', methods=['POST'])
def test_scenario():
    """Test a specific scenario and return results"""
    data = request.get_json()
    scenario_name = data.get('scenario_name', 'Test Scenario')
    punches = data.get('punches', [])
    schedule_start = data.get('schedule_start', '08:00')
    schedule_end = data.get('schedule_end', '17:00')
    
    # Create fresh test database
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)
    
    db = TimeDatabase(TEST_DB)
    processor = PunchProcessor(db)
    
    # Setup schedule
    date = '2025-10-02'
    db.add_schedule(date, schedule_start, schedule_end, False)
    
    # Process punches
    processing_log = []
    for punch in punches:
        punch_type = punch['type']
        punch_time = punch['time']
        try:
            # Capture console output for analysis
            import io
            import sys
            old_stdout = sys.stdout
            sys.stdout = captured_output = io.StringIO()
            
            processor.process_punch_event(date, punch_type, punch_time)
            
            output = captured_output.getvalue()
            sys.stdout = old_stdout
            
            processing_log.append({
                'punch': f"{punch_type.upper()} {punch_time}",
                'output': output.strip()
            })
            
        except Exception as e:
            processing_log.append({
                'punch': f"{punch_type.upper()} {punch_time}",
                'output': f"Error: {str(e)}"
            })
    
    # Get results
    intervals = db.get_punch_intervals(date)
    summary = db.get_daily_summary(date)
    
    # Format results for web display
    result = {
        'scenario_name': scenario_name,
        'processing_log': processing_log,
        'intervals': [
            {
                'start': in_time,
                'end': out_time,
                'type': interval_type,
                'duration': round(duration, 2),
                'belongs_to': belongs_to
            }
            for in_time, out_time, interval_type, duration, belongs_to in intervals
        ],
        'summary': {
            'clock_in': summary.get('actual_clock_in') if summary else None,
            'clock_out': summary.get('actual_clock_out') if summary else None,
            'total_hours': round(summary.get('total_worked', 0), 2) if summary else 0,
            'valid_hours': round(summary.get('valid_hours', 0), 2) if summary else 0,
            'overtime_hours': round(summary.get('overtime_before', 0) + summary.get('overtime_after', 0), 2) if summary else 0
        }
    }
    
    return jsonify(result)

@app.route('/preset_scenarios')
def preset_scenarios():
    """Get predefined test scenarios"""
    scenarios = [
        {
            'name': 'Forgetful Employee',
            'description': 'Employee punches multiple times unsure if they clocked in',
            'punches': [
                {'type': 'in', 'time': '08:00'},
                {'type': 'in', 'time': '08:01'}, 
                {'type': 'in', 'time': '08:02'},
                {'type': 'out', 'time': '17:05'},
                {'type': 'out', 'time': '17:05'}
            ],
            'expected': 'Should use 08:00-17:05, ignore duplicates'
        },
        {
            'name': 'Long Lunch Break', 
            'description': 'Employee takes extended lunch, forgets to clock out before',
            'punches': [
                {'type': 'in', 'time': '08:00'},
                {'type': 'in', 'time': '13:30'},
                {'type': 'out', 'time': '17:00'}
            ],
            'expected': 'Should auto-pair and flag: 08:00-13:29 + 13:30-17:00'
        },
        {
            'name': 'Multiple Meetings',
            'description': 'Busy day with several meetings requiring clock outs',
            'punches': [
                {'type': 'in', 'time': '08:00'},
                {'type': 'in', 'time': '10:30'},
                {'type': 'in', 'time': '14:00'}, 
                {'type': 'out', 'time': '18:00'}
            ],
            'expected': 'Multiple auto-pairs with large gap flags'
        },
        {
            'name': 'Card Reader Issues',
            'description': 'Card reader requires multiple swipes',
            'punches': [
                {'type': 'in', 'time': '09:15'},
                {'type': 'in', 'time': '09:16'},
                {'type': 'out', 'time': '18:30'}
            ],
            'expected': 'Should use first successful punch: 09:15-18:30'
        },
        {
            'name': 'Quick Break',
            'description': 'Employee takes short break, clocks back in',
            'punches': [
                {'type': 'in', 'time': '08:00'},
                {'type': 'in', 'time': '08:15'},
                {'type': 'out', 'time': '17:00'}
            ],
            'expected': 'Auto-pair: 08:00-08:14 + 08:15-17:00'
        }
    ]
    
    return jsonify(scenarios)

if __name__ == '__main__':
    app.run(debug=True, port=5001)  # Use different port for testing