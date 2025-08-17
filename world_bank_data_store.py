import os
import pickle
import pandas_datareader.wb as wb

from constants import END_YEAR, START_YEAR

CACHE_DIR = ".cache"
COUNTRIES_CACHE = os.path.join(CACHE_DIR, "countries.pkl")
INDICATORS_CACHE = os.path.join(CACHE_DIR, "indicators.pkl")
DATA_CACHE = os.path.join(CACHE_DIR, "data.pkl")


class WorldBankDataStore:
    def __init__(self):
        self._countries_df = self._load_or_query(COUNTRIES_CACHE, wb.get_countries)
        self.countries = dict(
            zip(self._countries_df["name"], self._countries_df["iso2c"])
        )
        self._indicator_df = self._load_or_query(INDICATORS_CACHE, wb.get_indicators)
        self.indicators = [
            {"id": row["id"], "name": row["name"]}
            for _, row in self._indicator_df.iterrows()
        ]
        self.iso2c_to_name = {v: k for k, v in self.countries.items()}
        self.cache = self._load_or_query(DATA_CACHE, lambda: {})

    def get_data(self, indicator_code, country_names, start=START_YEAR, end=END_YEAR):
        cache_key = (indicator_code, tuple(sorted(country_names)), start, end)
        if cache_key in self.cache:
            return self.cache[cache_key]

        iso2c_list = [self.countries[c] for c in country_names if c in self.countries]
        if not iso2c_list:
            return None

        print(f"Fetching data {cache_key}...")
        raw = wb.download(
            indicator=indicator_code,
            country=iso2c_list,
            start=start,
            end=end,
        ).reset_index()
        raw["country"] = raw["country"].replace(self.iso2c_to_name)
        self.cache[cache_key] = raw
        with open(DATA_CACHE, "wb") as f:
            pickle.dump(self.cache, f)
        print(f"Data for {cache_key} cached.")

        return raw

    def get_indicator_name(self, indicator_code):
        row = self._indicator_df[self._indicator_df["id"] == indicator_code]
        if not row.empty:
            return row["name"].values[0]
        return indicator_code

    def _load_or_query(self, cache_path, query_func):
        if os.path.exists(cache_path):
            with open(cache_path, "rb") as f:
                return pickle.load(f)
        print(f"Querying {query_func.__name__}...")
        data = query_func()
        os.makedirs(os.path.dirname(cache_path), exist_ok=True)
        with open(cache_path, "wb") as f:
            pickle.dump(data, f)
        return data
