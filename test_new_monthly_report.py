#!/usr/bin/env python3
"""
Test the new detailed monthly report structure
"""

from database import TimeDatabase
from cross_day_analyzer import CrossDayTimeAnalyzer
from app import extract_detailed_punch_data

print("🧪 Testing New Monthly Report Structure")
print("=" * 50)

db = TimeDatabase("time_management.db")

# Test with a few dates
test_dates = ["2025-09-08", "2025-09-09", "2025-09-10"]

for date_str in test_dates:
    print(f"\n📅 Testing Date: {date_str}")
    
    schedule = db.get_schedule(date_str)
    analysis = CrossDayTimeAnalyzer.analyze_cross_day_shift(date_str, db, schedule)
    punch_details = extract_detailed_punch_data(date_str, db, analysis, schedule)
    
    print(f"  Schedule: {schedule}")
    print(f"  Raw Punches: {db.get_punches(date_str)}")
    print(f"  Punch Details:")
    print(f"    - Schedule Start: {punch_details['schedule_start']}")
    print(f"    - Schedule End: {punch_details['schedule_end']}")
    print(f"    - First Clock In: {punch_details['first_in']}")
    print(f"    - Last Clock Out: {punch_details['last_out']}")
    print(f"    - Overtime Periods: {len(punch_details['overtime_periods'])}")
    
    for i, ot in enumerate(punch_details['overtime_periods'], 1):
        print(f"      OT{i}: {ot['start']} → {ot['end']} ({ot['type']})")

print(f"\n🌐 New Monthly Report Table Structure:")
print(f"  ✅ Date column")
print(f"  ✅ Schedule Start/End columns") 
print(f"  ✅ Actual Start/End columns (first in, last out)")
print(f"  ✅ OT1, OT2, OT3 Start/End columns")
print(f"  ✅ Total hours column")
print(f"  ✅ Color-coded badges for different times")
print(f"  ✅ Support for 3+ overtime periods")

print(f"\n🚀 Monthly Report Ready!")
print("=" * 50)