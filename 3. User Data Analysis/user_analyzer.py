import json
from datetime import datetime, date
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from collections import defaultdict
import statistics
from typing import Dict, List, Any, Optional, Union

class UserDataAnalyzer:
  
    
    def __init__(self):
        """Initialize the UserDataAnalyzer with empty data structures."""
        self.users_data: Dict[str, Dict[str, Any]] = {}
        self.analysis_history: List[Dict[str, Any]] = []
    
    def load_users_from_dict(self, users_dict: Dict[str, Dict[str, Any]]) -> 'UserDataAnalyzer':
       
        self.users_data = users_dict.copy()
        print(f"Loaded {len(self.users_data)} users from dictionary")
        return self
    
    def load_users_from_file(self, filename: str) -> 'UserDataAnalyzer':
       
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                self.users_data = json.load(f)
            print(f"Successfully loaded {len(self.users_data)} users from {filename}")
        except FileNotFoundError:
            print(f"File {filename} not found")
        except json.JSONDecodeError:
            print(f"Invalid JSON format in {filename}")
        return self
    
    def save_users_to_file(self, filename: str) -> None:
        
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(self.users_data, f, ensure_ascii=False, indent=2)
            print(f"User data saved to {filename}")
        except Exception as e:
            print(f"Error saving user data: {e}")
    
    def add_user(self, name: str, age: int, city: str, **kwargs) -> None:
       
        if name in self.users_data:
            print(f"User {name} already exists. Use update_user() to modify.")
            return
            
        user_data = {
            "age": age,
            "city": city,
            "added_date": datetime.now().isoformat(),
            **kwargs
        }
        self.users_data[name] = user_data
        print(f"User {name} added successfully")
    
    def update_user(self, name: str, **kwargs) -> None:
        
        if name in self.users_data:
            self.users_data[name].update(kwargs)
            self.users_data[name]["last_updated"] = datetime.now().isoformat()
            print(f"User {name} updated successfully")
        else:
            print(f"User {name} not found")
    
    def remove_user(self, name: str) -> None:
       
        if name in self.users_data:
            del self.users_data[name]
            print(f"User {name} removed successfully")
        else:
            print(f"User {name} not found")
    
    def analyze_users(self, detailed: bool = True) -> Dict[str, Any]:
        
        if not self.users_data:
            return {"error": "No user data available"}
        
        # Initialize data structures
        city_counts = defaultdict(int)
        ages = []
        above_30 = []
        age_groups = {"18-25": 0, "26-35": 0, "36-50": 0, "50+": 0}
        city_age_stats = defaultdict(list)
        
        # Process each user
        for name, info in self.users_data.items():
            age = info['age']
            city = info['city']
            
            # Basic statistics
            city_counts[city] += 1
            ages.append(age)
            
            if age > 30:
                above_30.append(name)
            
            # Age groups
            if 18 <= age <= 25:
                age_groups["18-25"] += 1
            elif 26 <= age <= 35:
                age_groups["26-35"] += 1
            elif 36 <= age <= 50:
                age_groups["36-50"] += 1
            else:
                age_groups["50+"] += 1
            
            # City-based age statistics
            city_age_stats[city].append(age)
        
        # Calculate statistics
        average_age = sum(ages) / len(ages)
        median_age = statistics.median(ages)
        age_std = statistics.stdev(ages) if len(ages) > 1 else 0
        min_age = min(ages)
        max_age = max(ages)
        
        # Calculate city statistics
        city_age_averages = {}
        for city, city_ages in city_age_stats.items():
            city_age_averages[city] = {
                "average_age": sum(city_ages) / len(city_ages),
                "user_count": len(city_ages),
                "age_range": f"{min(city_ages)}-{max(city_ages)}"
            }
        
        # Prepare results
        results = {
            "basic_stats": {
                "total_users": len(self.users_data),
                "city_counts": dict(city_counts),
                "average_age": round(average_age, 2),
                "above_30": above_30
            },
            "advanced_stats": {
                "median_age": median_age,
                "age_std": round(age_std, 2),
                "min_age": min_age,
                "max_age": max_age,
                "age_groups": age_groups,
                "city_age_stats": city_age_averages
            },
            "timestamp": datetime.now().isoformat()
        }
        
        # Add to history
        self.analysis_history.append({
            "timestamp": results["timestamp"],
            "results": results
        })
        
        if detailed:
            self.print_detailed_analysis(results)
        
        return results
    
    def print_detailed_analysis(self, results: Dict[str, Any]) -> None:
       
        basic = results["basic_stats"]
        advanced = results["advanced_stats"]
        
        print("\n=== User Data Analysis Report ===")
        print(f"Generated at: {results['timestamp']}")
        print(f"\nTotal users: {basic['total_users']}")
        print(f"Average age: {basic['average_age']:.1f} years")
        print(f"Median age: {advanced['median_age']} years")
        print(f"Age range: {advanced['min_age']}-{advanced['max_age']} years")
        print(f"Standard deviation of age: {advanced['age_std']:.2f}")
        
        print("\n--- City Distribution ---")
        for city, count in basic['city_counts'].items():
            percentage = (count / basic['total_users']) * 100
            print(f"{city}: {count} users ({percentage:.1f}%)")
        
        print("\n--- Age Groups ---")
        for group, count in advanced['age_groups'].items():
            percentage = (count / basic['total_users']) * 100
            print(f"{group}: {count} users ({percentage:.1f}%)")
        
        print("\n--- City Age Statistics ---")
        for city, stats in advanced['city_age_stats'].items():
            print(f"{city}: Avg age {stats['average_age']:.1f}, "
                  f"{stats['user_count']} users, Age range: {stats['age_range']}")
        
        print("\n--- Users Above 30 ---")
        if basic['above_30']:
            for user in sorted(basic['above_30']):
                age = self.users_data[user]['age']
                city = self.users_data[user]['city']
                print(f"- {user} ({age} years, {city})")
        else:
            print("No users above 30")
    
    def visualize_analysis(self, results: Optional[Dict[str, Any]] = None) -> None:
        
        if results is None:
            results = self.analyze_users(detailed=False)
        
        basic = results["basic_stats"]
        advanced = results["advanced_stats"]
        
        # Set up the figure with subplots
        plt.figure(figsize=(15, 10))
        
        # Plot 1: Age Distribution
        plt.subplot(2, 2, 1)
        ages = [info['age'] for info in self.users_data.values()]
        plt.hist(ages, bins=10, edgecolor='black', alpha=0.7)
        plt.title('Age Distribution')
        plt.xlabel('Age')
        plt.ylabel('Number of Users')
        
        # Plot 2: City Distribution
        plt.subplot(2, 2, 2)
        cities = list(basic['city_counts'].keys())
        counts = list(basic['city_counts'].values())
        plt.pie(counts, labels=cities, autopct='%1.1f%%', startangle=90)
        plt.axis('equal')
        plt.title('User Distribution by City')
        
        # Plot 3: Age Groups
        plt.subplot(2, 2, 3)
        groups = list(advanced['age_groups'].keys())
        group_counts = list(advanced['age_groups'].values())
        plt.bar(groups, group_counts, color='skyblue')
        plt.title('Age Group Distribution')
        plt.xlabel('Age Group')
        plt.ylabel('Number of Users')
        
        # Plot 4: Average Age by City
        plt.subplot(2, 2, 4)
        cities = list(advanced['city_age_stats'].keys())
        avg_ages = [stats['average_age'] for stats in advanced['city_age_stats'].values()]
        plt.bar(cities, avg_ages, color='lightgreen')
        plt.title('Average Age by City')
        plt.xlabel('City')
        plt.ylabel('Average Age')
        plt.xticks(rotation=45)
        
        plt.tight_layout()
        plt.show()
    
    def save_analysis(self, filename: str, results: Optional[Dict[str, Any]] = None) -> None:
       
        if results is None and self.analysis_history:
            results = self.analysis_history[-1]["results"]
        elif results is None:
            results = self.analyze_users(detailed=False)
        
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=2)
            print(f"Analysis results saved to {filename}")
        except Exception as e:
            print(f"Error saving analysis: {e}")

def interactive_cli():
    
    analyzer = UserDataAnalyzer()
    
    print("=== User Data Analyzer ===")
    print("Type 'help' for a list of commands\n")
    
    while True:
        try:
            command = input("Command (add/update/remove/analyze/visualize/load/save/exit): ").strip().lower()
            
            if command in ['a', 'add']:
                name = input("Name: ")
                age = int(input("Age: "))
                city = input("City: ")
                
                # Additional fields
                extra = {}
                while True:
                    field = input("Add field (or press Enter to finish): ").strip()
                    if not field:
                        break
                    value = input(f"{field}: ")
                    extra[field] = value
                
                analyzer.add_user(name, age, city, **extra)
                
            elif command in ['u', 'update']:
                name = input("Name of user to update: ")
                if name not in analyzer.users_data:
                    print(f"User {name} not found")
                    continue
                    
                print("Enter new values (press Enter to keep current)")
                current = analyzer.users_data[name]
                
                age = input(f"Age [{current.get('age', '')}]: ").strip()
                city = input(f"City [{current.get('city', '')}]: ").strip()
                
                updates = {}
                if age:
                    updates['age'] = int(age)
                if city:
                    updates['city'] = city
                
                # Update additional fields
                for field, value in current.items():
                    if field not in ['age', 'city', 'added_date', 'last_updated']:
                        new_value = input(f"{field} [{value}]: ").strip()
                        if new_value:
                            updates[field] = new_value
                
                # Add new fields
                while True:
                    field = input("Add new field (or press Enter to finish): ").strip()
                    if not field:
                        break
                    value = input(f"{field}: ")
                    updates[field] = value
                
                if updates:
                    analyzer.update_user(name, **updates)
                else:
                    print("No changes made")
            
            elif command in ['r', 'remove']:
                name = input("Name of user to remove: ")
                analyzer.remove_user(name)
            
            elif command in ['an', 'analyze']:
                analyzer.analyze_users()
            
            elif command in ['v', 'visualize']:
                analyzer.visualize_analysis()
            
            elif command in ['l', 'load']:
                filename = input("Filename to load from: ").strip()
                analyzer.load_users_from_file(filename)
            
            elif command in ['s', 'save']:
                filename = input("Filename to save to: ").strip()
                if not filename:
                    filename = "user_data.json"
                analyzer.save_users_to_file(filename)
                
                # Also save analysis
                analysis_file = filename.rsplit('.', 1)[0] + "_analysis.json"
                if input(f"Save analysis to {analysis_file}? (y/n): ").lower() == 'y':
                    analyzer.save_analysis(analysis_file)
            
            elif command in ['h', 'help']:
                print("\nAvailable commands:")
                print("  add (a)      - Add a new user")
                print("  update (u)   - Update an existing user")
                print("  remove (r)   - Remove a user")
                print("  analyze (an) - Analyze user data")
                print("  visualize (v)- Generate visualizations")
                print("  load (l)     - Load users from file")
                print("  save (s)     - Save users to file")
                print("  help (h)     - Show this help")
                print("  exit (q)     - Exit the program\n")
            
            elif command in ['q', 'exit']:
                if input("Save before exiting? (y/n): ").lower() == 'y':
                    filename = input("Filename [user_data.json]: ").strip() or "user_data.json"
                    analyzer.save_users_to_file(filename)
                print("Goodbye!")
                break
                
            else:
                print("Unknown command. Type 'help' for available commands.")
            
            print()  # Add a blank line
            
        except (ValueError, KeyError) as e:
            print(f"Error: {e}")
        except KeyboardInterrupt:
            print("\nOperation cancelled")
            break
        except Exception as e:
            print(f"An error occurred: {e}")

if __name__ == "__main__":
    interactive_cli()







































