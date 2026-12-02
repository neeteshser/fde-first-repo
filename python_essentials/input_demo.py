name = input("Your Name: ")
calls_handled = int(input("Calls handled: "))
target_calls = 40
calls = int(calls_handled)
target = 40

print(f"Agent {name} has handled {calls} calls.")       

print(f"you need {target - calls} more calls to reach the target of {target} calls.") if calls < target else print(f"Congratulations! Agent {name} has met the target with {calls} calls handled.")