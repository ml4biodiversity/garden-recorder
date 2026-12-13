"""
@File  : test_birdnet3.py
@Date  : 12/13/26  9:52 AM
@License: See license file is in the root of the repository.
@Desc  :

Copyright (c) Aki Härmä, DACS, Maastricht University, 2026.
"""
import os
import pandas as pd
import birdnet
from pathlib import Path
from progress.bar import Bar

class BirdNetModel:
    def __init__(self, lat, lon):
        self.geo = birdnet.load("geo", "3.0", "onnx")
        self.acoustic = birdnet.load("acoustic", "3.0", "onnx")
        expected = self.geo.predict(lat, lon).to_set()
        self.species = expected & set(self.acoustic.species_list)

    def set_week(self, week_number):
        expected = self.geo.predict(lat, lon, week=week_number).to_set()
        self.species = expected & set(self.acoustic.species_list)

    def detect(self, afile):
        result = self.acoustic.predict(afile, custom_species_list=self.species)
        return result.to_dataframe()


#if __name__ == "__main__":

fpath = "/media/kakskyt/data/gardenFiles/GardenFiles23/GardenFiles23/"

if os.path.exists("./meta_files.txt"):
    with open("meta_files.csv", "r") as f:
        files = f.readlines()
else:
    print("Searching meta files")
    files = [str(x) for x in Path(fpath).rglob("*_metadata.xlsx")]
    with open("meta_files.csv", "w") as f:
        f.writelines(files)


print(f"Found {len(files)} files")

for ff in files:
    print(f"Processing {ff}")
    d = pd.read_excel(ff, index_col=0)
    if "birdnet3_1" in d.columns:
        print(f"{ff} has a Birdnet column - skipping")
        continue
    lat = d.loc[0, "lat"]
    lon = d.loc[0, "lon"]
    BNM = BirdNetModel(lat, lon)
    # week_number = item["datetime"].week
    flist = [fpath + x.replace("er_path/", "") for x in d["filename"].values]

    d["birdnet3_1"] = ""
    d["birdnet3_2"] = ""
    d["birdnet3_conf"] = 0

    res = BNM.detect(flist)
    gres = res[["input","species_name"]].groupby("input")
    for name, group in gres:
        sname = name.replace(fpath,"")
        row = d[d["filename"].apply(lambda x: x.find(sname)>-1)].index.values[0]
        try:
            d.loc[row, "birdnet3_1"] = group.iloc[0]["species_name"]
            d.loc[row, "birdnet3_conf"] = group.iloc[0]["confidence"]
            d.loc[row, "birdnet3_2"] = group.iloc[1]["species_name"]
        except:
            pass

    d.to_excel(ff, index=False)
