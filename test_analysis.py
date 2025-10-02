"""
Test the create_analysis_structure function without Flask
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import TimeDatabase
from punch_processor import PunchProcessor

def create_analysis_structure(daily_summary, intervals, schedule, date):
    """Create analysis structure for template compatibility"""
    analysis = {
        'status': 'WORK_DAY' if schedule and not schedule.get('is_off') else 'OFF_DAY',
        'date': date,
        'intervals': [],
        'summary': {
            'total_work_hours': daily_summary.get('total_worked', 0) if daily_summary else 0,
            'valid_hours': daily_summary.get('valid_hours', 0) if daily_summary else 0,
            'overtime_hours': (daily_summary.get('overtime_before', 0) + 
                             daily_summary.get('overtime_after', 0)) if daily_summary else 0,
            'offday_hours': daily_summary.get('offday_hours', 0) if daily_summary else 0,
            'actual_clock_in': daily_summary.get('actual_clock_in') if daily_summary else None,
            'actual_clock_out': daily_summary.get('actual_clock_out') if daily_summary else None,
            'late_minutes': daily_summary.get('late_minutes', 0) if daily_summary else 0,
            'early_leave_minutes': daily_summary.get('early_leave_minutes', 0) if daily_summary else 0
        }
    }
    
    # Convert intervals to analysis format
    for in_time, out_time, interval_type, duration, belongs_to in intervals:
        analysis['intervals'].append({
            'start_time': in_time,
            'end_time': out_time,
            'duration': duration,
            'type': interval_type,
            'belongs_to': belongs_to
        })
    
    # Add schedule info
    if schedule:
        analysis['schedule'] = {
            'start_time': schedule.get('start_time'),
            'end_time': schedule.get('end_time'),
            'is_off': schedule.get('is_off', False)
        }
    
    return analysis

def test_analysis_structure():
    """Test the analysis structure creation"""
    
    print("Testing Analysis Structure Creation")
    print("=" * 50)
    
    # Create test database
    db = TimeDatabase('test_analysis.db')
    processor = PunchProcessor(db)
    
    # Set up test scenario
    db.add_schedule('2025-09-09', '23:00', '06:00', False)  # Overnight shift
    
    print("✅ Setup schedule: 23:00-06:00 overnight shift")
    
    # Process punches
    processor.process_punch_event('2025-09-09', 'in', '23:00')
    processor.process_punch_event('2025-09-10', 'out', '09:00')
    
    print("✅ Processed punches: IN 23:00, OUT 09:00")
    
    # Get data for analysis structure
    daily_summary = db.get_daily_summary('2025-09-09')
    punch_intervals = db.get_punch_intervals('2025-09-09')
    schedule = db.get_schedule('2025-09-09')
    
    # Filter intervals for this date
    display_intervals = [
        (in_time, out_time, interval_type, duration, belongs_to)
        for in_time, out_time, interval_type, duration, belongs_to in punch_intervals
        if belongs_to == '2025-09-09'
    ]
    
    print(f"\n📊 Raw Data:")
    print(f"   Daily Summary: {daily_summary}")
    print(f"   Display Intervals: {display_intervals}")
    print(f"   Schedule: {schedule}")
    
    # Create analysis structure
    analysis = create_analysis_structure(daily_summary, display_intervals, schedule, '2025-09-09')
    
    print(f"\n🎯 Analysis Structure:")
    print(f"   Status: {analysis['status']}")
    print(f"   Summary: {analysis['summary']}")
    print(f"   Intervals: {analysis['intervals']}")
    print(f"   Schedule: {analysis.get('schedule', 'None')}")
    
    # Verify key requirements
    print(f"\n✅ Verification:")
    
    # Check actual clock times
    if (analysis['summary']['actual_clock_in'] == '23:00' and 
        analysis['summary']['actual_clock_out'] == '09:00'):
        print("   ✅ Correct actual clock in/out times (23:00-09:00)")
    else:
        print("   ❌ Wrong actual clock times")
    
    # Check work hours calculation
    if analysis['summary']['total_work_hours'] == 10.0:
        print("   ✅ Correct total work hours (10.0)")
    else:
        print(f"   ❌ Wrong total work hours: {analysis['summary']['total_work_hours']}")
    
    # Check valid vs overtime breakdown
    if (analysis['summary']['valid_hours'] == 7.0 and 
        analysis['summary']['overtime_hours'] == 3.0):
        print("   ✅ Correct valid (7.0) and overtime (3.0) breakdown")
    else:
        print(f"   ❌ Wrong breakdown - valid: {analysis['summary']['valid_hours']}, OT: {analysis['summary']['overtime_hours']}")
    
    # Check interval count and types
    if len(analysis['intervals']) == 2:
        types = [i['type'] for i in analysis['intervals']]
        if 'valid_work' in types and 'overtime_after' in types:
            print("   ✅ Correct interval types (valid_work, overtime_after)")
        else:
            print(f"   ❌ Wrong interval types: {types}")
    else:
        print(f"   ❌ Wrong interval count: {len(analysis['intervals'])}")
    
    # Cleanup
    os.remove('test_analysis.db')
    print("\n🎯 Template compatibility test completed!")

if __name__ == "__main__":
    test_analysis_structure()