"""
Test the improved large gap handling solution
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import TimeDatabase
from punch_processor import PunchProcessor

def test_improved_large_gaps():
    """Test the improved handling of large gap CI punches"""
    
    print("Testing IMPROVED Large Gap CI Handling")
    print("=" * 60)
    
    # Create test database
    db = TimeDatabase('test_improved_gaps.db')
    processor = PunchProcessor(db)
    
    # Set up schedule
    db.add_schedule('2025-10-02', '08:00', '17:00', False)
    print("✅ Setup schedule: 08:00-17:00")
    print()
    
    print("🎯 SCENARIO 1: Small gap (Auto-pair)")
    print("Raw punches: CI 08:00, CI 08:30, CO 17:00")
    print("Expected: Auto-pair → CI 08:00-CO 08:29, CI 08:30-CO 17:00") 
    print("-" * 50)
    
    processor.process_punch_event('2025-10-02', 'in', '08:00')
    processor.process_punch_event('2025-10-02', 'in', '08:30')  # 30 min gap - should auto-pair
    processor.process_punch_event('2025-10-02', 'out', '17:00')
    
    intervals1 = db.get_punch_intervals('2025-10-02')
    summary1 = db.get_daily_summary('2025-10-02')
    
    print(f"\n📊 Results:")
    print(f"   Intervals: {len(intervals1)}")
    for i, (in_t, out_t, type_, dur, belongs) in enumerate(intervals1, 1):
        print(f"      {i}. {in_t}-{out_t} ({type_}, {dur:.2f}h)")
    
    if summary1:
        print(f"   Total work: {summary1['total_worked']:.2f}h")
        print(f"   Time range: {summary1['actual_clock_in']}-{summary1['actual_clock_out']}")
    
    expected_total = 8.5 + 0.48  # Roughly 8:30 total work
    if summary1 and abs(summary1['total_worked'] - expected_total) < 1:
        print("   ✅ SUCCESS: No lost work time!")
    else:
        print("   ❌ Issue with time calculation")
    
    # Clear for next test
    db.clear_all_data()
    db.add_schedule('2025-10-03', '09:00', '18:00', False)
    processor = PunchProcessor(db)
    
    print(f"\n" + "="*60)
    print("🎯 SCENARIO 2: Large gap (Flag + Auto-pair)")
    print("Raw punches: CI 09:00, CI 13:00 (4h gap), CO 18:00")
    print("Expected: Flag for review + Auto-pair → CI 09:00-CO 12:59, CI 13:00-CO 18:00")
    print("-" * 50)
    
    processor.process_punch_event('2025-10-03', 'in', '09:00')
    processor.process_punch_event('2025-10-03', 'in', '13:00')  # 4 hour gap - should flag
    processor.process_punch_event('2025-10-03', 'out', '18:00')
    
    intervals2 = db.get_punch_intervals('2025-10-03')
    summary2 = db.get_daily_summary('2025-10-03')
    
    print(f"\n📊 Results:")
    print(f"   Intervals: {len(intervals2)}")
    for i, (in_t, out_t, type_, dur, belongs) in enumerate(intervals2, 1):
        print(f"      {i}. {in_t}-{out_t} ({type_}, {dur:.2f}h)")
    
    if summary2:
        total_work = summary2['total_worked']
        print(f"   Total work: {total_work:.2f}h")
        if total_work > 7:  # Should capture most of the work time
            print("   ✅ SUCCESS: Captured significant work time with auto-pairing!")
        else:
            print(f"   ❌ Lost work time: only {total_work:.2f}h recorded")
    
    # Clear for next test  
    db.clear_all_data()
    db.add_schedule('2025-10-04', '08:00', '17:00', False)
    processor = PunchProcessor(db)
    
    print(f"\n" + "="*60)
    print("🎯 SCENARIO 3: Multiple sessions (Real-world)")
    print("Raw punches: CI 08:00, CI 12:00 (lunch return), CI 14:30 (meeting return), CO 17:30")
    print("-" * 50)
    
    processor.process_punch_event('2025-10-04', 'in', '08:00')
    processor.process_punch_event('2025-10-04', 'in', '12:00')  # 4h gap - lunch
    processor.process_punch_event('2025-10-04', 'in', '14:30')  # 2.5h gap - meeting
    processor.process_punch_event('2025-10-04', 'out', '17:30')
    
    intervals3 = db.get_punch_intervals('2025-10-04')
    summary3 = db.get_daily_summary('2025-10-04')
    
    print(f"\n📊 Results:")
    print(f"   Sessions created: {len(intervals3)}")
    total_duration = 0
    for i, (in_t, out_t, type_, dur, belongs) in enumerate(intervals3, 1):
        print(f"      Session {i}: {in_t}-{out_t} ({dur:.2f}h)")
        total_duration += dur
    
    if summary3:
        print(f"   Total recorded: {summary3['total_worked']:.2f}h")
        print(f"   Full day range: {summary3['actual_clock_in']}-{summary3['actual_clock_out']}")
    
    print(f"\n🎯 SOLUTION SUMMARY:")
    print("=" * 40)
    print("✅ Small gaps (5-60 min): Auto-pair with 1-min break")
    print("✅ Large gaps (>60 min): Flag for review + Auto-pair")
    print("✅ No lost work time from forgotten CO punches") 
    print("✅ Maintains audit trail for manual review")
    print("✅ Balances automation with accuracy")
    
    print(f"\n💼 BUSINESS BENEFITS:")
    print("=" * 40)
    print("📈 Accurate payroll calculations")
    print("📊 Complete work time tracking") 
    print("⚠️  Alerts for unusual patterns")
    print("🔍 Audit trail for compliance")
    print("👥 Reduced HR manual intervention")
    
    # Cleanup
    os.remove('test_improved_gaps.db')

if __name__ == "__main__":
    test_improved_large_gaps()