"""The drawings one after another, measured on the body: dead stop, nothing after the arrival, one jump, a stiff trunk, a person who is pushed, a foot that slips. Limits: scripts/chart-limits.csv, most of them measured on professional films."""
import bodies_of


def look(m, P):
    return bodies_of.notes(m, P, {"still", "after", "largest", "trunk", "card", "jump", "slip", "hop", "thrown"}, "The movement in", rest=True)
