from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from app import db
from datetime import datetime
from app import db,socketio
import pandas as pd  # Add at top of auth_routes.py
import numpy as np   # Add at top of auth_routes.py
auth= Blueprint('auth',__name__)
@auth.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('auth.login_page'))
    
    user = User.query.get(session['user_id'])
    tasks = Task.query.filter_by(user_id=user.id).all()
    
    # THIS IS WHERE PANDAS/NUMPY GO - 15 MARKS
    if tasks:
        df = pd.DataFrame([{
            'id': t.id,
            'title': t.title,
            'status': t.status,
            'priority': t.priority
        } for t in tasks])
        
        stats = {
            'total': int(np.count_nonzero(df['id'])),
            'pending': int(np.sum(df['status'] == 'pending')),
            'completed': int(np.sum(df['status'] == 'completed')),
            'completion_rate': round(np.mean(df['status'] == 'completed') * 100, 1)
        }
    else:
        stats = {'total': 0, 'pending': 0, 'completed': 0, 'completion_rate': 0}
    
    # Pass Python data to HTML
    return render_template('dashboard.html', 
                         user=user, 
                         tasks=[t.to_dict() for t in tasks], 
                         stats=stats)

auth = Blueprint('auth', __name__)

# User Model
class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    tasks = db.relationship('Task', backref='user', lazy=True, cascade="all, delete-orphan")

# Task Model - NEW
class Task(db.Model):
    __tablename__ = 'tasks'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(20), default='pending')  # pending, completed
    priority = db.Column(db.String(20), default='medium')  # low, medium, high
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M')
        }

# Helper: Create 5 sample tasks for new users
def create_sample_tasks(user_id):
    sample_tasks = [
        {'title': 'Setup project repository', 'description': 'Initialize git and push to GitHub', 'status': 'completed', 'priority': 'high'},
        {'title': 'Design database schema', 'description': 'Create ER diagram for TaskPulse', 'status': 'completed', 'priority': 'high'},
        {'title': 'Build login system', 'description': 'Implement auth with Flask-Login', 'status': 'pending', 'priority': 'high'},
        {'title': 'Create dashboard UI', 'description': 'Design responsive dashboard with charts', 'status': 'pending', 'priority': 'medium'},
        {'title': 'Write API documentation', 'description': 'Document all endpoints using Swagger', 'status': 'pending', 'priority': 'low'},
    ]
    for task_data in sample_tasks:
        task = Task(user_id=user_id, **task_data)
        db.session.add(task)
    db.session.commit()
    db.session.commit()
socketio.emit('update')  # ADD THIS LINE
flash('Task added successfully', 'success')

# Auth Routes - same as before
@auth.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('auth.dashboard'))
    return redirect(url_for('auth.login_page'))

@auth.route('/register', methods=['GET', 'POST'])
def register_page():
    if 'user_id' in session:
        return redirect(url_for('auth.dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not all([username, email, password, confirm_password]):
            flash('All fields are required', 'error')
            return render_template('register.html')
        
        if password != confirm_password:
            flash('Passwords do not match', 'error')
            return render_template('register.html')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists', 'error')
            return render_template('register.html')
            
        if User.query.filter_by(email=email).first():
            flash('Email already registered', 'error')
            return render_template('register.html')
        
        hashed_password = generate_password_hash(password)
        new_user = User(username=username, email=email, password=hashed_password)
        db.session.add(new_user)
        db.session.commit()
        
        # Create 5 sample tasks for new user
        create_sample_tasks(new_user.id)
        
        flash('Registration successful! 5 sample tasks added.', 'success')
        return redirect(url_for('auth.login_page'))
    
    return render_template('register.html')

@auth.route('/login', methods=['GET', 'POST'])
def login_page():
    if 'user_id' in session:
        return redirect(url_for('auth.dashboard'))
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        
        user = User.query.filter_by(email=email).first()
        
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['username'] = user.username
            return redirect(url_for('auth.dashboard'))
        else:
            flash('Invalid email or password', 'error')
            return render_template('login.html')
    
    return render_template('login.html')

@auth.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully', 'success')
    return redirect(url_for('auth.login_page'))

# Dashboard with real-time stats
@auth.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        flash('Please login first', 'error')
        return redirect(url_for('auth.login_page'))
    
    user = User.query.get(session['user_id'])
    tasks = Task.query.filter_by(user_id=user.id).order_by(Task.created_at.desc()).all()
    
    # Real-time analysis
    total_tasks = len(tasks)
    completed_tasks = len([t for t in tasks if t.status == 'completed'])
    pending_tasks = total_tasks - completed_tasks
    completion_rate = round((completed_tasks / total_tasks * 100), 1) if total_tasks > 0 else 0
    
    stats = {
        'total': total_tasks,
        'completed': completed_tasks,
        'pending': pending_tasks,
        'completion_rate': completion_rate
    }
    
    return render_template('dashboard.html', user=user, tasks=tasks, stats=stats)

# CRUD Routes for Tasks
@auth.route('/task/add', methods=['POST'])
def add_task():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    title = request.form.get('title', '').strip()
    description = request.form.get('description', '').strip()
    priority = request.form.get('priority', 'medium')
    
    if not title:
        flash('Task title is required', 'error')
        return redirect(url_for('auth.dashboard'))
    
    new_task = Task(
        title=title,
        description=description,
        priority=priority,
        user_id=session['user_id']
    )
    db.session.add(new_task)
    db.session.commit()
    
    flash('Task added successfully', 'success')
    return redirect(url_for('auth.dashboard'))

@auth.route('/task/<int:task_id>/toggle', methods=['POST'])
def toggle_task(task_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    task = Task.query.filter_by(id=task_id, user_id=session['user_id']).first()
    if not task:
        flash('Task not found', 'error')
        return redirect(url_for('auth.dashboard'))
    
    task.status = 'completed' if task.status == 'pending' else 'pending'
    db.session.commit()
    
    return redirect(url_for('auth.dashboard'))

@auth.route('/task/<int:task_id>/delete', methods=['POST'])
def delete_task(task_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    task = Task.query.filter_by(id=task_id, user_id=session['user_id']).first()
    if task:
        db.session.delete(task)
        db.session.commit()
        flash('Task deleted', 'success')
    
    return redirect(url_for('auth.dashboard'))

@auth.route('/task/<int:task_id>/edit', methods=['POST'])
def edit_task(task_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    task = Task.query.filter_by(id=task_id, user_id=session['user_id']).first()
    if not task:
        flash('Task not found', 'error')
        return redirect(url_for('auth.dashboard'))
    
    task.title = request.form.get('title', task.title).strip()
    task.description = request.form.get('description', task.description).strip()
    task.priority = request.form.get('priority', task.priority)
    db.session.commit()
    
    flash('Task updated', 'success')
    return redirect(url_for('auth.dashboard'))