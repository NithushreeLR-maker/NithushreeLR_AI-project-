from flask import Flask, render_template, jsonify
import random
import time
import os
import datetime

app = Flask(__name__)

@app.route("/")
def home():
    current = datetime.datetime.now()

    return render_template(
        "index.html",
        date=current.strftime("%d-%m-%Y"),
        time=current.strftime("%H:%M:%S"),
        os_name=os.name
    )


@app.route("/start")
def start_agent():
    current_position = random.randint(1, 4)
    goal_position = 5

    path = []

    while current_position < goal_position:
        current_position += 1
        path.append(current_position)

    return jsonify({
        "start": current_position - len(path),
        "goal": goal_position,
        "path": path,
        "message": "Goal Reached Successfully!"
    })


if __name__ == "__main__":
    app.run(debug=True)