import json
from datetime import datetime
from collections import defaultdict
from typing import Dict, List, Any, Optional, Union
import statistics
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

class UserDataAnalyzer:
 

    def __init__(self):
        """مقداردهی اولیه با ساختارهای داده خالی"""
        self.users_data: Dict[str, Dict[str, Any]] = {}
        self.analysis_history: List[Dict[str, Any]] = []

    def _validate_user(self, user_data: Dict[str, Any]) -> bool:
        """اعتبارسنجی داده‌های کاربر"""
        required = {'age', 'city'}
        return all(field in user_data for field in required)

    def load_from_dict(self, data: Dict[str, Dict[str, Any]]) -> 'UserDataAnalyzer':
        """
        بارگذاری داده از دیکشنری
        Args:
            data: دیکشنری شامل داده کاربران
        Returns:
            self برای فراخوانی زنجیره‌ای
        """
        self.users_data = {
            name: user for name, user in data.items() 
            if self._validate_user(user)
        }
        print(f"✅ {len(self.users_data)} کاربر معتبر بارگذاری شد")
        return self

    def load_from_file(self, filename: str) -> 'UserDataAnalyzer':
        """
        بارگذاری داده از فایل JSON
        Args:
            filename: مسیر فایل JSON
        """
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return self.load_from_dict(data)
        except FileNotFoundError:
            print(f"❌ فایل {filename} یافت نشد")
        except json.JSONDecodeError:
            print(f"❌ فرمت فایل {filename} نامعتبر است")
        return self

    def save_to_file(self, filename: str) -> None:
        """ذخیره داده در فایل JSON"""
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(self.users_data, f, indent=2, ensure_ascii=False)
            print(f"💾 داده در {filename} ذخیره شد")
        except Exception as e:
            print(f"❌ خطا در ذخیره فایل: {e}")

    def add_user(self, name: str, age: int, city: str, **kwargs) -> None:
        """افزودن کاربر جدید"""
        if name in self.users_data:
            print(f"⚠️ کاربر {name} از قبل وجود دارد")
            return
            
        self.users_data[name] = {
            'age': age,
            'city': city,
            'join_date': datetime.now().isoformat(),
            **kwargs
        }
        print(f"👤 کاربر {name} اضافه شد")

    def analyze(self) -> Dict[str, Any]:
        """انجام تحلیل جامع بر روی داده‌ها"""
        if not self.users_data:
            print("⚠️ هیچ داده‌ای برای تحلیل وجود ندارد")
            return {}

        # محاسبات آماری
        ages = [u['age'] for u in self.users_data.values()]
        cities = defaultdict(list)
        for name, data in self.users_data.items():
            cities[data['city']].append(data['age'])

        # گروه‌بندی سنی
        age_groups = {
            'جوان (زیر 25)': sum(1 for a in ages if a < 25),
            'میانسال (25-40)': sum(1 for a in ages if 25 <= a < 40),
            'ارشد (40-60)': sum(1 for a in ages if 40 <= a < 60),
            'بازنشسته (60+)': sum(1 for a in ages if a >= 60)
        }

        # نتایج تحلیل
        results = {
            'تاریخ تحلیل': datetime.now().strftime('%Y-%m-%d %H:%M'),
            'تعداد کاربران': len(self.users_data),
            'میانگین سن': round(sum(ages) / len(ages), 1),
            'میانه سن': statistics.median(ages),
            'پراکندگی سن': {
                'حداقل': min(ages),
                'حداکثر': max(ages),
                'انحراف معیار': round(statistics.stdev(ages), 1)
            },
            'توزیع سنی': age_groups,
            'توزیع جغرافیایی': {
                city: {
                    'تعداد': len(ages),
                    'میانگین سن': round(sum(ages) / len(ages), 1),
                    'رنج سنی': f"{min(ages)}-{max(ages)}"
                } for city, ages in cities.items()
            },
            'کاربران بالای 30 سال': [
                name for name, data in self.users_data.items() 
                if data['age'] > 30
            ]
        }

        self.analysis_history.append(results)
        return results

    def visualize(self, analysis: Optional[Dict[str, Any]] = None) -> None:
        """نمایش مصور نتایج تحلیل"""
        data = analysis or self.analyze()
        if not data:
            return

        plt.figure(figsize=(18, 10))
        
        # نمودار توزیع سنی
        plt.subplot(2, 2, 1)
        ages = [u['age'] for u in self.users_data.values()]
        plt.hist(ages, bins=10, color='skyblue', edgecolor='black')
        plt.title('توزیع سنی کاربران')
        plt.xlabel('سن')
        plt.ylabel('تعداد')
        plt.grid(True, alpha=0.3)

        # نمودار شهرها
        plt.subplot(2, 2, 2)
        city_counts = {
            city: len(users) 
            for city, users in data['توزیع جغرافیایی'].items()
        }
        plt.bar(city_counts.keys(), city_counts.values(), color='lightgreen')
        plt.title('توزیع کاربران بر اساس شهر')
        plt.xticks(rotation=45)
        plt.grid(True, alpha=0.3)

        # نمودار گروه‌های سنی
        plt.subplot(2, 2, 3)
        groups = data['توزیع سنی']
        plt.pie(
            groups.values(), 
            labels=groups.keys(), 
            autopct='%1.1f%%',
            startangle=90,
            colors=['gold', 'lightcoral', 'lightskyblue', 'lightgreen']
        )
        plt.title('نسبت گروه‌های سنی')

        # نمودار سن متوسط در شهرها
        plt.subplot(2, 2, 4)
        cities = data['توزیع جغرافیایی']
        city_names = list(cities.keys())
        avg_ages = [city['میانگین سن'] for city in cities.values()]
        plt.plot(city_names, avg_ages, marker='o', color='purple')
        plt.title('میانگین سن در شهرهای مختلف')
        plt.xticks(rotation=45)
        plt.grid(True, alpha=0.3)
        plt.gca().yaxis.set_major_locator(MaxNLocator(integer=True))

        plt.tight_layout()
        plt.show()

    def save_analysis(self, filename: str, data: Optional[Dict[str, Any]] = None) -> None:
        """ذخیره نتایج تحلیل در فایل"""
        analysis = data or self.analyze()
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(analysis, f, indent=2, ensure_ascii=False)
            print(f"💾 نتایج تحلیل در {filename} ذخیره شد")
        except Exception as e:
            print(f"❌ خطا در ذخیره تحلیل: {e}")

def run_cli():
    """رابط کاربری خط فرمان"""
    analyzer = UserDataAnalyzer()
    print("\n📊 سیستم تحلیل داده کاربران\n")
    
    while True:
        print("\n1. بارگذاری داده")
        print("2. نمایش تحلیل")
        print("3. نمایش نمودارها")
        print("4. ذخیره داده")
        print("5. ذخیره تحلیل")
        print("6. خروج")
        
        choice = input("\nانتخاب شما: ").strip()
        
        if choice == '1':
            source = input("بارگذاری از [1] دیکشنری یا [2] فایل؟ ").strip()
            if source == '1':
                # نمونه داده برای تست
                sample = {
                    "علی": {"age": 28, "city": "تهران"},
                    "مریم": {"age": 35, "city": "مشهد"},
                    "رضا": {"age": 42, "city": "اصفهان"},
                    "نازنین": {"age": 31, "city": "تهران"},
                    "امیر": {"age": 24, "city": "شیراز"}
                }
                analyzer.load_from_dict(sample)
            elif source == '2':
                filename = input("نام فایل: ").strip()
                analyzer.load_from_file(filename)
        
        elif choice == '2':
            results = analyzer.analyze()
            print("\nنتایج تحلیل:")
            print(json.dumps(results, indent=2, ensure_ascii=False))
        
        elif choice == '3':
            analyzer.visualize()
        
        elif choice == '4':
            filename = input("نام فایل برای ذخیره: ").strip()
            analyzer.save_to_file(filename)
        
        elif choice == '5':
            filename = input("نام فایل برای ذخیره تحلیل: ").strip()
            analyzer.save_analysis(filename)
        
        elif choice == '6':
            print("خروج از برنامه...")
            break
        
        else:
            print("⚠️ انتخاب نامعتبر")

if __name__ == "__main__":
    run_cli()
























