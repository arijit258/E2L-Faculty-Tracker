# Faculty Tracker for Easy2Learning Institute
# A comprehensive web application to manage faculty and scheduling

## Project Overview
Faculty Tracker is a full-stack web application built with Django and Bootstrap 5 to help institute owners manage teachers, classes, schedules, and track class durations efficiently.

## Features
- 📊 **Dashboard** - Real-time overview of classes, teachers, and schedules
- 👨‍🏫 **Faculty Management** - Add, edit, and manage teacher profiles
- 📚 **Course Management** - Manage courses and subjects
- 📅 **Schedule Management** - Create and manage class schedules
- ⏰ **Duration Tracking** - Track teaching hours and class durations
- 🔔 **Conflict Detection** - Prevent scheduling overlaps
- 📈 **Analytics** - Visual reports and statistics
- 📱 **Responsive Design** - Works on all devices
- ✨ **Animated UI** - Smooth animations and transitions

## Tech Stack
- **Backend:** Django 4.x (Python)
- **Frontend:** Bootstrap 5, HTML5, CSS3, JavaScript
- **Database:** SQLite (default) / PostgreSQL (production)
- **Charts:** Chart.js
- **Icons:** FontAwesome

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd faculty_tracker
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Run migrations:
```bash
python manage.py migrate
```

5. Create superuser:
```bash
python manage.py createsuperuser
```

6. Run the development server:
```bash
python manage.py runserver
```

7. Open browser and navigate to:
   - Main App: http://127.0.0.1:8000/
   - Admin Panel: http://127.0.0.1:8000/admin/

## Project Structure
```
faculty_tracker/
├── faculty/
│   ├── migrations/
│   ├── templates/
│   │   └── faculty/
│   │       ├── base.html
│   │       ├── dashboard.html
│   │       ├── teacher_list.html
│   │       ├── teacher_form.html
│   │       ├── schedule.html
│   │       └── course_list.html
│   ├── static/
│   │   └── faculty/
│   │       ├── css/
│   │       │   └── style.css
│   │       └── js/
│   │           └── main.js
│   ├── admin.py
│   ├── apps.py
│   ├── forms.py
│   ├── models.py
│   ├── urls.py
│   └── views.py
├── faculty_tracker/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── static/
├── media/
├── templates/
├── requirements.txt
└── manage.py
```

## Usage

### Adding Teachers
1. Navigate to Faculty section
2. Click "Add Teacher"
3. Fill in the required information
4. Submit the form

### Creating Schedules
1. Navigate to Schedule section
2. Click "Add Session"
3. Select teacher, course, day, time, and duration
4. System will automatically detect conflicts

### Dashboard
The dashboard provides:
- Overview statistics
- Today's classes
- Upcoming sessions
- Teacher utilization charts

## Screenshots
[Screenshots to be added]

## Contributing
1. Fork the repository
2. Create feature branch
3. Commit changes
4. Push to branch
5. Create Pull Request

## License
MIT License

## Contact
For support, contact: support@easy2learning.com

---
Developed with ❤️ for Easy2Learning Institute
