import csv
import os
import zipfile
import pandas as pd
import requests
from requests.exceptions import RequestException

intermediate_zip_name: str = "intermediate.zip"

daily_rates_url: str = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref.zip"
historic_rates_url: str = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip"

daily_rates_filename: str = "eurofxref.csv"
historic_rates_filename: str = "eurofxref-hist.csv"

currencies: list[str] = ["USD", "SEK", "GBP", "JPY"]


def get_currency_rates(url: str) -> None:
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()

        with open(intermediate_zip_name, "wb") as intermediate_file:
            intermediate_file.write(response.content)

        with zipfile.ZipFile(intermediate_zip_name, "r") as zip_file:
            zip_file.extractall()
    except RequestException as e:
        raise RuntimeError(f"Network error downloading {url}: {e}") from e
    except zipfile.BadZipFile as e:
        raise RuntimeError(f"Failed to extract zip file from {url}: {e}") from e
    except OSError as e:
        raise RuntimeError(f"File I/O error: {e}") from e
    finally:
        try:
            os.remove(intermediate_zip_name)
        except FileNotFoundError:
            pass


def parse_csv_data(filename: str, currencies: list[str]) -> dict[str, list[float]]:
    cleared_data: dict[str, list[float]] = {currency: [] for currency in currencies}
    try:
        with open(filename, encoding="UTF-8") as file:
            csv_file = csv.DictReader(file)

            for row in csv_file:
                row = {k.strip(): v for k, v in row.items()}
                for currency in currencies:
                    if currency not in row:
                        raise KeyError(f"Currency '{currency}' not found in {filename}")
                    cleared_data[currency].append(float(row[currency]))
    except FileNotFoundError as e:
        raise FileNotFoundError(f"CSV file not found: {filename}") from e

    return cleared_data


def main() -> None:
    try:
        get_currency_rates(daily_rates_url)
        get_currency_rates(historic_rates_url)

        daily_rates: dict[str, list[float]] = parse_csv_data(daily_rates_filename, currencies)
        historic_rates: dict[str, list[float]] = parse_csv_data(historic_rates_filename, currencies)

        for filename in [daily_rates_filename, historic_rates_filename]:
            os.remove(filename)

        historic_averages: dict[str, float] = {
            c: sum(historic_rates[c]) / len(historic_rates[c]) for c in currencies
        }
        daily_latest_rates: list[float] = [daily_rates[c][0] for c in currencies]

        complete_data: dict[str, list] = {
            "Currency Code": currencies,
            "Rate": daily_latest_rates,
            "Mean Historical Rate": [historic_averages[c] for c in currencies],
        }

        df: pd.DataFrame = pd.DataFrame(complete_data)
        with open("exchange_rates.html", "w", encoding="utf-8") as table_file:
            table_file.write(df.to_html(index=False))

        print("HTML table generated successfully: exchange_rates.html")
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()


