tasks = ["review", "write", "test", "deploy"]
tasks.append("document")  # Add a new task
tasks[1] ="run tests"  # Modify an existing task
print("Tasks list:", tasks)

print(tasks[0], len(tasks))  # Output: review 5

agent = {"name": "Alice",
"calls_handled": 45}
agent["calls_handled"] += 1  # Update the number of calls handled
print(agent["name"], agent["calls_handled"])    # Output: Agent: {'name': 'Alice', 'calls_handled': 46}
print(agent.get("shift", "No shift assigned"))  # Output: No shift assigned