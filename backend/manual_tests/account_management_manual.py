import getpass
import requests

BASE_URL = "http://127.0.0.1:8000/api/auth"

email = input("Test account email: ").strip()
password = getpass.getpass("Current password: ")

session = requests.Session()

print("\n========== LOGIN ==========")

response = session.post(
    f"{BASE_URL}/login",
    json={"email": email, "password": password}
)

assert response.status_code == 200, response.text

token = response.json()["access_token"]
original_name = response.json()["user"]["full_name"]

session.headers.update({
    "Authorization": f"Bearer {token}"
})

print("PASS: Login successful.")

try:
    print("\n========== UPDATE PROFILE ==========")

    response = session.patch(
        f"{BASE_URL}/me",
        json={"full_name": "DocuMind Profile Test"}
    )

    assert response.status_code == 200, response.text
    assert response.json()["full_name"] == "DocuMind Profile Test"

    print("PASS: Profile updated.")

    print("\n========== VERIFY PROFILE ==========")

    response = session.get(f"{BASE_URL}/me")

    assert response.status_code == 200, response.text
    assert response.json()["full_name"] == "DocuMind Profile Test"

    print("PASS: Updated profile retrieved.")

    print("\n========== INVALID CURRENT PASSWORD ==========")

    response = session.post(
        f"{BASE_URL}/change-password",
        json={
            "current_password": "IncorrectPassword123!",
            "new_password": password
        }
    )

    assert response.status_code == 400, response.text

    print("PASS: Incorrect current password rejected.")

    print("\n========== CHANGE PASSWORD ==========")

    new_password = getpass.getpass("Enter a new test password: ")

    response = session.post(
        f"{BASE_URL}/change-password",
        json={
            "current_password": password,
            "new_password": new_password
        }
    )

    assert response.status_code == 200, response.text

    print("PASS: Password changed successfully.")

    print("\n========== VERIFY NEW PASSWORD ==========")

    response = requests.post(
        f"{BASE_URL}/login",
        json={"email": email, "password": new_password}
    )

    assert response.status_code == 200, response.text

    print("PASS: New password login successful.")

    print("\n========== VERIFY OLD PASSWORD ==========")

    response = requests.post(
        f"{BASE_URL}/login",
        json={"email": email, "password": password}
    )

    assert response.status_code == 401, response.text

    print("PASS: Old password rejected.")

finally:
    print("\n========== RESTORE ORIGINAL PROFILE NAME ==========")

    response = session.patch(
        f"{BASE_URL}/me",
        json={"full_name": original_name}
    )

    if response.status_code == 200:
        print("PASS: Original profile name restored.")
    else:
        print("WARNING: Could not restore original name.")
        print(response.text)
