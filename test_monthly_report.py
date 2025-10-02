#!/usr/bin/env python3
"""
Test the monthly report functionality
"""

from database import TimeDatabase
from schedule_importer import ScheduleImporter
import os

print("=== Testing Monthly Report Functionality ===")

# Create test database
db = TimeDatabase("monthly_report_test.db")

# Load your September schedule
with open('your_schedule.csv', 'r') as f:
    csv_content = f.read()

# Import schedules
schedules = ScheduleImporter.parse_csv_content(csv_content)
for schedule in schedules:
    db.add_schedule(
        schedule['date'],
        schedule['start_time'],
        schedule['end_time'],
        schedule['is_off_day']
    )

print(f"✅ Imported {len(schedules)} schedules for September")

# Add some sample punches
sample_punches = [
    ("2025-09-08", [("in", "23:00"), ("out", "06:00")]),
    ("2025-09-09", [("in", "22:30"), ("out", "06:30")]),
    ("2025-09-10", [("in", "10:00"), ("out", "14:00")]),  # Off day work
    ("2025-09-11", [("in", "23:59"), ("out", "08:00")]),
    ("2025-09-14", [("in", "00:01"), ("out", "08:00")]),
]

for date, punch_list in sample_punches:
    for punch_type, punch_time in punch_list:
        db.add_punch(date, punch_type, punch_time)

print(f"✅ Added sample punches for {len(sample_punches)} days")

# Test getting all schedules
all_schedules = db.get_all_schedules()
print(f"✅ Database contains {len(all_schedules)} schedules")

# Test getting all punches
all_punches = db.get_all_punches()
print(f"✅ Database contains punches for {len(all_punches)} days")

print(f"\n📊 Schedule Summary:")
for date, schedule in sorted(all_schedules.items()):
    if schedule['is_off_day']:
        print(f"  {date}: OFF")
    else:
        overnight = " (Overnight)" if schedule.get('is_overnight') else ""
        print(f"  {date}: {schedule['start_time']} - {schedule['end_time']}{overnight}")

print(f"\n🕐 Punch Summary:")
for date, punches in sorted(all_punches.items()):
    punch_str = " | ".join([f"{p[0]}:{p[1]}" for p in punches])
    print(f"  {date}: {punch_str}")

# Clean up
os.remove("monthly_report_test.db")

print(f"\n🎉 Monthly report data is ready!")
print(f"💡 Now start the Flask app and navigate to:")
print(f"   http://localhost:5000/monthly_report?month=2025-09")
print(f"   You should see your September schedule and the dropdown will work!")