#!/usr/bin/env python3
"""
Check current punches in the system and analyze the 09-09 scenario
"""

from database import TimeDatabase
from cross_day_analyzer import CrossDayTimeAnalyzer

print("=== Current System Data Analysis ===")

# Use main database
db = TimeDatabase("time_management.db")

# Get all current punches
all_punches = db.get_all_punches()
all_schedules = db.get_all_schedules()

print("📊 Current Punches in System:")
for date, punches in sorted(all_punches.items()):
    punch_str = " | ".join([f"{p[0]}:{p[1]}" for p in punches])
    print(f"  {date}: {punch_str}")

print("\n📅 Current Schedules:")
for date, schedule in sorted(all_schedules.items()):
    if schedule['is_off_day']:
        print(f"  {date}: OFF")
    else:
        overnight = " (Overnight)" if schedule.get('is_overnight') else ""
        print(f"  {date}: {schedule['start_time']} - {schedule['end_time']}{overnight}")

print("\n🔍 Analyzing 09-09 Scenario:")
print("  New punches: 09-09 06:30 (in) and 09-09 07:38 (out)")

# Get Sept 9 schedule
sept9_schedule = db.get_schedule("2025-09-09")
print(f"  Sept 9 schedule: {sept9_schedule}")

# Get Sept 8 schedule (for context)
sept8_schedule = db.get_schedule("2025-09-08")
print(f"  Sept 8 schedule: {sept8_schedule}")

print(f"\n💡 Your Logic Request:")
print(f"  - Sept 8 shift: 23:00-06:00 (ends at 06:00 on Sept 9)")
print(f"  - Sept 9 punches: in 06:30, out 07:38")
print(f"  - Rule: If clock-in within 4 hours of previous shift end, treat as overtime AFTER")
print(f"  - 06:30 is 0.5 hours after 06:00 (within 4-hour window)")
print(f"  - Therefore: 06:30-07:38 should be 'Overtime After' Sept 8 shift")
print(f"  - NOT: 'Overtime Before' Sept 9 shift")

print(f"\n❓ Questions for Confirmation:")
print(f"  1. Should we modify cross-day analyzer to detect this pattern?")
print(f"  2. When clock-in is within 4 hours of previous overnight shift end:")
print(f"     - Classify entire interval as 'Overtime After' previous shift?")
print(f"     - Or split based on the 4-hour rule?")
print(f"  3. What if Sept 9 also has a schedule? Should we still apply this rule?")
print(f"  4. Does this rule apply to all overnight shifts or specific scenarios?")

# Current analysis without the new rule
print(f"\n📈 Current Analysis (without new rule):")

# Analyze Sept 8 with current cross-day logic
sept8_analysis = CrossDayTimeAnalyzer.analyze_cross_day_shift("2025-09-08", db, sept8_schedule)
print(f"  Sept 8 analysis: {sept8_analysis['summary']['total_worked']:.2f}h total")

# Analyze Sept 9 with current logic  
sept9_analysis = CrossDayTimeAnalyzer.analyze_cross_day_shift("2025-09-09", db, sept9_schedule)
print(f"  Sept 9 analysis: {sept9_analysis['summary']['total_worked']:.2f}h total")

print(f"\n⚠️  Waiting for your confirmation before implementing changes...")