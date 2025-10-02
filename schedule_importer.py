import csv
import io
from datetime import datetime, timedelta

class ScheduleImporter:
    """Handle CSV schedule imports"""
    
    @staticmethod
    def parse_csv_content(csv_content):
        """Parse CSV content and return schedule data"""
        schedules = []
        reader = csv.DictReader(io.StringIO(csv_content))
        
        for row in reader:
            # Expected columns: date, start_time, end_time (or OFF for off days)
            date = row.get('date', '').strip()
            start_time = row.get('start_time', '').strip()
            end_time = row.get('end_time', '').strip()
            
            if not date:
                continue
                
            # Validate date format
            try:
                datetime.strptime(date, '%Y-%m-%d')
            except ValueError:
                continue
            
            # Handle OFF days
            if start_time.upper() == 'OFF' or end_time.upper() == 'OFF':
                schedules.append({
                    'date': date,
                    'start_time': None,
                    'end_time': None,
                    'is_off_day': True
                })
            else:
                # Validate time format
                try:
                    datetime.strptime(start_time, '%H:%M')
                    datetime.strptime(end_time, '%H:%M')
                    schedules.append({
                        'date': date,
                        'start_time': start_time,
                        'end_time': end_time,
                        'is_off_day': False
                    })
                except ValueError:
                    continue
        
        return schedules
    
    @staticmethod
    def generate_sample_csv():
        """Generate a sample CSV for the current month"""
        today = datetime.now()
        start_of_month = today.replace(day=1)
        
        # Get next month to find end of current month
        if start_of_month.month == 12:
            next_month = start_of_month.replace(year=start_of_month.year + 1, month=1)
        else:
            next_month = start_of_month.replace(month=start_of_month.month + 1)
        
        end_of_month = next_month - timedelta(days=1)
        
        csv_content = "date,start_time,end_time\n"
        
        current_date = start_of_month
        while current_date <= end_of_month:
            date_str = current_date.strftime('%Y-%m-%d')
            weekday = current_date.weekday()  # 0=Monday, 6=Sunday
            
            if weekday == 5:  # Saturday
                csv_content += f"{date_str},OFF,OFF\n"
            elif weekday == 6:  # Sunday
                csv_content += f"{date_str},OFF,OFF\n"
            elif weekday == 0:  # Monday - night shift
                csv_content += f"{date_str},22:00,06:00\n"
            elif weekday == 1:  # Tuesday - early shift
                csv_content += f"{date_str},06:00,14:00\n"
            else:  # Regular day shift
                csv_content += f"{date_str},08:00,17:00\n"
            
            current_date += timedelta(days=1)
        
        return csv_content
    
    @staticmethod
    def generate_custom_csv(schedule_data):
        """Generate CSV from custom schedule data
        
        Args:
            schedule_data: List of tuples (date_str, start_time, end_time)
                          e.g., [('08-Sep', '23:00', '06:00'), ('09-Sep', 'OFF', 'OFF')]
        """
        csv_content = "date,start_time,end_time\n"
        
        for date_str, start_time, end_time in schedule_data:
            # Convert date format from "08-Sep" to "2025-09-08"
            try:
                # Parse the input date format
                if '-' in date_str:
                    day_part, month_part = date_str.split('-')
                    
                    # Convert month abbreviation to number
                    month_map = {
                        'Jan': '01', 'Feb': '02', 'Mar': '03', 'Apr': '04',
                        'May': '05', 'Jun': '06', 'Jul': '07', 'Aug': '08',
                        'Sep': '09', 'Oct': '10', 'Nov': '11', 'Dec': '12'
                    }
                    
                    if month_part in month_map:
                        # Assume current year if not specified
                        year = datetime.now().year
                        month_num = month_map[month_part]
                        day_num = day_part.zfill(2)
                        
                        formatted_date = f"{year}-{month_num}-{day_num}"
                        csv_content += f"{formatted_date},{start_time},{end_time}\n"
                    else:
                        # If we can't parse, use as-is
                        csv_content += f"{date_str},{start_time},{end_time}\n"
                else:
                    # Already in correct format or unknown format
                    csv_content += f"{date_str},{start_time},{end_time}\n"
                    
            except Exception:
                # If parsing fails, use as-is
                csv_content += f"{date_str},{start_time},{end_time}\n"
        
        return csv_content