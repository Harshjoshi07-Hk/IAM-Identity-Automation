import requests

import os
from dotenv import load_dotenv

# Load the keys from your .env file
load_dotenv()

# --- CONFIGURATION (Safe Version) ---
# Now we "fetch" the secrets from your Mac's environment
TENANT_ID = os.getenv("AZURE_TENANT_ID")
CLIENT_ID = os.getenv("AZURE_CLIENT_ID")
CLIENT_SECRET = os.getenv("AZURE_CLIENT_SECRET")

# These are okay to stay as they are not secrets
SOT_URL = "https://gist.githubusercontent.com/Harshjoshi07-Hk/d87d394d24fa3b8b337ff840523ffe58/raw/gistfile1.txt"
ENGINEERING_GROUP_ID = "5d6d221c-694b-43f4-a26f-6176ec9c8579"
MY_DOMAIN = "silkyboy155gmail.onmicrosoft.com"

TOKEN_URL = f"https://login.microsoftonline.com/{TENANT_ID}/oauth2/v2.0/token"
GRAPH_USER_URL = "https://graph.microsoft.com/v1.0/users"
# --- ROOM 1: Getting the Token ---
def get_azure_token():
    payload = {
        'client_id': CLIENT_ID,
        'scope': 'https://graph.microsoft.com/.default',
        'client_secret': CLIENT_SECRET,
        'grant_type': 'client_credentials'
    }
    response = requests.post(TOKEN_URL, data=payload)
    return response.json().get('access_token')

# --- ROOM 2: RBAC Logic ---
def add_user_to_group(user_id, group_id, headers):
    group_url = f"https://graph.microsoft.com/v1.0/groups/{group_id}/members/$ref"
    payload = {"@odata.id": f"https://graph.microsoft.com/v1.0/directoryObjects/{user_id}"}
    res = requests.post(group_url, json=payload, headers=headers)
    if res.status_code == 204:
        print(f"✅ RBAC: User added to Engineering Group.")
    elif res.status_code == 400:
        print(f"ℹ️ RBAC: User already in group.")

# --- ROOM 3: The Main Sync Logic ---
def sync_to_azure():
    print("🚀 STEP 1: Authenticating...")
    token = get_azure_token()
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    print("📡 STEP 2: Fetching HR Data...")
    hr_response = requests.get(SOT_URL)
    hr_users = hr_response.json()
    hr_usernames = [emp['username'].lower() for emp in hr_users]

    # JOINER LOOP (Inside the sync_to_azure room!)
    for emp in hr_users:
        upn = f"{emp['username']}@{MY_DOMAIN}"
        azure_user = {
            "accountEnabled": True,
            "displayName": emp['username'],
            "mailNickname": emp['username'],
            "userPrincipalName": upn,
            "passwordProfile": {"forceChangePasswordNextSignIn": True, "password": "ComplexPassword!2026"}
        }
        
        res = requests.post(GRAPH_USER_URL, json=azure_user, headers=headers)
        
        # Check if created successfully
        if res.status_code == 201:
            print(f"✅ JOINER: Created {emp['username']}")
            new_id = res.json().get('id')
            # APPLY RBAC
            if emp.get('job') == "Engineer":
                add_user_to_group(new_id, ENGINEERING_GROUP_ID, headers)
        else:
            print(f"🔄 SYNC: {emp['username']} is already present.")

    # LEAVER LOGIC (Also inside the sync_to_azure room!)
    print("🔍 STEP 3: Checking for Leavers...")
    all_az = requests.get(GRAPH_USER_URL, headers=headers).json().get('value', [])
    for az_user in all_az:
        az_upn = az_user.get('userPrincipalName', '')
        if not az_upn: continue
        prefix = az_upn.split('@')[0].lower()
        if prefix not in hr_usernames and prefix not in ['admin', 'iam-bot', 'harishjoshi']:
            print(f"🚨 LEAVER: Disabling {prefix}...")
            requests.patch(f"{GRAPH_USER_URL}/{az_user['id']}", json={"accountEnabled": False}, headers=headers)

# --- START THE ENGINE ---
if __name__ == "__main__":
    sync_to_azure()