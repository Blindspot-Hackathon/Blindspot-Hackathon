"""Where an overflow went, from the city's free-text field. Shared by the page builders."""


def flow(s):
    """0 stayed on site, 1 entered a storm sewer, 2 reached or was near water, 3 not recorded."""
    t = str(s).lower().replace("’", "'")
    if "storm" in t:
        return 0 if ("contained on sit" in t or "cont'd on site" in t) and "not cont" not in t else 1
    if "within 5" in t or t.strip() == "drainage ditch" or ("bayou" in t and "not" not in t):
        return 2
    return 0 if "cont" in t else 3


def went(raw):
    """The city's Flow Location field: 0 contained on site, 1 storm sewer, 2 bayou/ditch/within 5 ft, 3 not stated."""
    for cell in raw.split(" | "):
        c = cell.lower().strip()
        if "not contained" in c:
            return 1
        if "contained" in c:
            return 0
        if "within 5" in c or "bayou/surface" in c or c == "drainage ditch":
            return 2
        if c.startswith("storm sewer") or ("cross" in c and "connection" in c):
            return 1
    return 3
