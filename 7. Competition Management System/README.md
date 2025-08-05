# Competition Management System

A Python-based Competition Management System that allows administrators to manage competitions and participants. This system provides functionality for creating competitions, registering participants, and tracking submissions and results.

## Features

- **User Management**:
  - Admin and participant user roles
  - Secure password hashing
  - User authentication and authorization

- **Competition Management**:
  - Create, update, and delete competitions
  - Set competition details (name, description, start/end dates, rules)
  - Track competition status (upcoming, ongoing, completed)

- **Participant Management**:
  - Register participants for competitions
  - Track participant submissions
  - Score and rank participants

- **Data Persistence**:
  - SQLite database for data storage
  - Backup and restore functionality

- **Reporting**:
  - Generate competition reports
  - Export data to CSV format

## Requirements

- Python 3.7+
- Required packages (see `requirements.txt`)

## Installation

1. Clone this repository
2. Install the required packages:
   ```
   pip install -r requirements.txt
   ```
3. Initialize the database:
   ```
   python init_db.py
   ```

## Usage

### Command-Line Interface

```bash
# Run the main application
python competition_manager.py

# Create a new competition (admin only)
python competition_manager.py create-competition "AI Hackathon 2023" "Annual AI competition" "2023-11-01" "2023-11-30"

# Register a participant
python competition_manager.py register-participant "John Doe" "AI Hackathon 2023"

# View competition details
python competition_manager.py view-competition "AI Hackathon 2023"
```

### Python API

```python
from competition_manager import CompetitionManager

# Initialize the manager
manager = CompetitionManager()

# Create a new competition
competition_id = manager.create_competition(
    name="AI Hackathon 2023",
    description="Annual AI competition",
    start_date="2023-11-01",
    end_date="2023-11-30"
)

# Register a participant
participant_id = manager.register_participant(
    name="John Doe",
    email="john@example.com",
    competition_id=competition_id
)

# Record a submission
submission_id = manager.record_submission(
    participant_id=participant_id,
    competition_id=competition_id,
    submission_data={"github_repo": "https://github.com/johndoe/ai-project"}
)

# Record scores
manager.record_score(
    submission_id=submission_id,
    scores={"innovation": 8, "execution": 9, "presentation": 7},
    judge_notes="Great project with innovative approach"
)

# Generate a report
report = manager.generate_competition_report(competition_id)
print(report)
```

## Database Schema

The system uses SQLite with the following tables:

- `users`: User accounts (admins and participants)
- `competitions`: Competition details
- `participants`: Participant information
- `submissions`: Participant submissions
- `scores`: Judging scores and feedback

## Project Structure

```
competition_manager/
├── competition_manager.py  # Main application logic
├── models.py               # Database models
├── cli.py                  # Command-line interface
├── utils.py                # Utility functions
├── init_db.py              # Database initialization
├── requirements.txt        # Project dependencies
└── README.md               # This file
```

## Security Considerations

- Passwords are hashed using bcrypt
- Input validation for all user inputs
- SQL injection prevention using parameterized queries
- Secure session management

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
