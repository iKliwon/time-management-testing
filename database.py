import sqlite3
import os
from datetime import datetime, timedelta

class TimeDatabase:
    def __init__(self, db_path=None):
        # OpenShift compatibility: Use data directory for persistent storage
        if db_path is None:
            data_dir = os.getenv('DATA_DIR', '/app/data')
            os.makedirs(data_dir, exist_ok=True)
            db_path = os.path.join(data_dir, 'time_management.db')
        
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize the database with required tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Schedules table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS schedules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT UNIQUE NOT NULL,
                start_time TEXT,
                end_time TEXT,
                is_off_day BOOLEAN DEFAULT FALSE,
                is_overnight BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Punches table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS punches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                punch_type TEXT NOT NULL CHECK (punch_type IN ('in', 'out')),
                punch_time TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Processed punch intervals table (stores actual work periods after analysis)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS punch_intervals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                employee_id TEXT DEFAULT 'default',
                in_time TEXT NOT NULL,
                out_time TEXT NOT NULL,
                interval_type TEXT NOT NULL,  -- 'valid_work', 'overtime_before', 'overtime_after', 'offday_work'
                duration_hours REAL NOT NULL,
                belongs_to_date TEXT NOT NULL,  -- which date this interval logically belongs to
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Daily summary table (aggregated results for quick reporting)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS daily_summary (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                employee_id TEXT DEFAULT 'default',
                actual_clock_in TEXT,  -- actual start of work for this date
                actual_clock_out TEXT, -- actual end of work for this date
                scheduled_start TEXT,
                scheduled_end TEXT,
                valid_hours REAL DEFAULT 0,
                overtime_before REAL DEFAULT 0,
                overtime_after REAL DEFAULT 0,
                offday_hours REAL DEFAULT 0,
                late_minutes INTEGER DEFAULT 0,
                early_leave_minutes INTEGER DEFAULT 0,
                total_worked REAL DEFAULT 0,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(date, employee_id)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def add_schedule(self, date, start_time=None, end_time=None, is_off_day=False):
        """Add or update a schedule for a specific date"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Determine if it's an overnight shift
        is_overnight = False
        if start_time and end_time and not is_off_day:
            start_dt = datetime.strptime(start_time, "%H:%M")
            end_dt = datetime.strptime(end_time, "%H:%M")
            is_overnight = start_dt > end_dt
        
        cursor.execute('''
            INSERT OR REPLACE INTO schedules 
            (date, start_time, end_time, is_off_day, is_overnight)
            VALUES (?, ?, ?, ?, ?)
        ''', (date, start_time, end_time, is_off_day, is_overnight))
        
        conn.commit()
        conn.close()
    
    def get_schedule(self, date):
        """Get schedule for a specific date"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT start_time, end_time, is_off_day, is_overnight 
            FROM schedules WHERE date = ?
        ''', (date,))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return {
                'start_time': result[0],
                'end_time': result[1],
                'is_off_day': bool(result[2]),
                'is_overnight': bool(result[3])
            }
        return None
    
    def get_all_schedules(self):
        """Get all schedules"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT date, start_time, end_time, is_off_day, is_overnight 
            FROM schedules ORDER BY date
        ''')
        
        results = cursor.fetchall()
        conn.close()
        
        schedules = {}
        for row in results:
            schedules[row[0]] = {
                'start_time': row[1],
                'end_time': row[2],
                'is_off_day': bool(row[3]),
                'is_overnight': bool(row[4])
            }
        
        return schedules
    
    def add_punch(self, date, punch_type, punch_time):
        """Add a punch record"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO punches (date, punch_type, punch_time)
            VALUES (?, ?, ?)
        ''', (date, punch_type, punch_time))
        
        conn.commit()
        conn.close()
    
    def get_punches(self, date):
        """Get all punches for a specific date"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT punch_type, punch_time 
            FROM punches 
            WHERE date = ? 
            ORDER BY punch_time
        ''', (date,))
        
        results = cursor.fetchall()
        conn.close()
        
        return [(row[0], row[1]) for row in results]
    
    def delete_punch(self, date, punch_type, punch_time):
        """Delete a specific punch record"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            DELETE FROM punches 
            WHERE date = ? AND punch_type = ? AND punch_time = ?
        ''', (date, punch_type, punch_time))
        
        deleted_count = cursor.rowcount
        conn.commit()
        conn.close()
        
        if deleted_count == 0:
            raise ValueError(f"No punch found for {date} {punch_type} at {punch_time}")
        
        return deleted_count
    
    def get_all_punches(self):
        """Get all punches grouped by date"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT date, punch_type, punch_time 
            FROM punches 
            ORDER BY date, punch_time
        ''')
        
        results = cursor.fetchall()
        conn.close()
        
        punches = {}
        for row in results:
            date = row[0]
            if date not in punches:
                punches[date] = []
            punches[date].append((row[1], row[2]))
        
        return punches
    
    def clear_punch_intervals(self, date, employee_id='default'):
        """Clear existing punch intervals for a date (for reprocessing)"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('DELETE FROM punch_intervals WHERE date = ? AND employee_id = ?', (date, employee_id))
        conn.commit()
        conn.close()
    
    def add_punch_interval(self, date, in_time, out_time, interval_type, duration_hours, belongs_to_date, employee_id='default'):
        """Add a processed punch interval"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO punch_intervals 
            (date, employee_id, in_time, out_time, interval_type, duration_hours, belongs_to_date)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (date, employee_id, in_time, out_time, interval_type, duration_hours, belongs_to_date))
        
        conn.commit()
        conn.close()
    
    def get_punch_intervals(self, date, employee_id='default'):
        """Get processed punch intervals for a date"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT in_time, out_time, interval_type, duration_hours, belongs_to_date
            FROM punch_intervals 
            WHERE date = ? AND employee_id = ? 
            ORDER BY in_time
        ''', (date, employee_id))
        
        intervals = cursor.fetchall()
        conn.close()
        return intervals
    
    def get_recent_punch_intervals(self, employee_id='default', hours_back=24):
        """Get recent punch intervals for duplicate detection"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Calculate cutoff datetime
        cutoff_datetime = datetime.now() - timedelta(hours=hours_back)
        cutoff_date = cutoff_datetime.strftime('%Y-%m-%d')
        
        cursor.execute('''
            SELECT date, employee_id, in_time, out_time, interval_type, duration_hours, belongs_to_date
            FROM punch_intervals 
            WHERE employee_id = ? AND date >= ?
            ORDER BY created_at DESC
            LIMIT 10
        ''', (employee_id, cutoff_date))
        
        intervals = cursor.fetchall()
        conn.close()
        return intervals
    
    def update_daily_summary(self, date, summary_data, employee_id='default'):
        """Update daily summary with processed analysis results"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO daily_summary 
            (date, employee_id, actual_clock_in, actual_clock_out, scheduled_start, scheduled_end,
             valid_hours, overtime_before, overtime_after, offday_hours, 
             late_minutes, early_leave_minutes, total_worked, last_updated)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ''', (date, employee_id,
              summary_data.get('actual_clock_in'),
              summary_data.get('actual_clock_out'), 
              summary_data.get('scheduled_start'),
              summary_data.get('scheduled_end'),
              summary_data.get('valid_hours', 0),
              summary_data.get('overtime_before', 0),
              summary_data.get('overtime_after', 0),
              summary_data.get('offday_hours', 0),
              summary_data.get('late_minutes', 0),
              summary_data.get('early_leave_minutes', 0),
              summary_data.get('total_worked', 0)))
        
        conn.commit()
        conn.close()
    
    def get_daily_summary(self, date, employee_id='default'):
        """Get daily summary for a date"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT actual_clock_in, actual_clock_out, scheduled_start, scheduled_end,
                   valid_hours, overtime_before, overtime_after, offday_hours,
                   late_minutes, early_leave_minutes, total_worked
            FROM daily_summary 
            WHERE date = ? AND employee_id = ?
        ''', (date, employee_id))
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return {
                'actual_clock_in': row[0],
                'actual_clock_out': row[1],
                'scheduled_start': row[2],
                'scheduled_end': row[3],
                'valid_hours': row[4],
                'overtime_before': row[5],
                'overtime_after': row[6],
                'offday_hours': row[7],
                'late_minutes': row[8],
                'early_leave_minutes': row[9],
                'total_worked': row[10]
            }
        return None
    
    def get_analysis_result(self, date):
        """Get analysis results for a date"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT valid_hours, overtime_before, overtime_after, offday_hours, 
                   late_minutes, early_leave_minutes, gaps_minutes, last_updated
            FROM analysis_results WHERE date = ?
        ''', (date,))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return {
                'valid_hours': result[0],
                'overtime_before': result[1],
                'overtime_after': result[2],
                'offday_hours': result[3],
                'late_minutes': result[4],
                'early_leave_minutes': result[5],
                'gaps_minutes': result[6],
                'last_updated': result[7]
            }
        return None
    
    def clear_all_data(self):
        """Clear all data from tables (for testing)"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('DELETE FROM schedules')
        cursor.execute('DELETE FROM punches') 
        cursor.execute('DELETE FROM punch_intervals')
        cursor.execute('DELETE FROM daily_summary')
        
        conn.commit()
        conn.close()