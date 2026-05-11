from flask import Blueprint, request, jsonify
from models.task_model import Task
from app import db

task = Blueprint('task', __name__)


# Add Task
@task.route('/add_task', methods=['POST'])
def add_task():

    data = request.get_json()

    new_task = Task(
        title=data.get('title'),
        description=data.get('description'),
        priority=data.get('priority'),
        status=data.get('status')
    )

    db.session.add(new_task)
    db.session.commit()

    return jsonify({
        "message": "Task added successfully"
    })


# Get All Tasks
@task.route('/tasks', methods=['GET'])
def get_tasks():

    tasks = Task.query.all()

    output = []

    for t in tasks:
        task_data = {
            "id": t.id,
            "title": t.title,
            "description": t.description,
            "priority": t.priority,
            "status": t.status
        }

        output.append(task_data)

    return jsonify(output)


# Update Task
@task.route('/update_task/<int:id>', methods=['PUT'])
def update_task(id):

    task = Task.query.get(id)

    if not task:
        return jsonify({
            "message": "Task not found"
        }), 404

    data = request.get_json()

    task.title = data.get('title')
    task.description = data.get('description')
    task.priority = data.get('priority')
    task.status = data.get('status')

    db.session.commit()

    return jsonify({
        "message": "Task updated successfully"
    })


# Delete Task
@task.route('/delete_task/<int:id>', methods=['DELETE'])
def delete_task(id):

    task = Task.query.get(id)

    if not task:
        return jsonify({
            "message": "Task not found"
        }), 404

    db.session.delete(task)
    db.session.commit()

    return jsonify({
        "message": "Task deleted successfully"
    })