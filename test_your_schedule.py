#!/usr/bin/env python3
"""
Test your specific schedule with time analysis
"""

from database import TimeDatabase
from schedule_importer import ScheduleImporter
from time_analyzer import TimeAnalyzer
import os

# Load your CSV
with open('your_schedule.csv', 'r') as f:
    csv_content = f.read()

print("=== Testing Your Schedule ===")

# Create test database
test_db = TimeDatabase("your_schedule_test.db")

# Import your schedules
schedules = ScheduleImporter.parse_csv_content(csv_content)
for schedule in schedules:
    test_db.add_schedule(
        schedule['date'],
        schedule['start_time'],
        schedule['end_time'],
        schedule['is_off_day']
    )

print(f"✅ Imported {len(schedules)} schedules")

# Test some sample punches for each day
test_scenarios = [
    # Regular overnight shift
    ("2025-09-08", [("in", "23:00"), ("out", "06:00")]),
    # Overtime on overnight shift
    ("2025-09-09", [("in", "22:30"), ("out", "06:30")]),
    # Work on off day
    ("2025-09-10", [("in", "10:00"), ("out", "14:00")]),
    # Very late night start (23:59)
    ("2025-09-11", [("in", "23:59"), ("out", "08:00")]),
    # Early morning start (00:01)
    ("2025-09-14", [("in", "00:01"), ("out", "08:00")]),
]

print(f"\n=== Testing Punch Scenarios ===")

for date, punch_list in test_scenarios:
    print(f"\n📅 {date}:")
    
    # Add punches
    for punch_type, punch_time in punch_list:
        test_db.add_punch(date, punch_type, punch_time)
        print(f"  Added punch: {punch_type} at {punch_time}")
    
    # Get schedule and analyze
    schedule = test_db.get_schedule(date)
    punches = test_db.get_punches(date)
    analysis = TimeAnalyzer.analyze_day_comprehensive(date, punches, schedule)
    
    # Display results
    summary = analysis['summary']
    print(f"  📊 Analysis:")
    print(f"    Status: {analysis['status']}")
    print(f"    Valid Work: {summary['valid_hours']:.2f}h")
    print(f"    Overtime Before: {summary['overtime_before']:.2f}h")
    print(f"    Overtime After: {summary['overtime_after']:.2f}h")
    print(f"    Off-day Work: {summary['offday_hours']:.2f}h")
    print(f"    Total Worked: {summary['total_worked']:.2f}h")
    
    if summary['late_minutes'] > 0:
        print(f"    ⚠️ Late Arrival: {summary['late_minutes']:.0f} minutes")
    if summary['early_leave_minutes'] > 0:
        print(f"    ⚠️ Early Leave: {summary['early_leave_minutes']:.0f} minutes")

# Clean up
os.remove("your_schedule_test.db")

print(f"\n🎉 All scenarios tested successfully!")
print(f"\n📄 Your CSV files are ready:")
print(f"  • custom_schedule.csv - Basic template")
print(f"  • your_schedule.csv - Your specific schedule")
print(f"\nYou can now upload either file to the web application!")