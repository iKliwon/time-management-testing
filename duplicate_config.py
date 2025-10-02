"""
Duplicate Punch Configuration and Settings
"""

class DuplicateHandlingConfig:
    """Configuration for handling duplicate punch scenarios"""
    
    # Time thresholds (in minutes)
    DUPLICATE_THRESHOLD_MINUTES = 5  # Punches within this time are considered duplicates
    BREAK_MINIMUM_MINUTES = 30      # Minimum time for legitimate break (lunch, etc.)
    
    # Duplicate handling strategies
    class Strategy:
        FIRST_WINS = "first_wins"      # Use first occurrence (recommended for most cases)
        LAST_WINS = "last_wins"        # Use last occurrence (for correction scenarios)
        SHORTEST_INTERVAL = "shortest" # For OUT punches, use the one creating shortest interval
        LONGEST_INTERVAL = "longest"   # For OUT punches, use the one creating longest interval
    
    # Default strategies by punch type
    DEFAULT_IN_STRATEGY = Strategy.FIRST_WINS
    DEFAULT_OUT_STRATEGY = Strategy.FIRST_WINS
    
    # Enable/disable features
    ENABLE_DUPLICATE_DETECTION = True
    ENABLE_LOGGING = True
    ENABLE_WARNINGS = True
    
    # Common scenarios and recommended settings
    SCENARIOS = {
        "forgetful_employees": {
            "description": "Employees often forget if they clocked in/out",
            "in_strategy": Strategy.FIRST_WINS,
            "out_strategy": Strategy.FIRST_WINS,
            "threshold_minutes": 5
        },
        "card_reader_errors": {
            "description": "Card reader sometimes requires multiple attempts",
            "in_strategy": Strategy.FIRST_WINS,
            "out_strategy": Strategy.FIRST_WINS,  
            "threshold_minutes": 2
        },
        "correction_allowed": {
            "description": "Employees can correct their punch times",
            "in_strategy": Strategy.LAST_WINS,
            "out_strategy": Strategy.LAST_WINS,
            "threshold_minutes": 10
        },
        "strict_first_only": {
            "description": "Very strict - only first punch counts",
            "in_strategy": Strategy.FIRST_WINS,
            "out_strategy": Strategy.FIRST_WINS,
            "threshold_minutes": 1
        }
    }

def get_recommended_config(scenario_name="forgetful_employees"):
    """Get recommended configuration for a specific scenario"""
    if scenario_name in DuplicateHandlingConfig.SCENARIOS:
        return DuplicateHandlingConfig.SCENARIOS[scenario_name]
    return DuplicateHandlingConfig.SCENARIOS["forgetful_employees"]

def print_configuration_guide():
    """Print a guide for configuring duplicate handling"""
    print("🔧 DUPLICATE PUNCH CONFIGURATION GUIDE")
    print("=" * 60)
    print()
    
    print("📋 COMMON SCENARIOS:")
    print("-" * 30)
    for name, config in DuplicateHandlingConfig.SCENARIOS.items():
        print(f"\n🎯 {name.upper().replace('_', ' ')}")
        print(f"   Description: {config['description']}")
        print(f"   IN Strategy: {config['in_strategy']}")
        print(f"   OUT Strategy: {config['out_strategy']}")
        print(f"   Time Threshold: {config['threshold_minutes']} minutes")
    
    print(f"\n\n⚙️ CURRENT SETTINGS:")
    print("-" * 30)
    print(f"Duplicate Detection: {'✅ ENABLED' if DuplicateHandlingConfig.ENABLE_DUPLICATE_DETECTION else '❌ DISABLED'}")
    print(f"Time Threshold: {DuplicateHandlingConfig.DUPLICATE_THRESHOLD_MINUTES} minutes")
    print(f"IN Punch Strategy: {DuplicateHandlingConfig.DEFAULT_IN_STRATEGY}")
    print(f"OUT Punch Strategy: {DuplicateHandlingConfig.DEFAULT_OUT_STRATEGY}")
    
    print(f"\n\n🎯 RECOMMENDATIONS:")
    print("-" * 30)
    print("✅ For most companies: Use 'forgetful_employees' scenario")
    print("✅ For card reader issues: Use 'card_reader_errors' scenario")
    print("✅ For flexible correction: Use 'correction_allowed' scenario")
    print("✅ Adjust threshold based on your specific needs")
    
    print(f"\n\n🛠️ IMPLEMENTATION:")
    print("-" * 30)
    print("1. Choose scenario based on your company culture")
    print("2. Test with sample data")
    print("3. Monitor and adjust threshold as needed")
    print("4. Train employees on expected behavior (optional)")

if __name__ == "__main__":
    print_configuration_guide()