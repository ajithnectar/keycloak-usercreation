import csv
import requests

# --- CONFIG ---
KEYCLOAK_URL = "http://localhost:8080"
REALM = "nectar"
CLIENT_ID = "nectar_client"
CLIENT_SECRET = "02Xgis6lRfvmE0xOtlPm7KUF5MZ71KeB"
CSV_FILE = "user.csv"   
CREATED_FILE = "created_users.txt"
ALL_USERS_FILE = "all_user_ids.txt"
DEFAULT_PASSWORD = "NecUser@876"

# --- GET ACCESS TOKEN ---
def get_access_token():
    url = f"{KEYCLOAK_URL}/realms/{REALM}/protocol/openid-connect/token"
    payload = {
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "grant_type": "client_credentials"
    }
    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    response = requests.post(url, data=payload, headers=headers, verify=False)
    response.raise_for_status()
    return response.json()["access_token"]

# --- FIND EXISTING USER ID ---
def get_user_id(username, token):
    url = f"{KEYCLOAK_URL}/admin/realms/{REALM}/users"
    headers = {"Authorization": f"Bearer {token}"}
    params = {"username": username}
    response = requests.get(url, headers=headers, params=params, verify=False)
    if response.status_code == 200 and response.json():
        return response.json()[0]["id"]  # return first matching user
    return None

# --- CREATE USER ---
def create_user(user_row, token):
    url = f"{KEYCLOAK_URL}/admin/realms/{REALM}/users"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    # Ensure all fields are strings and strip whitespace
    username = str(user_row.get("username", "")).strip()
    firstName = str(user_row.get("firstName", "")).strip()
    lastName = str(user_row.get("lastName", "")).strip()
    email = str(user_row.get("email", "")).strip()
    user_data = {
        "username": username,
        "enabled": True,
        "firstName": firstName,
        "lastName": lastName,
        "email": email,
        "credentials": [{
            "type": "password",
            "value": DEFAULT_PASSWORD,
            "temporary": False
        }]
    }
    response = requests.post(url, json=user_data, headers=headers, verify=False)
    if response.status_code == 201:
        location = response.headers.get("Location", "")
        user_id = location.split("/")[-1] if location else "UNKNOWN"
        print(f"✅ User '{username}' created (ID: {user_id})")
        with open(CREATED_FILE, "a") as f:
            f.write(f"{username},{user_id}\n")
        return user_id
    elif response.status_code == 409:
        print(f"⚠️ User '{username}' already exists.")
        return get_user_id(username, token)
    else:
        print(f"❌ Failed to create '{username}': {response.status_code}, {response.text}")
        return None

# --- MAIN ---
def main():
    token = get_access_token()
    with open(ALL_USERS_FILE, "w") as f_all:  # reset file
        f_all.write("username,userId\n")

    with open(CSV_FILE, newline='') as csvfile:
        reader = csv.DictReader(csvfile)
        if "username" not in reader.fieldnames:
            raise ValueError("CSV must have a 'username' column")
        for row in reader:
            username = row["username"].strip()
            if username:
                user_id = create_user(row, token)
                if user_id:
                    with open(ALL_USERS_FILE, "a") as f_all:
                        f_all.write(f"{username},{user_id}\n")

if __name__ == "__main__":
    main()
