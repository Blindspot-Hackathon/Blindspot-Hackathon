"""One place to join overflows to their geocoded points.

data/locations.csv is keyed by the address with spacing and case normalised (geocode.key). The raw address in
data/overflows.csv can differ in spacing, so joining on the raw text silently drops a few overflows from every map.
"""
import pandas as pd


def key(a):
    return " ".join(str(a).upper().split())


def overflows_with_points():
    o = pd.read_csv("data/overflows.csv")
    loc = pd.read_csv("data/locations.csv").drop_duplicates("address")
    o["_k"] = o["address"].map(key)
    out = o.merge(loc.rename(columns={"address": "_k"}), on="_k", how="left").drop(columns="_k")
    assert len(out) == len(o), "joining to locations changed the number of overflows"
    return out
