from datetime import datetime, timedelta

class CrossDayTimeAnalyzer:
    """Enhanced time analyzer that handles cross-day punches for overnight shifts"""
    
    # Configurable parameters for consecutive shift detection
    CONSECUTIVE_SHIFT_WINDOW_HOURS = 4  # Hours after previous shift end to consider as continuation
    NORMAL_SCHEDULE_GAP_HOURS = 8  # Expected gap between schedules
    
    @staticmethod
    def analyze_cross_day_shift(date, db, schedule):
        """
        Analyze punches across days for overnight shifts
        
        Args:
            date: The start date of the shift (e.g., "2025-09-08")
            db: Database instance to get punches from multiple days
            schedule: Schedule information for the start date
        """
        if not schedule or schedule.get('is_off_day'):
            # Regular single-day analysis for off days
            punches = db.get_punches(date)
            return CrossDayTimeAnalyzer._analyze_single_day(date, punches, schedule)
        
        is_overnight = schedule.get('is_overnight', False)
        
        if not is_overnight:
            # Apply consecutive shift rule even for non-overnight shifts
            punches_raw = db.get_punches(date)
            punches, overtime_for_previous = CrossDayTimeAnalyzer._apply_consecutive_shift_rule(
                date, db, punches_raw, schedule
            )
            
            # Get regular single-day analysis
            result = CrossDayTimeAnalyzer._analyze_single_day(date, punches, schedule)
            
            # Add overtime from previous shift if any
            if overtime_for_previous:
                CrossDayTimeAnalyzer._add_overtime_for_previous(result, overtime_for_previous, date)
            
            return result
        
        # Cross-day analysis for overnight shifts
        return CrossDayTimeAnalyzer._analyze_overnight_shift(date, db, schedule)
    
    @staticmethod
    def _analyze_overnight_shift(shift_start_date, db, schedule):
        """Analyze overnight shift that may span two days"""
        
        # Get punches from both days
        start_date_obj = datetime.strptime(shift_start_date, "%Y-%m-%d")
        end_date_obj = start_date_obj + timedelta(days=1)
        end_date_str = end_date_obj.strftime("%Y-%m-%d")
        
        start_day_punches_raw = db.get_punches(shift_start_date)
        end_day_punches_raw = db.get_punches(end_date_str)
        
        # Apply consecutive shift rule for start day punches (they might belong to previous day)
        start_day_punches, _ = CrossDayTimeAnalyzer._apply_consecutive_shift_rule(
            shift_start_date, db, start_day_punches_raw, schedule
        )
        
        # Apply consecutive shift rule for end day punches (they might belong to current shift)
        end_day_schedule = db.get_schedule(end_date_str)
        end_day_punches, overtime_for_previous = CrossDayTimeAnalyzer._apply_consecutive_shift_rule(
            end_date_str, db, end_day_punches_raw, end_day_schedule
        )
        
        # Combine and process punches
        all_punches = []
        
        # Add start day punches
        for punch_type, punch_time in start_day_punches:
            punch_dt = CrossDayTimeAnalyzer._parse_time(shift_start_date, punch_time)
            all_punches.append((punch_type, punch_dt, shift_start_date))
        
        # Add end day punches (mark as next day)
        for punch_type, punch_time in end_day_punches:
            punch_dt = CrossDayTimeAnalyzer._parse_time(end_date_str, punch_time)
            all_punches.append((punch_type, punch_dt, end_date_str))
        
        # Sort all punches by datetime
        all_punches.sort(key=lambda x: x[1])
        
        # Create schedule boundaries
        schedule_start = CrossDayTimeAnalyzer._parse_time(shift_start_date, schedule['start_time'])
        schedule_end = CrossDayTimeAnalyzer._parse_time(end_date_str, schedule['end_time'])
        
        # Pair up punches
        punch_pairs = CrossDayTimeAnalyzer._pair_cross_day_punches(all_punches)
        
        if not punch_pairs:
            return {
                'status': 'NO_VALID_PAIRS',
                'schedule_type': 'OVERNIGHT',
                'shift_dates': [shift_start_date, end_date_str],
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
        
        # Analyze each punch pair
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
        for in_time, out_time in punch_pairs:
            duration = CrossDayTimeAnalyzer._calculate_duration(in_time, out_time)
            summary['total_worked'] += duration
            
            # Categorize the interval
            if out_time <= schedule_start:
                # Completely before schedule
                intervals.append({
                    'type': 'overtime_before',
                    'in_time': in_time.strftime('%m-%d %H:%M'),
                    'out_time': out_time.strftime('%m-%d %H:%M'),
                    'duration': duration,
                    'description': 'Overtime before shift'
                })
                summary['overtime_before'] += duration
                
            elif in_time >= schedule_end:
                # Completely after schedule
                intervals.append({
                    'type': 'overtime_after',
                    'in_time': in_time.strftime('%m-%d %H:%M'),
                    'out_time': out_time.strftime('%m-%d %H:%M'),
                    'duration': duration,
                    'description': 'Overtime after shift'
                })
                summary['overtime_after'] += duration
                
            else:
                # Overlaps with schedule - need to split
                CrossDayTimeAnalyzer._split_cross_day_interval(
                    in_time, out_time, schedule_start, schedule_end, intervals, summary
                )
        
        # Add overtime intervals from consecutive shift rule
        for ot_interval in overtime_for_previous:
            in_time_str = ot_interval['in_time']
            out_time_str = ot_interval['out_time']
            
            # Parse times for the end date (where the overtime occurred)
            ot_in_time = CrossDayTimeAnalyzer._parse_time(end_date_str, in_time_str)
            ot_out_time = CrossDayTimeAnalyzer._parse_time(end_date_str, out_time_str)
            ot_duration = CrossDayTimeAnalyzer._calculate_duration(ot_in_time, ot_out_time)
            
            if ot_duration > 0:
                intervals.append({
                    'type': 'overtime_after',
                    'in_time': ot_in_time.strftime('%m-%d %H:%M'),
                    'out_time': ot_out_time.strftime('%m-%d %H:%M'),
                    'duration': ot_duration,
                    'description': f'Overtime after shift (consecutive shift rule)',
                    'consecutive_shift_rule': True
                })
                summary['overtime_after'] += ot_duration
                summary['total_worked'] += ot_duration
        
        return {
            'status': 'OVERNIGHT_SHIFT',
            'schedule_type': 'OVERNIGHT',
            'shift_dates': [shift_start_date, end_date_str],
            'intervals': intervals,
            'summary': summary
        }
    
    @staticmethod
    def _pair_cross_day_punches(all_punches):
        """Pair up punches that may span across days"""
        pairs = []
        current_in = None
        
        for punch_type, punch_dt, punch_date in all_punches:
            if punch_type == 'in':
                if current_in is None:
                    current_in = punch_dt
            elif punch_type == 'out':
                if current_in is not None:
                    pairs.append((current_in, punch_dt))
                    current_in = None
        
        return pairs
    
    @staticmethod
    def _split_cross_day_interval(in_time, out_time, schedule_start, schedule_end, intervals, summary):
        """Split an interval that overlaps with schedule into components"""
        # Before schedule
        if in_time < schedule_start:
            before_end = min(out_time, schedule_start)
            before_duration = CrossDayTimeAnalyzer._calculate_duration(in_time, before_end)
            if before_duration > 0:
                intervals.append({
                    'type': 'overtime_before',
                    'in_time': in_time.strftime('%m-%d %H:%M'),
                    'out_time': before_end.strftime('%m-%d %H:%M'),
                    'duration': before_duration,
                    'description': 'Overtime before shift'
                })
                summary['overtime_before'] += before_duration
        
        # During schedule
        valid_start = max(in_time, schedule_start)
        valid_end = min(out_time, schedule_end)
        if valid_start < valid_end:
            valid_duration = CrossDayTimeAnalyzer._calculate_duration(valid_start, valid_end)
            intervals.append({
                'type': 'valid_work',
                'in_time': valid_start.strftime('%m-%d %H:%M'),
                'out_time': valid_end.strftime('%m-%d %H:%M'),
                'duration': valid_duration,
                'description': 'Valid work time'
            })
            summary['valid_hours'] += valid_duration
        
        # After schedule
        if out_time > schedule_end:
            after_start = max(in_time, schedule_end)
            after_duration = CrossDayTimeAnalyzer._calculate_duration(after_start, out_time)
            if after_duration > 0:
                intervals.append({
                    'type': 'overtime_after',
                    'in_time': after_start.strftime('%m-%d %H:%M'),
                    'out_time': out_time.strftime('%m-%d %H:%M'),
                    'duration': after_duration,
                    'description': 'Overtime after shift'
                })
                summary['overtime_after'] += after_duration
    
    @staticmethod
    def _detect_previous_overnight_shift(current_date, db):
        """
        Detect if there's a previous overnight shift that might connect with current punches
        
        Args:
            current_date: Date string (YYYY-MM-DD) to check for previous shift
            db: Database instance
            
        Returns:
            Dict with previous shift info or None
        """
        # Check previous day for overnight schedule
        current_date_obj = datetime.strptime(current_date, "%Y-%m-%d")
        prev_date_obj = current_date_obj - timedelta(days=1)
        prev_date_str = prev_date_obj.strftime("%Y-%m-%d")
        
        prev_schedule = db.get_schedule(prev_date_str)
        if not prev_schedule or not prev_schedule.get('is_overnight'):
            return None
            
        # Calculate when previous overnight shift ended
        prev_end_time = prev_schedule.get('end_time')
        prev_shift_end = CrossDayTimeAnalyzer._parse_time(current_date, prev_end_time)
        
        return {
            'date': prev_date_str,
            'schedule': prev_schedule,
            'shift_end_time': prev_shift_end,
            'end_time_str': prev_end_time
        }
    
    @staticmethod
    def _apply_consecutive_shift_rule(current_date, db, punches, current_schedule):
        """
        Apply 4-hour rule: if clock-in within 4h of previous shift end,
        attribute work to previous shift as 'overtime after'
        
        Args:
            current_date: Current date being analyzed
            db: Database instance  
            punches: Punches for current date
            current_schedule: Schedule for current date
            
        Returns:
            Tuple: (filtered_punches_for_current, overtime_for_previous)
        """
        prev_shift = CrossDayTimeAnalyzer._detect_previous_overnight_shift(current_date, db)
        if not prev_shift:
            return punches, []
            
        current_punches = []
        overtime_for_previous = []
        
        # Check if current day has its own schedule
        has_current_schedule = current_schedule and not current_schedule.get('is_off_day')
        current_shift_start = None
        
        if has_current_schedule:
            start_time_str = current_schedule.get('start_time')
            if start_time_str:
                current_shift_start = CrossDayTimeAnalyzer._parse_time(current_date, start_time_str)
            else:
                # If no start time is defined, we can't determine the current shift start
                has_current_schedule = False
        
        prev_shift_end = prev_shift['shift_end_time']
        consecutive_window_end = prev_shift_end + timedelta(hours=CrossDayTimeAnalyzer.CONSECUTIVE_SHIFT_WINDOW_HOURS)
        
        i = 0
        while i < len(punches):
            punch_type, punch_time_str = punches[i]
            punch_time = CrossDayTimeAnalyzer._parse_time(current_date, punch_time_str)
            
            # Rule 1: If punch is within 4 hours of previous shift end
            within_consecutive_window = punch_time <= consecutive_window_end
            
            # Rule 2: If current day has schedule, check if punch is within 4 hours of current schedule start
            within_current_schedule_window = False
            if has_current_schedule and current_shift_start:
                schedule_window_start = current_shift_start - timedelta(hours=CrossDayTimeAnalyzer.CONSECUTIVE_SHIFT_WINDOW_HOURS)
                within_current_schedule_window = punch_time >= schedule_window_start
            
            # Special handling for 'out' punches that might complete an overnight shift
            if punch_type == 'out' and within_consecutive_window:
                # Check if this completes an overnight shift vs standalone overtime
                # If there's a matching 'in' punch from previous day, keep the pair but note overtime
                if not within_current_schedule_window:
                    # Don't move the punch, but note that part of it may be overtime
                    # The interval splitting will handle the overtime classification
                    current_punches.append(punches[i])
                    i += 1
                    continue
            
            # Apply the rule for 'in' punches: if within previous window AND not within current schedule window
            if punch_type == 'in' and within_consecutive_window and not within_current_schedule_window:
                # This punch belongs to previous shift as overtime
                if i + 1 < len(punches) and punches[i + 1][0] == 'out':
                    # Complete in-out pair within consecutive window
                    out_punch_time_str = punches[i + 1][1]
                    out_punch_time = CrossDayTimeAnalyzer._parse_time(current_date, out_punch_time_str)
                    
                    # Check if out punch is also not within current schedule window
                    out_within_current_schedule = False
                    if has_current_schedule and current_shift_start:
                        schedule_window_start = current_shift_start - timedelta(hours=CrossDayTimeAnalyzer.CONSECUTIVE_SHIFT_WINDOW_HOURS)
                        out_within_current_schedule = out_punch_time >= schedule_window_start
                    
                    if not out_within_current_schedule:
                        # Move entire pair to previous shift
                        overtime_for_previous.append({
                            'in_time': punch_time_str,
                            'out_time': out_punch_time_str,
                            'type': 'overtime_after_consecutive'
                        })
                        i += 2  # Skip both punches
                        continue
            
            # Punch belongs to current day
            current_punches.append(punches[i])
            i += 1
            
        return current_punches, overtime_for_previous

    @staticmethod
    def _add_overtime_for_previous(result, overtime_for_previous, date):
        """Add overtime intervals from consecutive shift rule to analysis result"""
        if not overtime_for_previous:
            return
            
        for ot_interval in overtime_for_previous:
            in_time_str = ot_interval['in_time']
            out_time_str = ot_interval['out_time']
            
            # Parse times for the current date
            ot_in_time = CrossDayTimeAnalyzer._parse_time(date, in_time_str)
            ot_out_time = CrossDayTimeAnalyzer._parse_time(date, out_time_str)
            ot_duration = CrossDayTimeAnalyzer._calculate_duration(ot_in_time, ot_out_time)
            
            if ot_duration > 0:
                result['intervals'].append({
                    'type': 'overtime_after',
                    'in_time': ot_in_time.strftime('%m-%d %H:%M'),
                    'out_time': ot_out_time.strftime('%m-%d %H:%M'),
                    'duration': ot_duration,
                    'description': f'Overtime after previous shift (consecutive shift rule)',
                    'consecutive_shift_rule': True
                })
                result['summary']['overtime_after'] += ot_duration
                result['summary']['total_worked'] += ot_duration

    @staticmethod
    def _analyze_single_day(date, punches, schedule):
        """Fall back to single day analysis for non-overnight shifts"""
        from time_analyzer import TimeAnalyzer
        return TimeAnalyzer.analyze_day_comprehensive(date, punches, schedule)
    
    @staticmethod 
    def _parse_time(date_str, time_str):
        """Parse time string and return datetime object"""
        base_date = datetime.strptime(date_str, "%Y-%m-%d")
        time_obj = datetime.strptime(time_str, "%H:%M").time()
        return datetime.combine(base_date.date(), time_obj)
    
    @staticmethod
    def _calculate_duration(start_dt, end_dt):
        """Calculate duration in hours between two datetime objects"""
        if end_dt <= start_dt:
            return 0
        return (end_dt - start_dt).total_seconds() / 3600