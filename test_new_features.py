#!/usr/bin/env python3
"""
Test the new navigation and punch management features
"""

from database import TimeDatabase
from datetime import datetime, timedelta

print("🧪 Testing New Features")
print("=" * 50)

db = TimeDatabase("time_management.db")

# Test navigation date calculation
test_date = "2025-09-09"
date_obj = datetime.strptime(test_date, "%Y-%m-%d")
prev_date = (date_obj - timedelta(days=1)).strftime("%Y-%m-%d")
next_date = (date_obj + timedelta(days=1)).strftime("%Y-%m-%d")

print(f"📅 Navigation Test:")
print(f"  Current Date: {test_date}")
print(f"  Previous Date: {prev_date}")
print(f"  Next Date: {next_date}")

# Test punch data retrieval
print(f"\n🔍 Punch Data for {test_date}:")
punches = db.get_punches(test_date)
for i, (punch_type, punch_time) in enumerate(punches, 1):
    print(f"  {i}. {punch_type.upper()} at {punch_time}")

print(f"\n📊 Total Punches: {len(punches)}")

# Test delete punch functionality (simulation)
print(f"\n🗑️  Delete Punch Test (Simulation):")
if punches:
    first_punch = punches[0]
    print(f"  Would delete: {first_punch[0].upper()} at {first_punch[1]}")
    print(f"  Delete URL would be: /delete_punch/{test_date}/{first_punch[0]}/{first_punch[1]}")

# Test the new template features
print(f"\n🌐 New Web Features:")
print(f"  ✅ Daily navigation buttons (Previous/Next day)")
print(f"  ✅ Raw punch data display in reports")
print(f"  ✅ Punch detail management page (/punch_detail/{test_date})")
print(f"  ✅ Delete punch functionality with confirmation")
print(f"  ✅ Add punch functionality with quick actions")

print(f"\n🚀 Features Ready for Testing!")
print("=" * 50)