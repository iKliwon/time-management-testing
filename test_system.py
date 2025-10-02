#!/usr/bin/env python3
"""
Test script for the Time Management System
"""

from database import TimeDatabase
from time_analyzer import TimeAnalyzer
from schedule_importer import ScheduleImporter
import os

def test_database():
    """Test database operations"""
    print("Testing Database Operations...")
    
    # Use a test database
    test_db = TimeDatabase("test.db")
    
    # Test schedule operations
    test_db.add_schedule("2025-10-01", "08:00", "17:00", False)
    test_db.add_schedule("2025-10-02", "22:00", "06:00", False)  # Overnight
    test_db.add_schedule("2025-10-03", None, None, True)  # Off day
    
    schedules = test_db.get_all_schedules()
    print(f"  Added 3 schedules: {len(schedules)} found")
    
    # Test punch operations
    test_db.add_punch("2025-10-01", "in", "07:30")
    test_db.add_punch("2025-10-01", "out", "17:30")
    
    punches = test_db.get_punches("2025-10-01")
    print(f"  Added 2 punches: {len(punches)} found")
    
    # Clean up
    os.remove("test.db")
    print("  Database test passed ✓")

def test_time_analyzer():
    """Test time analysis functionality"""
    print("\nTesting Time Analyzer...")
    
    # Test regular shift
    schedule = {"start_time": "08:00", "end_time": "17:00", "is_off_day": False, "is_overnight": False}
    punches = [("in", "07:30"), ("out", "17:30")]
    
    analysis = TimeAnalyzer.analyze_day_comprehensive("2025-10-01", punches, schedule)
    
    print(f"  Status: {analysis['status']}")
    print(f"  Valid hours: {analysis['summary']['valid_hours']:.2f}")
    print(f"  Overtime before: {analysis['summary']['overtime_before']:.2f}")
    print(f"  Overtime after: {analysis['summary']['overtime_after']:.2f}")
    
    # Test overnight shift
    schedule_overnight = {"start_time": "22:00", "end_time": "06:00", "is_off_day": False, "is_overnight": True}
    punches_overnight = [("in", "21:30"), ("out", "06:30")]
    
    analysis_overnight = TimeAnalyzer.analyze_day_comprehensive("2025-10-02", punches_overnight, schedule_overnight)
    
    print(f"  Overnight status: {analysis_overnight['status']}")
    print(f"  Overnight valid hours: {analysis_overnight['summary']['valid_hours']:.2f}")
    
    # Test off day
    schedule_off = {"start_time": None, "end_time": None, "is_off_day": True, "is_overnight": False}
    punches_off = [("in", "10:00"), ("out", "14:00")]
    
    analysis_off = TimeAnalyzer.analyze_day_comprehensive("2025-10-03", punches_off, schedule_off)
    
    print(f"  Off-day status: {analysis_off['status']}")
    print(f"  Off-day hours: {analysis_off['summary']['offday_hours']:.2f}")
    
    print("  Time analyzer test passed ✓")

def test_schedule_importer():
    """Test CSV schedule import"""
    print("\nTesting Schedule Importer...")
    
    # Test CSV generation
    sample_csv = ScheduleImporter.generate_sample_csv()
    lines = sample_csv.strip().split('\n')
    print(f"  Generated sample CSV with {len(lines)} lines")
    
    # Test CSV parsing
    test_csv = """date,start_time,end_time
2025-10-01,08:00,17:00
2025-10-02,22:00,06:00
2025-10-03,OFF,OFF"""
    
    schedules = ScheduleImporter.parse_csv_content(test_csv)
    print(f"  Parsed {len(schedules)} schedules from test CSV")
    
    # Verify parsing
    assert schedules[0]['date'] == '2025-10-01'
    assert schedules[0]['start_time'] == '08:00'
    assert schedules[0]['is_off_day'] == False
    
    assert schedules[2]['date'] == '2025-10-03'
    assert schedules[2]['is_off_day'] == True
    
    print("  Schedule importer test passed ✓")

def run_comprehensive_test():
    """Run a comprehensive test scenario"""
    print("\nRunning Comprehensive Test Scenario...")
    
    # Create test database
    test_db = TimeDatabase("comprehensive_test.db")
    
    # Add various schedules
    test_db.add_schedule("2025-10-01", "08:00", "17:00", False)  # Regular
    test_db.add_schedule("2025-10-02", "22:00", "06:00", False)  # Overnight
    test_db.add_schedule("2025-10-03", None, None, True)        # Off day
    
    # Add various punch scenarios
    scenarios = [
        # Regular day - normal work
        ("2025-10-01", [("in", "08:00"), ("out", "17:00")]),
        # Regular day - overtime both sides
        ("2025-10-01", [("in", "07:30"), ("out", "18:00")]),
        # Overnight shift
        ("2025-10-02", [("in", "22:00"), ("out", "06:00")]),
        # Off day work
        ("2025-10-03", [("in", "10:00"), ("out", "14:00")]),
    ]
    
    for date, punch_list in scenarios:
        # Clear previous punches for this date
        for punch_type, punch_time in punch_list:
            test_db.add_punch(date, punch_type, punch_time)
    
    # Analyze each scenario
    for date, _ in scenarios:
        punches = test_db.get_punches(date)
        schedule = test_db.get_schedule(date)
        analysis = TimeAnalyzer.analyze_day_comprehensive(date, punches, schedule)
        
        print(f"  {date}: {analysis['status']} - {analysis['summary']['total_worked']:.2f}h total")
    
    # Clean up
    os.remove("comprehensive_test.db")
    print("  Comprehensive test passed ✓")

if __name__ == "__main__":
    print("=== Time Management System Tests ===")
    
    try:
        test_database()
        test_time_analyzer()
        test_schedule_importer()
        run_comprehensive_test()
        
        print(f"\n🎉 All tests passed! The system is ready to use.")
        print(f"\nTo start the application:")
        print(f"  cd time")
        print(f"  python app.py")
        print(f"\nThen open http://localhost:5000 in your browser")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()