#!/usr/bin/env python3
"""
Test the fixed month options generation
"""

from datetime import datetime

def generate_month_options():
    """Test the fixed month options generation"""
    month_options = []
    current_year = datetime.now().year
    current_month = datetime.now().month
    
    print(f"Current date: {datetime.now().strftime('%B %Y')} ({current_year}-{current_month:02d})")
    print("\nGenerating month options:")
    
    # Generate 6 months back and 6 months forward
    for i in range(-6, 7):
        # Calculate target month and year
        target_month = current_month + i
        target_year = current_year
        
        # Handle year overflow/underflow
        while target_month > 12:
            target_month -= 12
            target_year += 1
        while target_month < 1:
            target_month += 12
            target_year -= 1
        
        option_date = datetime(target_year, target_month, 1)
        month_value = option_date.strftime('%Y-%m')
        
        month_option = {
            'value': month_value,
            'label': option_date.strftime('%B %Y'),
            'selected': False  # We'll set this based on current selection
        }
        
        month_options.append(month_option)
        print(f"  {i:+2d}: {month_option['label']} ({month_option['value']})")
    
    return month_options

if __name__ == "__main__":
    print("=== Testing Fixed Month Options Generation ===")
    options = generate_month_options()
    
    print(f"\n✅ Generated {len(options)} unique month options")
    
    # Check for duplicates
    values = [opt['value'] for opt in options]
    labels = [opt['label'] for opt in options]
    
    if len(values) == len(set(values)):
        print("✅ No duplicate month values found")
    else:
        print("❌ Found duplicate month values!")
        
    if len(labels) == len(set(labels)):
        print("✅ No duplicate month labels found")
    else:
        print("❌ Found duplicate month labels!")
        duplicates = [label for label in labels if labels.count(label) > 1]
        print(f"   Duplicates: {set(duplicates)}")
    
    print("\n🎉 Month generation test completed!")