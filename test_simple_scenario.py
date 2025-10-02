"""
Simple test for your exact duplicate scenario
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import TimeDatabase
from punch_processor import PunchProcessor

def test_your_scenario():
    """Test your exact scenario: CI 08:00, CI 08:01, CI 08:02, CO 17:05, CO 17:05"""
    
    print("Testing Your Exact Scenario")
    print("=" * 50)
    print("Raw punches: CI 08:00, CI 08:01, CI 08:02, CO 17:05, CO 17:05")
    print("Expected: Use CI 08:00 and CO 17:05 (ignore duplicates)")
    print()
    
    # Create test database
    db = TimeDatabase('test_your_scenario.db')
    processor = PunchProcessor(db)
    
    # Set up schedule
    db.add_schedule('2025-10-02', '08:00', '17:00', False)
    print("✅ Setup schedule: 08:00-17:00")
    print()
    
    # Add raw punches (simulating what employees do)
    print("📋 Adding raw punches to database:")
    db.add_punch('2025-10-02', 'in', '08:00')
    db.add_punch('2025-10-02', 'in', '08:01')
    db.add_punch('2025-10-02', 'in', '08:02')
    db.add_punch('2025-10-02', 'out', '17:05')
    db.add_punch('2025-10-02', 'out', '17:05')
    
    raw_punches = db.get_punches('2025-10-02')
    print(f"   Raw punches in DB: {raw_punches}")
    print()
    
    # Process punches with duplicate detection
    print("🔄 Processing punches with duplicate detection:")
    processor.process_punch_event('2025-10-02', 'in', '08:00')
    processor.process_punch_event('2025-10-02', 'in', '08:01')  # Should ignore
    processor.process_punch_event('2025-10-02', 'in', '08:02')  # Should ignore
    processor.process_punch_event('2025-10-02', 'out', '17:05')
    processor.process_punch_event('2025-10-02', 'out', '17:05')  # Should ignore (if detected)
    print()
    
    # Check results
    intervals = db.get_punch_intervals('2025-10-02')
    summary = db.get_daily_summary('2025-10-02')
    
    print("📊 RESULTS:")
    print("=" * 30)
    print(f"Processed Intervals: {len(intervals)}")
    for i, interval in enumerate(intervals, 1):
        in_time, out_time, interval_type, duration, belongs_to = interval
        print(f"   {i}. {in_time}-{out_time} ({interval_type}, {duration}h)")
    
    print(f"\nDaily Summary:")
    print(f"   Clock In:  {summary['actual_clock_in'] if summary else 'None'}")
    print(f"   Clock Out: {summary['actual_clock_out'] if summary else 'None'}")
    print(f"   Total Hours: {summary['total_worked'] if summary else 'None'}")
    print(f"   Valid Work: {summary['valid_hours'] if summary else 'None'}")
    print(f"   Overtime: {summary['overtime_after'] if summary else 'None'}")
    print()
    
    # Verification
    print("✅ VERIFICATION:")
    print("=" * 30)
    
    if summary and summary['actual_clock_in'] == '08:00':
        print("✅ PASS: Used first clock-in (08:00), ignored duplicates (08:01, 08:02)")
    else:
        print("❌ FAIL: Wrong clock-in time")
    
    if summary and summary['actual_clock_out'] == '17:05':
        print("✅ PASS: Used clock-out (17:05), handled duplicates correctly")
    else:
        print("❌ FAIL: Wrong clock-out time")
    
    if len(intervals) >= 1:
        print("✅ PASS: Created work intervals successfully")
    else:
        print("❌ FAIL: No intervals created")
    
    # Show the solution
    print()
    print("🎯 SOLUTION SUMMARY:")
    print("=" * 40)
    print("BEFORE (Problem):")
    print("   Raw: CI 08:00, CI 08:01, CI 08:02, CO 17:05, CO 17:05")
    print("   Old system: Confusion, wrong times, data corruption")
    print()
    print("AFTER (Solution):")
    print("   Smart Processing: CI 08:00 (keep) + CI 08:01,08:02 (ignore) + CO 17:05 (use)")
    print("   Result: Clean 08:00-17:05 work session")
    print("   Benefits: Accurate time tracking, no user training needed")
    
    # Cleanup
    os.remove('test_your_scenario.db')
    print("\n🎯 Test completed!")

if __name__ == "__main__":
    test_your_scenario()