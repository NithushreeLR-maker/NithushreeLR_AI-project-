from flask import Flask, render_template, jsonify
from collections import deque
import datetime
import os

app = Flask(__name__)

# Graph
graph = {
    "A": ["B", "C"],
    "B": ["D", "E"],
    "C": ["F", "G"],
    "D": [],
    "E": [],
    "F": [],
    "G": []
}


@app.route("/")
def home():
    current = datetime.datetime.now()

    return render_template(
        "index.html",
        date=current.strftime("%d-%m-%Y"),
        time=current.strftime("%H:%M:%S"),
        os_name=os.name,
        graph=graph
    )


@app.route("/bfs")
def bfs():

    start_node = "A"

    queue = deque()
    visited = []

    queue.append(start_node)
    visited.append(start_node)

    steps = []

    while queue:

        current_node = queue.popleft()

        steps.append({
            "current": current_node,
            "queue": list(queue),
            "visited": list(visited)
        })

        for neighbour in graph[current_node]:

            if neighbour not in visited:

                queue.append(neighbour)
                visited.append(neighbour)

                steps.append({
                    "current": current_node,
                    "found": neighbour,
                    "queue": list(queue),
                    "visited": list(visited)
                })

    return jsonify({
        "start": start_node,
        "steps": steps,
        "visited": visited,
        "total": len(visited)
    })


if __name__ == "__main__":
    app.run(debug=True)