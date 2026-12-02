customer_name = "John Doe"
open_tickets = 5
avg_wait_time = 15.2  # in minutes
is_premium_customer = True

print(f"Customer Name: {customer_name}")
print(f"Open Tickets: {open_tickets}")
print(f"Average Wait Time: {avg_wait_time} minutes")
if is_premium_customer:
    print("Customer is a premium member.")  

print(type(customer_name))  # Output: <class 'str'>
print(type(open_tickets))  # Output: <class 'int'>
print(type(avg_wait_time))  # Output: <class 'float'>
print(type(is_premium_customer))  # Output: <class 'bool'>