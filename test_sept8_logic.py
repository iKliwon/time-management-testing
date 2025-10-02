"""
Test script to verify the updated monthly report logic
with the user's specific Sept 8 example data.
"""

import sqlite3
from datetime import datetime, timedelta
import sys
import os

# Add the current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import TimeDatabase
from cross_day_analyzer import CrossDayTimeAnalyzer

def test_sept8_logic():
    """Test the monthly report logic with exact Sept 8 example from user"""
    
    print("Testing Sept 8 Monthly Report Logic")
    print("=" * 50)
    
    # Create fresh test database
    db = TimeDatabase('test_sept8.db')
    
    # Insert schedule for Sept 8 (overnight shift: 23:00-06:00)
    schedule = {
        'date': '2024-09-08',
        'start_time': '23:00',
        'end_time': '06:00',
        'is_overnight': True
    }
    
    db.add_schedule(
        schedule['date'], 
        schedule['start_time'], 
        schedule['end_time'], 
        False  # is_off_day parameter
    )
    
    print(f"✅ Schedule: {schedule['date']} {schedule['start_time']}-{schedule['end_time']} (overnight)")
    
    # Insert exact punches from user's example
    punches = [
        ('2024-09-08', 'in', '16:17'),
        ('2024-09-08', 'out', '16:18'),
        ('2024-09-08', 'in', '19:31'),
        ('2024-09-09', 'out', '07:01')  # Next day
    ]
    
    for date, punch_type, time in punches:
        db.add_punch(date, punch_type, time)
        print(f"✅ Punch: {date} {punch_type} {time}")
    
    # Run analysis
    print("\n🔍 Running cross-day analysis...")
    analysis = CrossDayTimeAnalyzer.analyze_cross_day_shift('2024-09-08', db, schedule)
    
    print("\n📊 Analysis Results:")
    if analysis.get('intervals'):
        for interval in analysis['intervals']:
            print(f"  {interval['type']}: {interval['in_time']} - {interval['out_time']} ({interval.get('duration', 'N/A')})")
    
    # Test the extract function from app.py
    def extract_detailed_punch_data(date_str, db, analysis, schedule):
        """Extract detailed punch and overtime information for monthly report"""
        result = {
            'schedule_start': schedule.get('start_time', '') if schedule and not schedule.get('is_off_day') else '',
            'schedule_end': schedule.get('end_time', '') if schedule and not schedule.get('is_off_day') else '',
            'actual_start': '',
            'actual_end': '',
            'overtime_periods': []
        }
        
        # Extract overtime periods from analysis intervals
        overtime_periods = []
        valid_work_start = ''
        valid_work_end = ''
        
        for interval in analysis.get('intervals', []):
            if interval['type'] == 'valid_work':
                # This is the actual work period that overlaps with schedule
                valid_work_start = interval['in_time']
                valid_work_end = interval['out_time']
            elif interval['type'] in ['overtime_before', 'overtime_after']:
                overtime_periods.append({
                    'start': interval['in_time'],
                    'end': interval['out_time'],
                    'type': interval['type'],
                    'duration': interval['duration']
                })
        
        # For actual work times, we want the continuous work period that encompasses the schedule
        # Find the valid_work period first, then extend it with adjacent overtime periods
        if valid_work_start and valid_work_end:
            result['actual_start'] = valid_work_start
            result['actual_end'] = valid_work_end
            
            # Extend the period with adjacent overtime periods
            for interval in analysis.get('intervals', []):
                if interval['type'] == 'overtime_before':
                    # Check if this overtime period is adjacent to the valid work period
                    if interval['out_time'] == valid_work_start:
                        result['actual_start'] = interval['in_time']
                elif interval['type'] == 'overtime_after':
                    # Check if this overtime period is adjacent to the valid work period
                    if interval['in_time'] == valid_work_end:
                        result['actual_end'] = interval['out_time']
        
        # Sort overtime periods by start time
        overtime_periods.sort(key=lambda x: x['start'])
        result['overtime_periods'] = overtime_periods
        
        return result
    
    # Extract punch data using updated logic
    punch_data = extract_detailed_punch_data('2024-09-08', db, analysis, schedule)
    
    print("\n📋 Monthly Report Data:")
    print(f"  Schedule: {punch_data['schedule_start']} - {punch_data['schedule_end']}")
    print(f"  Actual Work: {punch_data['actual_start']} - {punch_data['actual_end']}")
    print(f"  Overtime Periods: {len(punch_data['overtime_periods'])}")
    
    for i, ot in enumerate(punch_data['overtime_periods'], 1):
        print(f"    OT{i}: {ot['start']} - {ot['end']} ({ot['type']})")
    
    # Verification
    print("\n🎯 Expected vs Actual:")
    print(f"  Expected Actual Start: 19:31")
    print(f"  Got Actual Start:      {punch_data['actual_start']}")
    print(f"  Expected Actual End:   07:01")
    print(f"  Got Actual End:        {punch_data['actual_end']}")
    
    # Final check (accounting for date prefixes in the output)
    actual_start_time = punch_data['actual_start'].split(' ')[-1] if punch_data['actual_start'] else ''
    actual_end_time = punch_data['actual_end'].split(' ')[-1] if punch_data['actual_end'] else ''
    
    if actual_start_time == '19:31' and actual_end_time == '07:01':
        print("\n✅ SUCCESS: Monthly report shows correct actual work period!")
        print("   The continuous work period 19:31-07:01 that encompasses the scheduled shift")
        print("   is correctly identified, excluding the separate 16:17-16:18 period.")
    else:
        print("\n❌ NEEDS FIXING: Monthly report logic issue detected.")
        print("   Should show 19:31-07:01 as the actual work period.")

if __name__ == "__main__":
    test_sept8_logic()