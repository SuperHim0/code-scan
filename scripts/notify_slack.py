#!/usr/bin/env python3
import argparse, requests, json

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--webhook", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--text", required=True)
    args = ap.parse_args()

    payload = {
      "text": f"*{args.title}*\n{args.text}"
    }
    r = requests.post(args.webhook, data=json.dumps(payload), headers={"Content-Type":"application/json"}, timeout=15)
    r.raise_for_status()

if __name__ == "__main__":
    main()
