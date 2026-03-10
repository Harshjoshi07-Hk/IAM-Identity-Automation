#1. This is our "Authorzed List"

user_list = [
    {"name": "Harish", "job": "IT Admin"},
    {"name": "Alice", "job": "HR Manager"},
    {"name": "Raj", "job": "Manager"},
    
]

for person in user_list :
    if person["job"] == "IT Admin" :
        print (f"Found an IT Admin : {person ['name']}")
new_person ={"name": "Suresh", "job": "HR"}
user_list.append(new_person)
print (f"Total person in team: {len(user_list)}")
  