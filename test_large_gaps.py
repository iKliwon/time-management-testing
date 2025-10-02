"""
Test multiple CI punches with gaps > 5 minutes
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import TimeDatabase
from punch_processor import PunchProcessor

def test_multiple_ci_large_gaps():
    """Test multiple CI punches with gaps larger than 5 minutes"""
    
    print("Testing Multiple CI Punches with Large Gaps (>5 minutes)")
    print("=" * 60)
    
    # Create test database
    db = TimeDatabase('test_large_gaps.db')
    processor = PunchProcessor(db)
    
    # Set up schedule
    db.add_schedule('2025-10-02', '08:00', '17:00', False)
    print("✅ Setup schedule: 08:00-17:00")
    print()
    
    print("🎯 SCENARIO 1: Multiple CI with 10+ minute gaps")
    print("Raw punches: CI 08:00, CI 08:15, CI 08:30, CI 08:45")
    print("Current behavior test:")
    print("-" * 50)
    
    # Test current behavior
    processor.process_punch_event('2025-10-02', 'in', '08:00')
    print("   Added CI 08:00")
    
    processor.process_punch_event('2025-10-02', 'in', '08:15')  # 15 min gap
    print("   Added CI 08:15 (15 min after first)")
    
    processor.process_punch_event('2025-10-02', 'in', '08:30')  # 15 min gap
    print("   Added CI 08:30 (15 min after second)")
    
    processor.process_punch_event('2025-10-02', 'in', '08:45')  # 15 min gap  
    print("   Added CI 08:45 (15 min after third)")
    
    # Check what's in temp storage
    print(f"\n📋 Current temp IN storage: {processor.temp_in}")
    
    # Now add an OUT to see what happens
    print(f"\n🔄 Adding CO 17:00 to complete the session:")
    processor.process_punch_event('2025-10-02', 'out', '17:00')
    
    # Check results
    intervals = db.get_punch_intervals('2025-10-02')
    summary = db.get_daily_summary('2025-10-02')
    
    print(f"\n📊 RESULTS:")
    print("=" * 30)
    print(f"Intervals created: {len(intervals)}")
    for i, interval in enumerate(intervals, 1):
        in_time, out_time, interval_type, duration, belongs_to = interval
        print(f"   {i}. {in_time}-{out_time} ({interval_type}, {duration:.2f}h)")
    
    if summary:
        print(f"\nDaily Summary:")
        print(f"   Clock In:  {summary['actual_clock_in']}")
        print(f"   Clock Out: {summary['actual_clock_out']}")
        print(f"   Total Hours: {summary['total_worked']:.2f}")
    
    print(f"\n🤔 ANALYSIS:")
    print("=" * 30)
    if summary and summary['actual_clock_in'] == '08:45':
        print("❓ Current system uses LAST CI (08:45) - is this correct?")
        print("   This means 45 minutes of potential work time is lost!")
    
    # Clear and test different scenario
    db.clear_all_data()
    db.add_schedule('2025-10-03', '09:00', '18:00', False)
    processor = PunchProcessor(db)  # Reset processor temp storage
    
    print(f"\n" + "="*60)
    print("🎯 SCENARIO 2: CI with different meanings")
    print("Raw punches: CI 09:00 (start), CI 12:30 (after lunch), CI 14:00 (after break)")
    print("-" * 50)
    
    processor.process_punch_event('2025-10-03', 'in', '09:00')
    print("   CI 09:00 - Work start")
    
    processor.process_punch_event('2025-10-03', 'in', '12:30')  # 3.5 hour gap
    print("   CI 12:30 - Back from lunch (3.5h gap)")
    
    processor.process_punch_event('2025-10-03', 'in', '14:00')  # 1.5 hour gap  
    print("   CI 14:00 - Back from break (1.5h gap)")
    
    processor.process_punch_event('2025-10-03', 'out', '18:00')
    print("   CO 18:00 - End of day")
    
    intervals2 = db.get_punch_intervals('2025-10-03')
    summary2 = db.get_daily_summary('2025-10-03')
    
    print(f"\n📊 RESULTS:")
    print("=" * 30)
    if summary2:
        actual_start = summary2['actual_clock_in']
        actual_end = summary2['actual_clock_out'] 
        total_hours = summary2['total_worked']
        print(f"   Recorded session: {actual_start}-{actual_end} ({total_hours:.2f}h)")
        
        if actual_start == '14:00':
            lost_hours = 5.0  # 09:00 to 14:00
            print(f"   ⚠️  Lost {lost_hours}h of potential work time!")
        
    print(f"\n🎯 PROBLEM IDENTIFIED:")
    print("=" * 40)
    print("❌ Current system: Overwrites previous CI punches")
    print("❌ Result: Lost work time from earlier sessions")  
    print("❌ Business impact: Inaccurate payroll, compliance issues")
    
    print(f"\n💡 PROPOSED SOLUTIONS:")
    print("=" * 40)
    print("1️⃣  AUTO-PAIR: Automatically insert missing CO before new CI")
    print("2️⃣  VALIDATION: Warn about unpaired CI and ask for clarification")  
    print("3️⃣  INTELLIGENT: Analyze gap size to determine likely scenario")
    print("4️⃣  MANUAL: Flag for manual review by supervisor")
    
    # Cleanup
    os.remove('test_large_gaps.db')

def show_solution_options():
    """Show different approaches to handle large-gap CI punches"""
    
    print(f"\n" + "="*60)
    print("🛠️  DETAILED SOLUTION OPTIONS")
    print("="*60)
    
    print(f"\n1️⃣  AUTO-PAIR SOLUTION:")
    print("-" * 30)
    print("Logic: CI → CI (>threshold) → Auto-insert CO before second CI")
    print("Example:")
    print("   Input:  CI 08:00, CI 12:30")
    print("   Output: CI 08:00 → CO 12:29, CI 12:30")
    print("   Pros: ✅ No lost time, ✅ Automatic")
    print("   Cons: ❌ Assumes 1-minute break")
    
    print(f"\n2️⃣  VALIDATION SOLUTION:")
    print("-" * 30) 
    print("Logic: CI → CI (>threshold) → Flag for review")
    print("Example:")
    print("   Input:  CI 08:00, CI 12:30")
    print("   Output: Warning + Manual intervention needed")
    print("   Pros: ✅ Accurate, ✅ Human oversight") 
    print("   Cons: ❌ Requires manual work")
    
    print(f"\n3️⃣  INTELLIGENT SOLUTION:")
    print("-" * 30)
    print("Logic: Analyze gap size to determine likely scenario")
    print("Rules:")
    print("   • 5-30 min gap: Probably correction → Use latest CI")
    print("   • 30min-2h gap: Probably break → Auto-pair")  
    print("   • 2h+ gap: Probably lunch → Auto-pair")
    print("   • 4h+ gap: Probably forgot CO → Flag for review")
    print("   Pros: ✅ Smart, ✅ Handles most cases")
    print("   Cons: ❌ Complex rules")
    
    print(f"\n4️⃣  HYBRID SOLUTION (RECOMMENDED):")
    print("-" * 30)
    print("Logic: Combine auto-pair + validation")
    print("Rules:")  
    print("   • <5min: Duplicate (ignore)")
    print("   • 5-60min: Auto-pair with 1min break")
    print("   • >60min: Flag for manual review")
    print("   Pros: ✅ Handles common cases, ✅ Safe for edge cases")
    print("   Cons: ✅ Balanced approach")
    
if __name__ == "__main__":
    test_multiple_ci_large_gaps()
    show_solution_options()