import json


def main():
    print("Starting program...", flush=True)

    import requests

    print("Requests imported successfully.", flush=True)

    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": 41.1329,
        "longitude": -73.7926,
        "daily": "temperature_2m_max,temperature_2m_min",
        "temperature_unit": "fahrenheit",
        "timezone": "America/New_York",
        "forecast_days": 7,
    }

    print("Connecting to Open-Meteo...", flush=True)

    try:
        response = requests.get(url, params=params, timeout=30)
        print("Response received!", flush=True)

        response.raise_for_status()
        data = json.loads(response.text)

        print("Connection successful!")
        print(data)

    except requests.exceptions.Timeout:
        print("Connection timed out.")

    except (requests.exceptions.RequestException, json.JSONDecodeError) as error:
        print("Connection failed:", error)

    print("Program finished.")


if __name__ == "__main__":
    main()
