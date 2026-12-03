"""Check anonymous and Microsoft Entra authenticated climate API requests."""

import argparse
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from msal import PublicClientApplication


ENDPOINTS = {
    "AWS": "https://uu6b3dwhd9.execute-api.ap-southeast-2.amazonaws.com/climate-summary?city=Nagpur%2CIN",
    "Azure": "https://greentech-climate-mohammad-g2fydma5hxf4gcgn.eastasia-01.azurewebsites.net/climate-summary?city=Nagpur%2CIN",
}


def check(label, url, token=None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    mode = "with token" if token else "without token"
    try:
        with urlopen(Request(url, headers=headers), timeout=25) as response:
            result = json.load(response)
            print(f"{label} {mode}: HTTP {response.status}")
            if token:
                print(json.dumps(result, indent=2))
            return bool(token) and response.status == 200 and result.get("city") == "Nagpur,IN"
    except HTTPError as error:
        print(f"{label} {mode}: HTTP {error.code}")
        return not token and error.code == 401
    except (URLError, TimeoutError, ValueError, AttributeError) as error:
        print(f"{label} {mode}: {error}")
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", choices=ENDPOINTS, help="Only check the selected provider")
    args = parser.parse_args()
    endpoints = {args.provider: ENDPOINTS[args.provider]} if args.provider else ENDPOINTS
    tenant = input("Directory (tenant) ID: ").strip()
    api_id = input("GreenTech Climate API application (client) ID: ").strip()
    client_id = input("GreenTech Test Client application (client) ID: ").strip()
    application = PublicClientApplication(
        client_id, authority=f"https://login.microsoftonline.com/{tenant}"
    )
    anonymous = [check(label, url) for label, url in endpoints.items()]
    result = application.acquire_token_interactive(scopes=[f"api://{api_id}/climate.read"])
    token = result.get("access_token")
    if not token:
        print(result.get("error_description", result.get("error", "No access token returned.")))
        return 1
    authenticated = [check(label, url, token) for label, url in endpoints.items()]
    if all(anonymous + authenticated):
        print("PASS: anonymous calls were rejected and the Entra access token was accepted.")
        return 0
    print("Some checks failed. Review the status codes above.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
