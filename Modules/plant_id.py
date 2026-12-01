def is_valid_id(plant_id, sectors=None):
    parts = plant_id.split("-")

    if len(parts) != 3:
        return False
    if parts[0] != "PL":
        return False

    place = parts[1]
    if len(place) != 2:
        return False
    if not place[0].isalpha():
        return False
    if not place[1].isdigit():
        return False

    # sectors count from 1, so A0 is never real, and anything past your sector count is a typo
    if sectors is not None:
        if int(place[1]) < 1 or int(place[1]) > sectors:
            return False

    spot = parts[2]
    if len(spot) != 3:
        return False
    if not spot[0].isdigit():
        return False
    if not spot[1].isalpha():
        return False
    if not spot[2].isdigit():
        return False

    return True
