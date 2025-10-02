#!/usr/bin/env python3
"""
Generate CSV template from your specific schedule format
"""

from schedule_importer import ScheduleImporter

# Your schedule data
schedule_data = [
    ('08-Sep', '23:00', '06:00'),
    ('09-Sep', '23:00', '06:00'),
    ('10-Sep', 'OFF', 'OFF'),
    ('11-Sep', '23:59', '08:00'),
    ('12-Sep', '23:59', '08:00'),
    ('13-Sep', 'OFF', 'OFF'),
    ('14-Sep', '00:01', '08:00'),
]

print("=== Generating Custom CSV Template ===")
print("Input schedule:")
for date, start, end in schedule_data:
    print(f"  {date}: {start} - {end}")

# Generate CSV
csv_content = ScheduleImporter.generate_custom_csv(schedule_data)

print(f"\nGenerated CSV:")
print("=" * 40)
print(csv_content)
print("=" * 40)

# Save to file
with open('your_schedule.csv', 'w') as f:
    f.write(csv_content)

print(f"✅ CSV saved to 'your_schedule.csv'")

# Test parsing the generated CSV
print(f"\n=== Testing CSV Import ===")
schedules = ScheduleImporter.parse_csv_content(csv_content)

print(f"Parsed {len(schedules)} schedule entries:")
for schedule in schedules:
    status = "OFF DAY" if schedule['is_off_day'] else f"{schedule['start_time']} - {schedule['end_time']}"
    print(f"  {schedule['date']}: {status}")

print(f"\n🎉 Template generated and tested successfully!")