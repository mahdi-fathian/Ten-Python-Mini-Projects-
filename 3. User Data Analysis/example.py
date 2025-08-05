from datetime import datetime
import json
import matplotlib.pyplot as plt
import numpy as np

class UserDataAnalyzer:
    def __init__(self):
        self.users = {}
    
    def load_users_from_dict(self, users_dict):
        
        self.users = users_dict
        print(f"Loaded {len(self.users)} users from dictionary")
    
    def load_users_from_file(self, filename):
        
        try:
            with open(filename, 'r') as f:
                data = json.load(f)
                
                if 'users' in data:
                    self.users = data['users']
                else:
                   
                    self.users = data
            print(f"Successfully loaded {len(self.users)} users from {filename}")
        except Exception as e:
            print(f"Error loading file: {e}")
            self.users = {}
    
    def analyze_users(self):
      
        if not self.users:
            print("No users to analyze!")
            return None
        
        print("\n=== User Data Analysis Report ===")
        print(f"Generated at: {datetime.now().isoformat()}")
        print(f"\nTotal users: {len(self.users)}")
        
       
        ages = [info['age'] for info in self.users.values() if 'age' in info]
        if ages:
            avg_age = sum(ages) / len(ages)
            median_age = sorted(ages)[len(ages)//2]
            age_range = f"{min(ages)}-{max(ages)}"
            std_dev = np.std(ages)
            
            print(f"\n=== Age Analysis ===")
            print(f"Average age: {avg_age:.1f} years")
            print(f"Median age: {median_age:.1f} years")
            print(f"Age range: {age_range} years")
            print(f"Standard deviation of age: {std_dev:.2f}")
            
            # گروه‌های سنی
            age_groups = {
                '18-25': 0,
                '26-35': 0,
                '36-50': 0,
                '50+': 0
            }
            
            for age in ages:
                if age <= 25:
                    age_groups['18-25'] += 1
                elif age <= 35:
                    age_groups['26-35'] += 1
                elif age <= 50:
                    age_groups['36-50'] += 1
                else:
                    age_groups['50+'] += 1
            
            print("\n--- Age Groups ---")
            for group, count in age_groups.items():
                percentage = (count / len(ages)) * 100
                print(f"{group}: {count} users ({percentage:.1f}%)")
        
        
        cities = {}
        for info in self.users.values():
            if 'city' in info:
                city = info['city']
                cities[city] = cities.get(city, 0) + 1
        
        if cities:
            print("\n--- City Distribution ---")
            for city, count in sorted(cities.items(), key=lambda x: x[1], reverse=True):
                percentage = (count / len(self.users)) * 100
                print(f"{city}: {count} users ({percentage:.1f}%)")
            
            # آمار سنی بر اساس شهر
            city_stats = {}
            for name, info in self.users.items():
                if 'city' in info and 'age' in info:
                    city = info['city']
                    if city not in city_stats:
                        city_stats[city] = {'ages': [], 'count': 0}
                    city_stats[city]['ages'].append(info['age'])
                    city_stats[city]['count'] += 1
            
            print("\n--- City Age Statistics ---")
            for city, stats in city_stats.items():
                avg = sum(stats['ages']) / len(stats['ages'])
                age_rng = f"{min(stats['ages'])}-{max(stats['ages'])}"
                print(f"{city}: Avg age {avg:.1f}, {stats['count']} users, Age range: {age_rng}")
        
     
        above_30 = []
        for name, info in self.users.items():
            if 'age' in info and info['age'] > 30:
                city = info.get('city', 'Unknown')
                above_30.append((name, info['age'], city))
        
        if above_30:
            print("\n--- Users Above 30 ---")
            for user in above_30:
                print(f"- {user[0]} ({user[1]} years, {user[2]})")
        
        return {
            'total_users': len(self.users),
            'age_stats': {
                'average': avg_age if ages else None,
                'median': median_age if ages else None,
                'range': age_range if ages else None,
                'std_dev': std_dev if ages else None,
                'groups': age_groups if ages else None
            },
            'city_distribution': cities,
            'users_above_30': above_30
        }
    
    def save_analysis(self, filename):
     
        analysis = {
            'metadata': {
                'generated_at': datetime.now().isoformat(),
                'total_users': len(self.users)
            },
            'users': self.users,
            'analysis': self.analyze_users()
        }
        
        try:
            with open(filename, 'w') as f:
                json.dump(analysis, f, indent=2)
            print(f"Analysis results saved to {filename}")
        except Exception as e:
            print(f"Error saving analysis: {e}")
    
    def visualize_analysis(self):
       
        if not self.users:
            print("No data to visualize!")
            return
        
        # جمع‌آوری داده‌ها برای مصورسازی
        ages = [info['age'] for info in self.users.values() if 'age' in info]
        cities = {}
        for info in self.users.values():
            if 'city' in info:
                city = info['city']
                cities[city] = cities.get(city, 0) + 1
        
  
        plt.figure(figsize=(15, 5))
        
   
        plt.subplot(1, 2, 1)
        if ages:
            plt.hist(ages, bins=10, edgecolor='black')
            plt.title('Age Distribution')
            plt.xlabel('Age')
            plt.ylabel('Number of Users')
        
       
        plt.subplot(1, 2, 2)
        if cities:
            labels = list(cities.keys())
            values = list(cities.values())
            plt.bar(labels, values)
            plt.title('City Distribution')
            plt.xlabel('City')
            plt.ylabel('Number of Users')
            plt.xticks(rotation=45)
        
        plt.tight_layout()
        plt.show()

def main():
    
    analyzer = UserDataAnalyzer()
    
    # Add some sample users
    sample_users = {
        "Alice": {"age": 28, "city": "New York", "occupation": "Engineer"},
        "Bob": {"age": 35, "city": "San Francisco", "occupation": "Designer"},
        "Charlie": {"age": 42, "city": "New York", "occupation": "Manager"},
        "David": {"age": 31, "city": "Boston", "occupation": "Developer"},
        "Eve": {"age": 24, "city": "San Francisco", "occupation": "Intern"},
        "Frank": {"age": 38, "city": "Boston", "occupation": "Architect"},
        "Grace": {"age": 45, "city": "Chicago", "occupation": "Director"},
        "Henry": {"age": 29, "city": "New York", "occupation": "Analyst"}
    }
    
   
    analyzer.load_users_from_dict(sample_users)
    
    
    print("=== Basic Analysis ===")
    results = analyzer.analyze_users()
    
    
    analyzer.save_analysis("user_analysis.json")
    
   
    print("\nGenerating visualizations...")
    analyzer.visualize_analysis()
    
   
    print("\n=== Loading from File Example ===")
    analyzer2 = UserDataAnalyzer()
    analyzer2.load_users_from_file("user_analysis.json")
    analyzer2.analyze_users()

if __name__ == "__main__":
    main()



















































