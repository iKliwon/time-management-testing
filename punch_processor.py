"""
Punch Processor - Follows the flowchart logic for real-time punch analysis
Processes punch events immediately and stores results in database
"""

from datetime import datetime, timedelta
from typing import List, Tuple, Dict, Optional

class PunchProcessor:
    """Processes punch events according to the flowchart logic"""
    
    def __init__(self, db):
        self.db = db
        self.temp_in = {}  # Store temporary IN punches by employee
    
    def process_punch_event(self, date: str, punch_type: str, punch_time: str, employee_id: str = 'default'):
        """
        Process a new punch event following the flowchart logic with duplicate handling
        
        Args:
            date: Date of punch (YYYY-MM-DD)
            punch_type: 'in' or 'out'
            punch_time: Time of punch (HH:MM)
            employee_id: Employee identifier
        """
        print(f"Processing punch: {date} {punch_type} {punch_time}")
        
        if punch_type == 'in':
            # Check for existing unpaired IN punch
            if employee_id in self.temp_in:
                existing_date, existing_time = self.temp_in[employee_id]
                
                # Check if it's a duplicate (within 5 minutes)
                if self._are_duplicate_punches(existing_date, existing_time, date, punch_time):
                    print(f"Duplicate IN detected. Keeping first: {existing_time}, ignoring: {punch_time}")
                    return
                
                # Handle large gap CI punches
                gap_minutes = self._calculate_gap_minutes(existing_date, existing_time, date, punch_time)
                print(f"Gap between IN punches: {gap_minutes:.1f} minutes")
                
                if 5 <= gap_minutes <= 60:
                    # AUTO-PAIR: Insert automatic CO before new CI
                    auto_co_time = self._calculate_auto_co_time(existing_date, existing_time, date, punch_time)
                    print(f"Auto-pairing: Creating CO at {auto_co_time} before new IN")
                    
                    # Process the auto CO
                    interval = self._form_interval(existing_date, existing_time, existing_date, auto_co_time)
                    self._process_interval_with_schedule_analysis(interval, employee_id)
                    
                elif gap_minutes > 60:
                    # FLAG FOR REVIEW: Large gap needs manual attention
                    print(f"⚠️  LARGE GAP DETECTED: {gap_minutes:.1f} minutes between IN punches")
                    print(f"   Previous IN: {existing_date} {existing_time}")
                    print(f"   New IN: {date} {punch_time}")
                    print(f"   ACTION NEEDED: Manual review recommended")
                    
                    # For now, auto-pair but log the issue
                    auto_co_time = self._calculate_auto_co_time(existing_date, existing_time, date, punch_time)
                    print(f"   Auto-pairing with CO at {auto_co_time} (review recommended)")
                    
                    interval = self._form_interval(existing_date, existing_time, existing_date, auto_co_time)
                    self._process_interval_with_schedule_analysis(interval, employee_id)
            
            # Store new temporary IN
            self.temp_in[employee_id] = (date, punch_time)
            print(f"Stored temp IN: {date} {punch_time}")
            return
        
        if punch_type == 'out':
            # Pair with last IN
            if employee_id not in self.temp_in:
                print(f"Warning: OUT punch {date} {punch_time} has no matching IN")
                return
            
            in_date, in_time = self.temp_in.pop(employee_id)
            
            # Form interval
            interval = self._form_interval(in_date, in_time, date, punch_time)
            print(f"Formed interval: {interval}")
            
            # Merge with existing intervals and analyze
            self._process_interval_with_schedule_analysis(interval, employee_id)
    
    def _are_duplicate_punches(self, date1: str, time1: str, date2: str, time2: str, threshold_minutes: int = 5) -> bool:
        """
        Check if two punches are duplicates within a time threshold
        
        Args:
            date1, time1: First punch
            date2, time2: Second punch  
            threshold_minutes: Maximum time difference to consider duplicates
            
        Returns:
            True if punches are within threshold (duplicates)
        """
        try:
            dt1 = datetime.strptime(f"{date1} {time1}", "%Y-%m-%d %H:%M")
            dt2 = datetime.strptime(f"{date2} {time2}", "%Y-%m-%d %H:%M")
            
            time_diff_minutes = abs((dt2 - dt1).total_seconds()) / 60
            return time_diff_minutes <= threshold_minutes
            
        except ValueError:
            return False
    
    def _is_duplicate_out_punch(self, in_date: str, in_time: str, out_date: str, out_time: str, employee_id: str, threshold_minutes: int = 5) -> bool:
        """
        Check if an OUT punch is a duplicate of a recently processed interval
        
        Args:
            in_date, in_time: Current temp IN
            out_date, out_time: Current OUT punch
            employee_id: Employee identifier
            threshold_minutes: Time threshold for duplicate detection
            
        Returns:
            True if this OUT punch would create a duplicate interval
        """
        # Get recent intervals for this employee (last 24 hours)
        try:
            recent_intervals = self.db.get_recent_punch_intervals(employee_id, hours_back=24)
            
            for interval_data in recent_intervals:
                _, _, existing_in_time, existing_out_time, _, _, _ = interval_data
                
                # Check if this would create a similar interval
                if (self._are_duplicate_punches(in_date, in_time, in_date, existing_in_time, threshold_minutes) and
                    self._are_duplicate_punches(out_date, out_time, out_date, existing_out_time, threshold_minutes)):
                    return True
                    
        except Exception as e:
            print(f"Error checking duplicate OUT: {e}")
            
        return False
    
    def _calculate_gap_minutes(self, date1: str, time1: str, date2: str, time2: str) -> float:
        """Calculate the gap in minutes between two punch times"""
        try:
            dt1 = datetime.strptime(f"{date1} {time1}", "%Y-%m-%d %H:%M")
            dt2 = datetime.strptime(f"{date2} {time2}", "%Y-%m-%d %H:%M")
            
            # Handle cross-day scenarios
            if dt2 < dt1:
                dt2 += timedelta(days=1)
            
            gap_seconds = (dt2 - dt1).total_seconds()
            return gap_seconds / 60
            
        except ValueError:
            return 0
    
    def _calculate_auto_co_time(self, in_date: str, in_time: str, next_in_date: str, next_in_time: str) -> str:
        """
        Calculate automatic CO time before a new IN punch
        Strategy: Place CO 1 minute before the new IN punch
        """
        try:
            next_dt = datetime.strptime(f"{next_in_date} {next_in_time}", "%Y-%m-%d %H:%M")
            auto_co_dt = next_dt - timedelta(minutes=1)
            return auto_co_dt.strftime("%H:%M")
        except ValueError:
            # Fallback: use the new IN time minus 1 minute
            try:
                next_time_obj = datetime.strptime(next_in_time, "%H:%M")
                auto_co_obj = next_time_obj - timedelta(minutes=1)
                return auto_co_obj.strftime("%H:%M")
            except:
                return next_in_time  # Last resort
    
    def _form_interval(self, in_date: str, in_time: str, out_date: str, out_time: str) -> Dict:
        """Form a punch interval from IN and OUT events"""
        in_dt = datetime.strptime(f"{in_date} {in_time}", "%Y-%m-%d %H:%M")
        out_dt = datetime.strptime(f"{out_date} {out_time}", "%Y-%m-%d %H:%M")
        
        # Handle cross-day punches
        if out_dt < in_dt:
            out_dt += timedelta(days=1)
        
        duration_hours = (out_dt - in_dt).total_seconds() / 3600
        
        return {
            'in_date': in_date,
            'in_time': in_time,
            'out_date': out_date, 
            'out_time': out_time,
            'in_datetime': in_dt,
            'out_datetime': out_dt,
            'duration_hours': duration_hours
        }
    
    def _process_interval_with_schedule_analysis(self, interval: Dict, employee_id: str):
        """
        Process interval against schedule(s) and store results
        Following the flowchart logic for schedule comparison
        """
        in_date = interval['in_date']
        out_date = interval['out_date']
        
        # Determine the primary date this interval belongs to
        primary_date = self._determine_primary_date_for_interval(interval)
        primary_schedule = self.db.get_schedule(primary_date)
        
        print(f"   Primary date for interval: {primary_date}")
        
        if not primary_schedule or primary_schedule.get('is_off_day'):
            # No schedule or OFF day - mark as offday work belonging to primary date
            self._store_interval(primary_date, interval, 'offday_work', primary_date, employee_id)
        else:
            # Compare with primary schedule only
            self._compare_interval_with_schedule(primary_date, interval, primary_schedule, employee_id)
        
        # Update daily summary for primary date with original punch times
        self._update_daily_summary_with_punch_times(primary_date, interval['in_time'], interval['out_time'], employee_id)
    
    def _get_affected_dates(self, in_date: str, out_date: str) -> List[str]:
        """Get all dates affected by this interval"""
        dates = [in_date]
        if out_date != in_date:
            dates.append(out_date)
        
        # Add any dates in between for long intervals
        in_dt = datetime.strptime(in_date, "%Y-%m-%d")
        out_dt = datetime.strptime(out_date, "%Y-%m-%d")
        
        current_dt = in_dt + timedelta(days=1)
        while current_dt < out_dt:
            dates.append(current_dt.strftime("%Y-%m-%d"))
            current_dt += timedelta(days=1)
        
        return sorted(set(dates))
    
    def _compare_interval_with_schedule(self, date: str, interval: Dict, schedule: Dict, employee_id: str):
        """Compare punch interval with schedule and categorize"""
        
        # Parse schedule times
        schedule_start = self._parse_schedule_time(date, schedule['start_time'])
        schedule_end = self._parse_schedule_time(date, schedule['end_time'])
        
        # Handle overnight schedules
        if schedule.get('is_overnight') and schedule_end < schedule_start:
            schedule_end += timedelta(days=1)
        
        interval_start = interval['in_datetime']
        interval_end = interval['out_datetime']
        
        # Determine which date this interval logically belongs to
        belongs_to_date = self._determine_belongs_to_date(interval, schedule, date)
        
        # Compare interval with schedule boundaries
        if interval_end <= schedule_start:
            # Completely before schedule - Overtime Before
            self._store_interval(date, interval, 'overtime_before', belongs_to_date, employee_id)
            
        elif interval_start >= schedule_end:
            # Completely after schedule - Overtime After  
            self._store_interval(date, interval, 'overtime_after', belongs_to_date, employee_id)
            
        else:
            # Overlaps with schedule - need to split
            self._split_overlapping_interval(date, interval, schedule_start, schedule_end, belongs_to_date, employee_id)
    
    def _split_overlapping_interval(self, date: str, interval: Dict, schedule_start: datetime, schedule_end: datetime, belongs_to_date: str, employee_id: str):
        """Split interval that overlaps with schedule into components"""
        
        interval_start = interval['in_datetime']
        interval_end = interval['out_datetime']
        
        # Before schedule part
        if interval_start < schedule_start:
            before_end = min(interval_end, schedule_start)
            before_duration = (before_end - interval_start).total_seconds() / 3600
            
            if before_duration > 0:
                before_interval = {
                    'in_time': interval_start.strftime('%H:%M'),
                    'out_time': before_end.strftime('%H:%M'),
                    'duration_hours': before_duration
                }
                self._store_interval(date, before_interval, 'overtime_before', belongs_to_date, employee_id)
        
        # During schedule part (Valid Work)
        valid_start = max(interval_start, schedule_start)
        valid_end = min(interval_end, schedule_end)
        
        if valid_start < valid_end:
            valid_duration = (valid_end - valid_start).total_seconds() / 3600
            valid_interval = {
                'in_time': valid_start.strftime('%H:%M'),
                'out_time': valid_end.strftime('%H:%M'),
                'duration_hours': valid_duration
            }
            self._store_interval(date, valid_interval, 'valid_work', belongs_to_date, employee_id)
        
        # After schedule part
        if interval_end > schedule_end:
            after_start = max(interval_start, schedule_end)
            after_duration = (interval_end - after_start).total_seconds() / 3600
            
            if after_duration > 0:
                after_interval = {
                    'in_time': after_start.strftime('%H:%M'),
                    'out_time': interval_end.strftime('%H:%M'),
                    'duration_hours': after_duration
                }
                self._store_interval(date, after_interval, 'overtime_after', belongs_to_date, employee_id)
    
    def _process_offday_interval(self, date: str, interval: Dict, employee_id: str):
        """Process interval for OFF day or no schedule"""
        belongs_to_date = date  # Off-day work belongs to the off day
        self._store_interval(date, interval, 'offday_work', belongs_to_date, employee_id)
    
    def _store_interval(self, date: str, interval: Dict, interval_type: str, belongs_to_date: str, employee_id: str):
        """Store processed interval in database"""
        
        # Handle different interval formats
        if 'in_time' in interval:
            in_time = interval['in_time']
            out_time = interval['out_time']
            duration = interval['duration_hours']
        else:
            in_time = interval['in_datetime'].strftime('%H:%M')
            out_time = interval['out_datetime'].strftime('%H:%M')
            duration = interval['duration_hours']
        
        self.db.add_punch_interval(
            date=date,
            in_time=in_time,
            out_time=out_time,
            interval_type=interval_type,
            duration_hours=duration,
            belongs_to_date=belongs_to_date,
            employee_id=employee_id
        )
        
        print(f"Stored interval: {date} {in_time}-{out_time} ({interval_type}, belongs to {belongs_to_date})")
    
    def _determine_primary_date_for_interval(self, interval: Dict) -> str:
        """Determine the primary date this interval belongs to"""
        
        in_date = interval['in_date']
        out_date = interval['out_date']
        
        # Check if the IN date has an overnight schedule
        in_schedule = self.db.get_schedule(in_date)
        if in_schedule and in_schedule.get('is_overnight'):
            # For overnight schedules, the interval belongs to the shift start date
            return in_date
        
        # Check if the OUT date has a regular schedule that the IN time overlaps
        out_schedule = self.db.get_schedule(out_date)
        if out_schedule and not out_schedule.get('is_overnight') and not out_schedule.get('is_off_day'):
            # Check if the interval starts before the OUT date's schedule
            schedule_start = self._parse_schedule_time(out_date, out_schedule['start_time'])
            if interval['in_datetime'] < schedule_start:
                # Interval started before the OUT date's schedule, so it likely belongs to IN date
                return in_date
        
        # Default: belongs to the IN date
        return in_date
    
    def _determine_belongs_to_date(self, interval: Dict, schedule: Dict, date: str) -> str:
        """Determine which date this interval logically belongs to"""
        
        # For overnight schedules, intervals belong to the shift start date
        if schedule.get('is_overnight'):
            return date
        
        # For regular schedules, intervals belong to the schedule date
        return date
    
    def _parse_schedule_time(self, date: str, time_str: str) -> datetime:
        """Parse schedule time for a given date"""
        base_date = datetime.strptime(date, "%Y-%m-%d")
        time_obj = datetime.strptime(time_str, "%H:%M").time()
        return datetime.combine(base_date.date(), time_obj)
    
    def _update_daily_summary_for_date(self, date: str, employee_id: str):
        """Update daily summary after processing intervals"""
        
        # Get all intervals that belong to this date logically
        intervals = self.db.get_punch_intervals(date, employee_id)
        
        # Calculate summary data
        summary = {
            'actual_clock_in': None,
            'actual_clock_out': None,
            'valid_hours': 0,
            'overtime_before': 0,
            'overtime_after': 0,
            'offday_hours': 0,
            'total_worked': 0
        }
        
        # Get schedule info
        schedule = self.db.get_schedule(date)
        if schedule and not schedule.get('is_off_day'):
            summary['scheduled_start'] = schedule['start_time']
            summary['scheduled_end'] = schedule['end_time']
        
        # Process intervals that belong to this date
        all_work_times = []  # Track all work times across intervals
        
        for in_time, out_time, interval_type, duration, belongs_to in intervals:
            if belongs_to == date:  # Only count intervals that belong to this date
                summary['total_worked'] += duration
                
                # Collect all work times to find true earliest/latest
                all_work_times.append(in_time)
                all_work_times.append(out_time)
                
                # Accumulate by type
                if interval_type == 'valid_work':
                    summary['valid_hours'] += duration
                elif interval_type == 'overtime_before':
                    summary['overtime_before'] += duration
                elif interval_type == 'overtime_after':
                    summary['overtime_after'] += duration
                elif interval_type == 'offday_work':
                    summary['offday_hours'] += duration
        
        # Set actual clock in/out times from all work times
        if all_work_times:
            # Convert times to datetime for comparison, handling cross-day times
            time_objects = []
            for time_str in all_work_times:
                try:
                    # Try parsing as regular time on the date
                    dt = datetime.strptime(f"{date} {time_str}", "%Y-%m-%d %H:%M")
                    time_objects.append((dt, time_str))
                except:
                    # Handle cross-day times - if time is very early, it might be next day
                    hour = int(time_str.split(':')[0])
                    if hour < 12:  # Assume times before noon might be next day
                        next_date = (datetime.strptime(date, "%Y-%m-%d") + timedelta(days=1)).strftime("%Y-%m-%d")
                        dt = datetime.strptime(f"{next_date} {time_str}", "%Y-%m-%d %H:%M")
                        time_objects.append((dt, time_str))
                    else:
                        dt = datetime.strptime(f"{date} {time_str}", "%Y-%m-%d %H:%M")
                        time_objects.append((dt, time_str))
            
            # Sort by datetime and get earliest/latest
            time_objects.sort(key=lambda x: x[0])
            summary['actual_clock_in'] = time_objects[0][1]   # Earliest time
            summary['actual_clock_out'] = time_objects[-1][1]  # Latest time
        
        # Store summary
        self.db.update_daily_summary(date, summary, employee_id)
        print(f"Updated daily summary for {date}: {summary}")
    
    def _update_daily_summary_with_punch_times(self, date: str, original_in_time: str, original_out_time: str, employee_id: str):
        """Update daily summary with original punch times"""
        
        # Get intervals for calculating work type totals
        intervals = self.db.get_punch_intervals(date, employee_id)
        
        # Calculate summary data
        summary = {
            'actual_clock_in': original_in_time,
            'actual_clock_out': original_out_time,
            'valid_hours': 0,
            'overtime_before': 0,
            'overtime_after': 0,
            'offday_hours': 0,
            'total_worked': 0
        }
        
        # Get schedule info
        schedule = self.db.get_schedule(date)
        if schedule and not schedule.get('is_off_day'):
            summary['scheduled_start'] = schedule['start_time']
            summary['scheduled_end'] = schedule['end_time']
        
        # Process intervals that belong to this date
        for in_time, out_time, interval_type, duration, belongs_to in intervals:
            if belongs_to == date:  # Only count intervals that belong to this date
                summary['total_worked'] += duration
                
                # Accumulate by type
                if interval_type == 'valid_work':
                    summary['valid_hours'] += duration
                elif interval_type == 'overtime_before':
                    summary['overtime_before'] += duration
                elif interval_type == 'overtime_after':
                    summary['overtime_after'] += duration
                elif interval_type == 'offday_work':
                    summary['offday_hours'] += duration
        
        # Store summary
        self.db.update_daily_summary(date, summary, employee_id)
        print(f"Updated daily summary for {date}: {summary}")