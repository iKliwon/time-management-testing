#!/usr/bin/env python3
"""
Analyze the current 09-09 scenario and propose the 4-hour rule implementation
"""

from database import TimeDatabase
from cross_day_analyzer import CrossDayTimeAnalyzer
from datetime import datetime, timedelta

print("=== Analysis of 09-09 Scenario with 4-Hour Rule ===")

db = TimeDatabase("time_management.db")

# Current situation analysis
print("📊 Current Punch Situation:")
print("  2025-09-08: in:16:37")
print("  2025-09-09: out:06:25 | in:06:30 | out:07:38 | in:22:38") 
print("  2025-09-10: out:07:01")

print("\n📅 Schedule Context:")
print("  2025-09-08: 23:00-06:00 (overnight) → ends 06:00 on 09-09")
print("  2025-09-09: 23:00-06:00 (overnight) → ends 06:00 on 09-10")

print("\n🧩 Current Logic Issues:")
sept8_analysis = CrossDayTimeAnalyzer.analyze_cross_day_shift("2025-09-08", db, db.get_schedule("2025-09-08"))
sept9_analysis = CrossDayTimeAnalyzer.analyze_cross_day_shift("2025-09-09", db, db.get_schedule("2025-09-09"))

print(f"  Sept 8 shift analysis:")
print(f"    - Total: {sept8_analysis['summary']['total_worked']:.2f}h")
print(f"    - Valid: {sept8_analysis['summary']['valid_hours']:.2f}h")
print(f"    - OT After: {sept8_analysis['summary']['overtime_after']:.2f}h")

print(f"  Sept 9 shift analysis:")
print(f"    - Total: {sept9_analysis['summary']['total_worked']:.2f}h")  
print(f"    - Valid: {sept9_analysis['summary']['valid_hours']:.2f}h")
print(f"    - OT Before: {sept9_analysis['summary']['overtime_before']:.2f}h")

print(f"\n💡 Your Proposed 4-Hour Rule:")
print(f"  RULE: If clock-in is within 4 hours of previous overnight shift end,")
print(f"        classify the work as 'Overtime After' the previous shift")
print(f"        (not 'Overtime Before' the current day's shift)")

print(f"\n🎯 Specific Case:")
print(f"  - Sept 8 shift ends: 06:00 on Sept 9")
print(f"  - Clock-in at 06:30 on Sept 9 (0.5 hours later)")
print(f"  - Clock-out at 07:38 on Sept 9") 
print(f"  - Since 06:30 is within 4 hours of 06:00:")
print(f"    → 06:30-07:38 should be 'OT After' Sept 8 shift")
print(f"    → NOT 'OT Before' Sept 9 shift")

print(f"\n📈 Expected Results with New Rule:")
print(f"  Sept 8 shift would show:")
print(f"    - Additional OT After: ~1.13 hours (06:30-07:38)")
print(f"  Sept 9 shift would show:")
print(f"    - Reduced OT Before (06:30-07:38 removed)")
print(f"    - Only count 22:38 punch and later 07:01 punch from Sept 10")

print(f"\n❓ CONFIRMATION NEEDED:")
print(f"  1. Apply 4-hour rule to connect consecutive overnight shifts?")
print(f"  2. Should this rule apply even when the next day has its own schedule?")
print(f"  3. Should the rule be exactly 4 hours or configurable?")
print(f"  4. What about gaps between consecutive overnight shifts?")

print(f"\n⚙️  Implementation Plan:")
print(f"  1. Modify CrossDayTimeAnalyzer to detect previous overnight shift")
print(f"  2. Check if current punch is within 4-hour window")
print(f"  3. If yes, attribute work to previous shift as 'OT After'")
print(f"  4. Update both shifts' analysis accordingly")

print(f"\n🚦 Please confirm before I implement the changes!")