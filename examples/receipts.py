"""Example: fetch and display all receipts."""

import os
from action_api import ActionClient

email = os.environ.get("ACTION_EMAIL", "your@email.com")
password = os.environ.get("ACTION_PASSWORD", "your_password")

client = ActionClient()
client.login(email, password)

user = client.get_current_user()
print(f"Logged in as: {user['currentUser']['firstName']} {user['currentUser']['lastName']}")
print(f"Email: {user['currentUser']['email']}\n")

receipts = client.get_all_receipts()
print(f"Found {len(receipts)} receipts:\n")

total_spent = 0
for r in receipts:
    dt = r["dateTime"][:10]
    store = r["store"]["name"]
    amount = r["price"]["total"]
    total_spent += amount
    print(f"  {dt}  {store:<20}  EUR {amount:>7.2f}")

print(f"\n  {'Total spent:':<33}  EUR {total_spent:>7.2f}")
