ITEM_CODES = {
    "headline": "SA0",
    "core": "SA0L1E",
    "food_at_home": "SAF11",
    "food_away_from_home": "SEFV",
    "energy_commodities": "SACE",
    "energy_services": "SEHF",
    "core_goods": "SACL1E",
    "core_services": "SASLE",
    "gasoline": "SETB01",
    "shelter": "SAH1",
    "rent": "SEHA",
    "oer": "SEHC",
    "new_vehicles": "SETA01",
    "used_cars": "SETA02",
    "apparel": "SAA",
    "airline_fares": "SETG01",
    "medical_care_services": "SAM2"
}

SEASONALLY_ADJUSTED = "CUSR0000"
NOT_SEASONALLY_ADJUSTED = "CUUR0000"

SERIES = {}

for name, code in ITEM_CODES.items():
    SERIES[f"{name}_sa"] =  f"{SEASONALLY_ADJUSTED}{code}"
    SERIES[f"{name}_nsa"] =  f"{NOT_SEASONALLY_ADJUSTED}{code}"

if __name__ == "__main__":
   print(len(SERIES))
   print(SERIES["core_sa"])
   print(SERIES["used_cars_nsa"])