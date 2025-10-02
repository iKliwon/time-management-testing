#!/usr/bin/env python3
"""
Import your September schedule into the main database
"""

from database import TimeDatabase
from schedule_importer import ScheduleImporter

print("=== Importing Your Schedule into Main Database ===")

# Create main database (this will be used by the Flask app)
db = TimeDatabase("time_management.db")

# Load your September schedule
with open('your_schedule.csv', 'r') as f:
    csv_content = f.read()

print("📄 Loading CSV content:")
print(csv_content)

# Import schedules
schedules = ScheduleImporter.parse_csv_content(csv_content)
imported_count = 0

for schedule in schedules:
    db.add_schedule(
        schedule['date'],
        schedule['start_time'],
        schedule['end_time'],
        schedule['is_off_day']
    )
    imported_count += 1
    
    status = "OFF" if schedule['is_off_day'] else f"{schedule['start_time']} - {schedule['end_time']}"
    print(f"✅ Imported {schedule['date']}: {status}")

print(f"\n🎉 Successfully imported {imported_count} schedules!")

# Add some sample punches for demonstration
sample_punches = [
    ("2025-09-08", [("in", "23:00"), ("out", "06:00")]),
    ("2025-09-09", [("in", "22:30"), ("out", "06:30")]),  # With overtime
    ("2025-09-10", [("in", "10:00"), ("out", "14:00")]),  # Off day work
    ("2025-09-11", [("in", "23:59"), ("out", "08:00")]),
    ("2025-09-14", [("in", "00:01"), ("out", "08:15")]),  # Little overtime
]

print(f"\n🕐 Adding sample punches...")
for date, punch_list in sample_punches:
    for punch_type, punch_time in punch_list:
        db.add_punch(date, punch_type, punch_time)
        print(f"  Added {date} {punch_type} at {punch_time}")

print(f"\n🚀 Your data is now ready!")
print(f"📝 To start the Flask application:")
print(f"   pip install flask")
print(f"   python app.py")
print(f"")
print(f"🌐 Then visit these URLs:")
print(f"   Main page: http://localhost:5000")
print(f"   September report: http://localhost:5000/monthly_report?month=2025-09")
print(f"   October report: http://localhost:5000/monthly_report?month=2025-10")
print(f"")
print(f"✨ The month dropdown will now work and you can see your September data!")