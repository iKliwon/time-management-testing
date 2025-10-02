from time_analyzer import TimeAnalyzer
from datetime import datetime

# Test overnight shift
schedule = {
    'start_time': '22:00', 
    'end_time': '06:00', 
    'is_off_day': False, 
    'is_overnight': True
}
punches = [('in', '22:00'), ('out', '06:00')]

print("=== Debug Overnight Shift ===")
print(f"Schedule: {schedule}")
print(f"Punches: {punches}")

# Test parsing individual times
print(f"\nTesting time parsing:")
in_dt = TimeAnalyzer.parse_time('2025-10-02', '22:00')
out_dt = TimeAnalyzer.parse_time('2025-10-02', '06:00')
out_dt_next = TimeAnalyzer.parse_time('2025-10-02', '06:00', is_next_day=True)

print(f"In time: {in_dt}")
print(f"Out time (same day): {out_dt}")
print(f"Out time (next day): {out_dt_next}")
print(f"Duration same day: {TimeAnalyzer.calculate_duration(in_dt, out_dt)}")
print(f"Duration next day: {TimeAnalyzer.calculate_duration(in_dt, out_dt_next)}")

# Debug the sorting
sorted_punches = sorted(punches, key=lambda x: x[1])
print(f"\nSorted punches: {sorted_punches}")

# Step through pairing logic manually
print(f"\nManual pairing:")
current_in = None
pairs = []
for punch_type, time_str in sorted_punches:
    print(f"Processing: {punch_type} at {time_str}")
    if punch_type == 'in':
        if current_in is None:
            current_in = TimeAnalyzer.parse_time('2025-10-02', time_str)
            print(f"  Set current_in to {current_in}")
    elif punch_type == 'out':
        if current_in is not None:
            out_time = TimeAnalyzer.parse_time('2025-10-02', time_str)
            print(f"  Initial out_time: {out_time}")
            
            # Handle overnight
            in_time_only = current_in.time()
            out_time_only = out_time.time()
            print(f"  Comparing times: {in_time_only} vs {out_time_only}")
            
            if out_time_only <= in_time_only:
                out_time = TimeAnalyzer.parse_time('2025-10-02', time_str, is_next_day=True)
                print(f"  Adjusted out_time to next day: {out_time}")
            
            pairs.append((current_in, out_time))
            print(f"  Added pair: {current_in} to {out_time}")
            current_in = None

print(f"\nFinal pairs: {pairs}")

# Test the pairing function
pairs_func = TimeAnalyzer._pair_punches('2025-10-02', punches, True)
print(f"Function pairs: {pairs_func}")

analysis = TimeAnalyzer.analyze_day_comprehensive('2025-10-02', punches, schedule)
print(f"Analysis: {analysis}")