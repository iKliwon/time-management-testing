"""
Test the integration between punch processor and app
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import TimeDatabase
from punch_processor import PunchProcessor

def test_integration():
    """Test the punch processor integration"""
    
    print("Testing Punch Processor Integration")
    print("=" * 50)
    
    # Create test database
    db = TimeDatabase('test_integration.db')
    processor = PunchProcessor(db)
    
    # Set up test scenario
    db.add_schedule('2025-09-09', '23:00', '06:00', False)  # Overnight shift
    db.add_schedule('2025-09-10', None, None, True)        # OFF day
    
    print("✅ Setup schedules")
    
    # Test the add_punch workflow (simulating the app route)
    print("\n📍 Simulating add_punch workflow:")
    
    # Add punches to raw storage (as app does)
    db.add_punch('2025-09-09', 'in', '23:00')
    db.add_punch('2025-09-10', 'out', '09:00')
    
    # Process punch events (as app does)
    processor.process_punch_event('2025-09-09', 'in', '23:00')
    processor.process_punch_event('2025-09-10', 'out', '09:00')
    
    print("\n📊 Testing report data structure:")
    
    # Test daily summary retrieval (as report route does)
    daily_summary = db.get_daily_summary('2025-09-09')
    punch_intervals = db.get_punch_intervals('2025-09-09')
    
    print(f"Daily Summary: {daily_summary}")
    print(f"Punch Intervals: {punch_intervals}")
    
    # Test the create_analysis_structure function
    from app import create_analysis_structure
    schedule = db.get_schedule('2025-09-09')
    
    # Filter intervals for this date
    display_intervals = [
        (in_time, out_time, interval_type, duration, belongs_to)
        for in_time, out_time, interval_type, duration, belongs_to in punch_intervals
        if belongs_to == '2025-09-09'
    ]
    
    analysis = create_analysis_structure(daily_summary, display_intervals, schedule, '2025-09-09')
    print(f"\nAnalysis Structure: {analysis}")
    
    print("\n🎯 Verification:")
    
    if daily_summary and daily_summary.get('actual_clock_in') == '23:00' and daily_summary.get('actual_clock_out') == '09:00':
        print("   ✅ Daily summary shows correct actual times")
    else:
        print("   ❌ Daily summary incorrect")
    
    if analysis and analysis.get('status') == 'WORK_DAY':
        print("   ✅ Analysis structure created correctly")
    else:
        print("   ❌ Analysis structure incorrect")
    
    # Cleanup
    os.remove('test_integration.db')
    print("\n✅ Integration test completed!")

if __name__ == "__main__":
    test_integration()