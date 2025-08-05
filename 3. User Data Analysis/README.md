# User Data Analysis Project

A comprehensive Python tool for analyzing user data with advanced statistical calculations and visualization capabilities.

## Features
- Load user data from dictionaries or JSON files
- Add, update, and remove users
- Calculate basic statistics (average age, city distribution, etc.)
- Advanced statistical analysis (median, standard deviation, age groups)
- City-based age statistics
- Data visualization with Matplotlib
- Analysis history tracking
- Export results to JSON

## Requirements
- Python 3.6+
- Required packages:
  - matplotlib
  - pandas
  - numpy

## Installation
1. Clone the repository
2. Install the required packages:
   ```
   pip install matplotlib pandas numpy
   ```

## Usage
### Basic Usage
```python
from user_analyzer import UserDataAnalyzer

# Initialize the analyzer
analyzer = UserDataAnalyzer()

# Add some users
analyzer.add_user("Alice", 28, "New York", occupation="Engineer")
analyzer.add_user("Bob", 35, "San Francisco", occupation="Designer")

# Perform analysis
results = analyzer.analyze_users()

# Save results to file
analyzer.save_analysis("analysis_results.json")

# Generate visualization
analyzer.visualize_analysis()
```

### Loading Data from JSON
```python
analyzer.load_users_from_file("users.json")
results = analyzer.analyze_users()
```

### Command Line Interface
Run the interactive CLI:
```
python user_analyzer.py
```

## Data Format
User data should be in the following format when loading from JSON:
```json
{
    "user1": {
        "age": 25,
        "city": "New York",
        "occupation": "Engineer",
        "join_date": "2023-01-15"
    },
    "user2": {
        "age": 32,
        "city": "San Francisco",
        "occupation": "Designer",
        "join_date": "2022-11-05"
    }
}
```

## Output
- **Basic Statistics**: Total users, average age, city distribution
- **Advanced Statistics**: Median age, standard deviation, age groups
- **Visualizations**:
  - Age distribution histogram
  - City distribution pie chart
  - Age group bar chart
  - City vs. average age bar chart
