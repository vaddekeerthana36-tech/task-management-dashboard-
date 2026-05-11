        
# Task Management Dashboard

Flask app with real-time analytics 

## Setup
1. `pip install -r requirements.txt`
2. `python app.py`
3. Open `http://127.0.0.1:5000/register`

## Features
- User authentication 
- CRUD tasks with SQLite
- Real-time stats with Pandas & NumPy
- Live updates via Flask-SocketIO WebSocket
- Chart.js dashboard

## Database Schema
- users: id, username, email, password
- tasks: id, title, description, status, priority, user_id