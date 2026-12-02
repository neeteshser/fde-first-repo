name = input("Agent name: ")
calls = int(input("calls handled: "))
target =40

if calls >= target:
    print(f"Agent {name} has met the target with {calls} calls handled.")   
else:
    print(f"Agent {name} has not met the target. {calls} calls handled, target is {target}.")    
