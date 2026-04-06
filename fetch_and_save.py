import requests
import pandas as pd

API_KEY = "6d8e052014ff477387a094f796d1c754"
DESCRIPTION = "AllPlayers"
URL = "https://api.sportsdata.io/v3/nfl/scores/json/PlayersByAvailable?key=6d8e052014ff477387a094f796d1c754"

headers = {
    "Ocp-Apim-Subscription-Key": API_KEY
}

def main():
    r = requests.get(URL, headers=headers, timeout=30)
    print("status:", r.status_code)
    r.raise_for_status()

    data = r.json()  # SportsDataIO returns list[dict]

    if not data:
        print("No data returned")
        return

    df = pd.json_normalize(data)

    out_file = f"csv/{DESCRIPTION}.csv"
    df.to_csv(out_file, index=False)

    print(f"Wrote {len(df)} rows to {out_file}")
    print(df.head())

if __name__ == "__main__":
    main()

