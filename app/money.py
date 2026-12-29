"""Money formatting. Amounts are integer piastres everywhere."""
def fmt(cents) -> str:
    cents = int(cents or 0)
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return "%s%s.%02d" % (sign, format(cents // 100, ","), cents % 100)
