"""
Test duplicate punch handling scenarios
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import TimeDatabase
from punch_processor import PunchProcessor

def test_duplicate_scenarios():
    """Test various duplicate punch scenarios"""
    
    print("Testing Duplicate Punch Handling")
    print("=" * 50)
    
    # Create test database
    db = TimeDatabase('test_duplicates.db')
    processor = PunchProcessor(db)
    
    # Set up schedule
    db.add_schedule('2025-10-02', '08:00', '17:00', False)
    print("✅ Setup schedule: 08:00-17:00")
    
    print("\n" + "="*50)
    print("SCENARIO 1: Multiple Clock-ins (Forgetful Employee)")
    print("Raw punches: CI 08:00, CI 08:01, CI 08:02, CO 17:05")
    print("-" * 50)
    
    # Simulate the scenario from your question
    processor.process_punch_event('2025-10-02', 'in', '08:00')
    processor.process_punch_event('2025-10-02', 'in', '08:01')  # Should be ignored
    processor.process_punch_event('2025-10-02', 'in', '08:02')  # Should be ignored
    processor.process_punch_event('2025-10-02', 'out', '17:05')
    
    # Check results
    intervals1 = db.get_punch_intervals('2025-10-02')
    summary1 = db.get_daily_summary('2025-10-02')
    
    print(f"\n📊 Results:")
    print(f"   Intervals: {intervals1}")
    print(f"   Summary: {summary1}")
    
    if summary1 and summary1['actual_clock_in'] == '08:00':
        print("   ✅ CORRECT: Used first clock-in (08:00)")
    else:
        print("   ❌ WRONG: Should use first clock-in")
    
    # Clear for next test
    db.clear_all_data()
    db.add_schedule('2025-10-03', '09:00', '18:00', False)
    
    print("\n" + "="*50)
    print("SCENARIO 2: Multiple Clock-outs (Double Tap)")
    print("Raw punches: CI 09:00, CO 18:00, CO 18:00")
    print("-" * 50)
    
    processor.process_punch_event('2025-10-03', 'in', '09:00')
    processor.process_punch_event('2025-10-03', 'out', '18:00')
    processor.process_punch_event('2025-10-03', 'out', '18:00')  # Should be ignored
    
    intervals2 = db.get_punch_intervals('2025-10-03')
    summary2 = db.get_daily_summary('2025-10-03')
    
    print(f"\n📊 Results:")
    print(f"   Intervals: {intervals2}")
    print(f"   Summary: {summary2}")
    
    if len(intervals2) == 1:
        print("   ✅ CORRECT: Only one interval created (no duplicate)")
    else:
        print(f"   ❌ WRONG: Created {len(intervals2)} intervals")
    
    # Clear for next test
    db.clear_all_data()
    db.add_schedule('2025-10-04', '07:30', '16:30', False)
    
    print("\n" + "="*50)
    print("SCENARIO 3: Mixed Duplicates")
    print("Raw punches: CI 07:30, CI 07:31, CO 16:29, CO 16:30, CO 16:31")
    print("-" * 50)
    
    processor.process_punch_event('2025-10-04', 'in', '07:30')
    processor.process_punch_event('2025-10-04', 'in', '07:31')   # Should be ignored (within 5min)
    processor.process_punch_event('2025-10-04', 'out', '16:29')
    processor.process_punch_event('2025-10-04', 'out', '16:30')  # Should be ignored (within 5min)
    processor.process_punch_event('2025-10-04', 'out', '16:31')  # Should be ignored (within 5min)
    
    intervals3 = db.get_punch_intervals('2025-10-04')
    summary3 = db.get_daily_summary('2025-10-04')
    
    print(f"\n📊 Results:")
    print(f"   Intervals: {intervals3}")
    print(f"   Summary: {summary3}")
    
    if summary3 and summary3['actual_clock_in'] == '07:30' and summary3['actual_clock_out'] == '16:29':
        print("   ✅ CORRECT: Used first IN (07:30) and first OUT (16:29)")
    else:
        print("   ❌ WRONG: Incorrect time selection")
    
    # Clear for next test
    db.clear_all_data()
    db.add_schedule('2025-10-05', '08:00', '17:00', False)
    
    print("\n" + "="*50)
    print("SCENARIO 4: Non-Duplicate (Legitimate Multiple Entries)")
    print("Raw punches: CI 08:00, CO 12:00 (lunch), CI 13:00, CO 17:00")
    print("-" * 50)
    
    processor.process_punch_event('2025-10-05', 'in', '08:00')
    processor.process_punch_event('2025-10-05', 'out', '12:00')  # Lunch break
    processor.process_punch_event('2025-10-05', 'in', '13:00')   # Back from lunch
    processor.process_punch_event('2025-10-05', 'out', '17:00')
    
    intervals4 = db.get_punch_intervals('2025-10-05')
    summary4 = db.get_daily_summary('2025-10-05')
    
    print(f"\n📊 Results:")
    print(f"   Intervals: {len(intervals4)} intervals created")
    print(f"   Summary: {summary4}")
    
    if len(intervals4) == 2:
        print("   ✅ CORRECT: Created 2 intervals (08:00-12:00, 13:00-17:00)")
    else:
        print(f"   ❌ WRONG: Should create 2 intervals, got {len(intervals4)}")
    
    print("\n" + "="*50)
    print("SUMMARY: Duplicate Detection Rules")
    print("="*50)
    print("✅ Multiple IN punches within 5 minutes → Keep FIRST")
    print("✅ Multiple OUT punches within 5 minutes → Ignore DUPLICATES") 
    print("✅ Legitimate breaks (>5 min gap) → Process NORMALLY")
    print("✅ Prevents data corruption from user errors")
    
    # Cleanup
    os.remove('test_duplicates.db')
    print("\n🎯 Duplicate handling test completed!")

if __name__ == "__main__":
    test_duplicate_scenarios()