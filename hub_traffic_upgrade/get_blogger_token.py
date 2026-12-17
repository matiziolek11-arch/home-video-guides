"""
One-time helper to get BLOGGER_REFRESH_TOKEN for autopilot (free)
Run locally on your PC (not GitHub), needs client JSON from Google Cloud:
  1. console.cloud.google.com -> Create Project -> Enable Blogger API v3
  2. Credentials -> Create OAuth 2.0 Client ID -> Desktop App -> Download JSON -> save as client.json
  3. python hub_traffic_upgrade/get_blogger_token.py --client client.json
Opens browser, you login, grants https://www.googleapis.com/auth/blogger scope, prints refresh_token to paste in GitHub Secrets
"""
import argparse, json, pathlib
from google_auth_oauthlib.flow import InstalledAppFlow
SCOPES=["https://www.googleapis.com/auth/blogger"]

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--client", required=True, help="path to OAuth client json")
    args=p.parse_args()
    flow=InstalledAppFlow.from_client_secrets_file(args.client, SCOPES)
    creds=flow.run_local_server(port=0)
    print("\n=== COPY THESE TO GITHUB SECRETS ===")
    print(f"BLOGGER_CLIENT_ID={creds.client_id}")
    print(f"BLOGGER_CLIENT_SECRET={creds.client_secret}")
    print(f"BLOGGER_REFRESH_TOKEN={creds.refresh_token}")
    # get blogId
    try:
        import requests
        # need access token
        creds.refresh(None)
        tok=creds.token
        print(f"BLOGGER_ACCESS_TOKEN={tok} (short lived, optional)")
        # try list blogs
        r=requests.get("https://www.googleapis.com/blogger/v3/blogs/byUrl", params={"url": input("Enter your blog URL e.g. https://yourblog.blogspot.com : ").strip()}, headers={"Authorization": f"Bearer {tok}"})
        print("Blog lookup:", r.text[:500])
        if r.ok:
            print(f"BLOGGER_BLOG_ID={r.json().get('id')}")
    except Exception as e:
        print("lookup skip:", e)

if __name__=="__main__":
    main()
