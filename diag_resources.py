from app.models.resource_table import get_resources
t = get_resources()
print("ressources chargées :", len(t._resources))
print("niveaux :", len(t.in_group("levels")), "| effets sonores :", len(t.in_group("sfx")))