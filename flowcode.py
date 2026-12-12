"""Where an overflow went, from the city's free-text field. Shared by the page builders."""


def flow(s):
    """0 stayed on site, 1 entered a storm sewer, 2 reached or was near water, 3 not recorded."""
    t = str(s).lower().replace("’", "'")
    if "storm" in t:
        return 0 if ("contained on sit" in t or "cont'd on site" in t) and "not cont" not in t else 1
    if "within 5" in t or t.strip() == "drainage ditch" or ("bayou" in t and "not" not in t):
        return 2
    return 0 if "cont" in t else 3
