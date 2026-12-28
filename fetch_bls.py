import requests
import json
from series import SERIES
import os
import pandas as pd
from utils import DATA_DIR, RAW_DIR
import datetime

URL = "https://api.bls.gov/publicAPI/v2/timeseries/data/"

START_YEAR = 2006
END_YEAR = datetime.date.today().year

def parse_bls(data):
    data_list = []
    for series in data["Results"]["series"]:
        for month in series["data"]:
            data_list.append({"series_id": series["seriesID"], "year": month["year"], "period": month["period"], "value": month["value"]})
    data_df = pd.DataFrame(data_list)
    data_df = data_df[data_df["period"]!="M13"].copy()
    data_df['month'] = data_df['period'].str[1:]
    data_df['date'] = data_df['year'] + "-" + data_df['month'] + "-01"
    data_df['date'] = pd.to_datetime(data_df['date'])
    data_df['value'] = pd.to_numeric(data_df['value'], errors='coerce')
    data_df = data_df.sort_values(['series_id','date'])
    data_df = data_df[['series_id', "date", "value"]]
    data_df = data_df.rename(columns={'value':'index_value'})
    data_df = data_df.reset_index(drop=True)
    return data_df

def period_set(start, end):
    period_list = []
    for i in range(start, end+1, 20):
            period_list.append((i, min(i+19,end)))
    return period_list

def fetch_all(start, end):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    (RAW_DIR / "bls").mkdir(parents=True, exist_ok=True)
    list_of_dfs = []
    date_list = period_set(start, end)
    for dates in date_list:
        path = RAW_DIR / "bls" / f"cpi_{dates[0]}_{dates[1]}.json"
        if path.exists():
            with open(path, "r", encoding="utf-8") as file:
                data = json.load(file)
        else:
            response = requests.post(URL, 
                         json={"seriesid": list(SERIES.values()),
                               "startyear": dates[0],
                               "endyear": dates[1],
                               "catalog": False,
                               "calculations": False,
                               "annualaverage": False,
                               "aspects": False,
                               "registrationkey": os.environ["BLS_API_KEY"]}, 
                         timeout=30
                         )
            response.raise_for_status()
            data = response.json()
            print(data["status"])
            if data["status"] != "REQUEST_SUCCEEDED":
                raise ValueError(f"BLS status {data['status']}: {data.get('message')}")
            with open(path, "w", encoding="utf-8") as file:
                json.dump(data, file, indent=4)
        data_df = parse_bls(data)
        list_of_dfs.append(data_df)
    full_df = pd.concat(list_of_dfs, ignore_index=True)
    full_df = full_df.sort_values(['series_id','date'])
    full_df = full_df.reset_index(drop=True)
    n_unique_series = full_df['series_id'].nunique()
    assert n_unique_series  == len(SERIES), f"Expected {len(SERIES)}, got {n_unique_series}"
    n_dupes = full_df.duplicated(subset=["series_id", "date"]).sum()
    assert n_dupes == 0, f"Number of Duplicates: {n_dupes}"
    missing_values_df = full_df[full_df['index_value'].isna()]
    print(missing_values_df.value_counts('date'))
    print(full_df.groupby("series_id").agg(first=("date", "min"), last=("date","max"), months=("date","size"))) 
    full_df.to_csv(DATA_DIR / "cpi.csv", index=False)

if __name__ == "__main__":
    fetch_all(START_YEAR, END_YEAR)
    