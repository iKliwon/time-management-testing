from datetime import datetime, timedelta
import re

class TimeAnalyzer:
    """Enhanced time analysis with support for overnight shifts and comprehensive classifications"""
    
    @staticmethod
    def parse_time(date_str, time_str, is_next_day=False):
        """Parse time string and return datetime object"""
        base_date = datetime.strptime(date_str, "%Y-%m-%d")
        if is_next_day:
            base_date += timedelta(days=1)
        
        time_obj = datetime.strptime(time_str, "%H:%M").time()
        return datetime.combine(base_date.date(), time_obj)
    
    @staticmethod
    def calculate_duration(start_dt, end_dt):
        """Calculate duration in hours between two datetime objects"""
        if end_dt <= start_dt:
            return 0
        return (end_dt - start_dt).total_seconds() / 3600
    
    @staticmethod
    def analyze_day_comprehensive(date, punches, schedule):
        """
        Comprehensive analysis of a day's punches against schedule
        Returns detailed breakdown of all time categories
        """
        if not punches:
            return {
                'status': 'NO_PUNCHES',
                'schedule_type': 'OFF' if (not schedule or schedule.get('is_off_day')) else 'WORK',
                'intervals': [],
                'summary': {
                    'valid_hours': 0,
                    'overtime_before': 0,
                    'overtime_after': 0,
                    'offday_hours': 0,
                    'late_minutes': 0,
                    'early_leave_minutes': 0,
                    'gaps_minutes': 0,
                    'total_worked': 0
                }
            }
        
        # Handle off day
        if not schedule or schedule.get('is_off_day'):
            return TimeAnalyzer._analyze_offday(date, punches)
        
        # Handle work day (regular or overnight)
        return TimeAnalyzer._analyze_workday(date, punches, schedule)
    
    @staticmethod
    def _analyze_offday(date, punches):
        """Analyze punches on an off day"""
        intervals = []
        total_hours = 0
        
        # Pair up punches
        punch_pairs = TimeAnalyzer._pair_punches(date, punches)
        
        for in_time, out_time in punch_pairs:
            duration = TimeAnalyzer.calculate_duration(in_time, out_time)
            total_hours += duration
            
            intervals.append({
                'type': 'offday_work',
                'in_time': in_time.strftime('%H:%M'),
                'out_time': out_time.strftime('%H:%M'),
                'duration': duration,
                'description': 'Work on off day'
            })
        
        return {
            'status': 'OFF_DAY_WORK',
            'schedule_type': 'OFF',
            'intervals': intervals,
            'summary': {
                'valid_hours': 0,
                'overtime_before': 0,
                'overtime_after': 0,
                'offday_hours': total_hours,
                'late_minutes': 0,
                'early_leave_minutes': 0,
                'gaps_minutes': 0,
                'total_worked': total_hours
            }
        }
    
    @staticmethod
    def _analyze_workday(date, punches, schedule):
        """Analyze punches on a work day"""
        start_time = schedule['start_time']
        end_time = schedule['end_time']
        is_overnight = schedule.get('is_overnight', False)
        
        # Create schedule datetime objects
        schedule_start = TimeAnalyzer.parse_time(date, start_time)
        if is_overnight:
            schedule_end = TimeAnalyzer.parse_time(date, end_time, is_next_day=True)
        else:
            schedule_end = TimeAnalyzer.parse_time(date, end_time)
        
        # Pair up punches
        punch_pairs = TimeAnalyzer._pair_punches(date, punches, is_overnight)
        
        if not punch_pairs:
            return {
                'status': 'NO_VALID_PAIRS',
                'schedule_type': 'OVERNIGHT' if is_overnight else 'REGULAR',
                'intervals': [],
                'summary': {
                    'valid_hours': 0,
                    'overtime_before': 0,
                    'overtime_after': 0,
                    'offday_hours': 0,
                    'late_minutes': 0,
                    'early_leave_minutes': 0,
                    'gaps_minutes': 0,
                    'total_worked': 0
                }
            }
        
        intervals = []
        summary = {
            'valid_hours': 0,
            'overtime_before': 0,
            'overtime_after': 0,
            'offday_hours': 0,
            'late_minutes': 0,
            'early_leave_minutes': 0,
            'gaps_minutes': 0,
            'total_worked': 0
        }
        
        # Check for late arrival (first punch)
        first_in = punch_pairs[0][0]
        if first_in > schedule_start:
            late_minutes = (first_in - schedule_start).total_seconds() / 60
            summary['late_minutes'] = late_minutes
        
        # Check for early leave (last punch)
        last_out = punch_pairs[-1][1]
        if last_out < schedule_end:
            early_minutes = (schedule_end - last_out).total_seconds() / 60
            summary['early_leave_minutes'] = early_minutes
        
        # Analyze each punch pair
        for i, (in_time, out_time) in enumerate(punch_pairs):
            duration = TimeAnalyzer.calculate_duration(in_time, out_time)
            summary['total_worked'] += duration
            
            # Categorize the interval
            if out_time <= schedule_start:
                # Completely before schedule
                intervals.append({
                    'type': 'overtime_before',
                    'in_time': in_time.strftime('%H:%M'),
                    'out_time': out_time.strftime('%H:%M'),
                    'duration': duration,
                    'description': 'Overtime before shift'
                })
                summary['overtime_before'] += duration
                
            elif in_time >= schedule_end:
                # Completely after schedule
                intervals.append({
                    'type': 'overtime_after',
                    'in_time': in_time.strftime('%H:%M'),
                    'out_time': out_time.strftime('%H:%M'),
                    'duration': duration,
                    'description': 'Overtime after shift'
                })
                summary['overtime_after'] += duration
                
            else:
                # Overlaps with schedule - need to split
                TimeAnalyzer._split_interval(in_time, out_time, schedule_start, schedule_end, intervals, summary)
        
        # Calculate gaps between punches during scheduled time
        gaps_minutes = TimeAnalyzer._calculate_gaps(punch_pairs, schedule_start, schedule_end)
        summary['gaps_minutes'] = gaps_minutes
        
        return {
            'status': 'WORK_DAY',
            'schedule_type': 'OVERNIGHT' if is_overnight else 'REGULAR',
            'intervals': intervals,
            'summary': summary
        }
    
    @staticmethod
    def _pair_punches(date, punches, is_overnight=False):
        """Pair up in/out punches, handling overnight shifts"""
        pairs = []
        current_in = None
        
        # For overnight shifts, we need special sorting logic
        if is_overnight:
            # Sort by logical order for overnight shifts
            # Put evening punches first, then early morning punches
            def overnight_sort_key(punch):
                punch_type, time_str = punch
                hour = int(time_str.split(':')[0])
                # Evening hours (after 18:00) get priority 0, morning hours get priority 1
                priority = 0 if hour >= 18 else 1
                return (priority, time_str, punch_type)
            
            sorted_punches = sorted(punches, key=overnight_sort_key)
        else:
            # Normal sorting by time
            sorted_punches = sorted(punches, key=lambda x: x[1])
        
        for punch_type, time_str in sorted_punches:
            if punch_type == 'in':
                if current_in is None:
                    current_in = TimeAnalyzer.parse_time(date, time_str)
            elif punch_type == 'out':
                if current_in is not None:
                    out_time = TimeAnalyzer.parse_time(date, time_str)
                    
                    # Handle overnight shifts - check if out time should be next day
                    if is_overnight:
                        # If out time is earlier in the day than in time, it's next day
                        in_time_only = current_in.time()
                        out_time_only = out_time.time()
                        
                        if out_time_only <= in_time_only:
                            out_time = TimeAnalyzer.parse_time(date, time_str, is_next_day=True)
                    
                    pairs.append((current_in, out_time))
                    current_in = None
        
        return pairs
    
    @staticmethod
    def _split_interval(in_time, out_time, schedule_start, schedule_end, intervals, summary):
        """Split an interval that overlaps with schedule into components"""
        # Before schedule
        if in_time < schedule_start:
            before_end = min(out_time, schedule_start)
            before_duration = TimeAnalyzer.calculate_duration(in_time, before_end)
            if before_duration > 0:
                intervals.append({
                    'type': 'overtime_before',
                    'in_time': in_time.strftime('%H:%M'),
                    'out_time': before_end.strftime('%H:%M'),
                    'duration': before_duration,
                    'description': 'Overtime before shift'
                })
                summary['overtime_before'] += before_duration
        
        # During schedule
        valid_start = max(in_time, schedule_start)
        valid_end = min(out_time, schedule_end)
        if valid_start < valid_end:
            valid_duration = TimeAnalyzer.calculate_duration(valid_start, valid_end)
            intervals.append({
                'type': 'valid_work',
                'in_time': valid_start.strftime('%H:%M'),
                'out_time': valid_end.strftime('%H:%M'),
                'duration': valid_duration,
                'description': 'Valid work time'
            })
            summary['valid_hours'] += valid_duration
        
        # After schedule
        if out_time > schedule_end:
            after_start = max(in_time, schedule_end)
            after_duration = TimeAnalyzer.calculate_duration(after_start, out_time)
            if after_duration > 0:
                intervals.append({
                    'type': 'overtime_after',
                    'in_time': after_start.strftime('%H:%M'),
                    'out_time': out_time.strftime('%H:%M'),
                    'duration': after_duration,
                    'description': 'Overtime after shift'
                })
                summary['overtime_after'] += after_duration
    
    @staticmethod
    def _calculate_gaps(punch_pairs, schedule_start, schedule_end):
        """Calculate gaps between punches during scheduled time"""
        if len(punch_pairs) <= 1:
            return 0
        
        gaps_minutes = 0
        for i in range(len(punch_pairs) - 1):
            current_out = punch_pairs[i][1]
            next_in = punch_pairs[i + 1][0]
            
            # Only count gaps that are within scheduled time
            gap_start = max(current_out, schedule_start)
            gap_end = min(next_in, schedule_end)
            
            if gap_start < gap_end:
                gap_duration = (gap_end - gap_start).total_seconds() / 60
                gaps_minutes += gap_duration
        
        return gaps_minutes