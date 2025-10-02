#!/usr/bin/env python3
"""
Test the 4-hour consecutive shift rule implementation
"""

from database import TimeDatabase
from cross_day_analyzer import CrossDayTimeAnalyzer

print("=== Testing 4-Hour Consecutive Shift Rule ===")

db = TimeDatabase("time_management.db")

print(f"🔧 Configuration:")
print(f"  - Consecutive Shift Window: {CrossDayTimeAnalyzer.CONSECUTIVE_SHIFT_WINDOW_HOURS} hours")
print(f"  - Normal Schedule Gap: {CrossDayTimeAnalyzer.NORMAL_SCHEDULE_GAP_HOURS} hours")

print(f"\n📊 Before Implementation Results:")
print(f"📅 September 8, 2025 Analysis:")
sept8_schedule = db.get_schedule("2025-09-08")
sept8_before = CrossDayTimeAnalyzer.analyze_cross_day_shift("2025-09-08", db, sept8_schedule)
print(f"  - Total: {sept8_before['summary']['total_worked']:.2f}h")
print(f"  - Valid: {sept8_before['summary']['valid_hours']:.2f}h")
print(f"  - OT After: {sept8_before['summary']['overtime_after']:.2f}h")

print(f"\n📅 September 9, 2025 Analysis:")
sept9_schedule = db.get_schedule("2025-09-09")
sept9_before = CrossDayTimeAnalyzer.analyze_cross_day_shift("2025-09-09", db, sept9_schedule)
print(f"  - Total: {sept9_before['summary']['total_worked']:.2f}h")
print(f"  - Valid: {sept9_before['summary']['valid_hours']:.2f}h")
print(f"  - OT Before: {sept9_before['summary']['overtime_before']:.2f}h")

print(f"\n🔍 Detailed Sept 8 Intervals:")
for interval in sept8_before['intervals']:
    print(f"  - {interval['type']}: {interval['in_time']} → {interval['out_time']} ({interval['duration']:.2f}h) - {interval['description']}")

print(f"\n🔍 Detailed Sept 9 Intervals:")
for interval in sept9_before['intervals']:
    print(f"  - {interval['type']}: {interval['in_time']} → {interval['out_time']} ({interval['duration']:.2f}h) - {interval['description']}")

print(f"\n🎯 Key Test Cases:")
print(f"  1. Sept 8 shift ends at 06:00 on Sept 9")
print(f"  2. Clock-in at 06:30 on Sept 9 (0.5h later - within 4h window)")
print(f"  3. Clock-out at 07:38 on Sept 9") 
print(f"  4. Expected: 06:30-07:38 should be OT After Sept 8, not OT Before Sept 9")

print(f"\n✅ Look for:")
print(f"  - Sept 8: Extra 'overtime_after' interval with 'consecutive shift rule' flag")
print(f"  - Sept 9: Reduced or no 'overtime_before' for 06:30-07:38 period")
print(f"  - Total hours should remain consistent across both days")