"""Was this scene planned with the bible of the film in hand? Its first page says why the film exists, which tones it has, what drawing does in each of them, what never changes. Whoever plans without it plans any film at all, and nobody notices
before it is drawn. So the order of a planner and of a drawer begins with it (line.py), and here a plan is refused until each scene says three short things: its tone, what drawing does there that a camera could not, and what looks different
from the scene before (bible.py, ASKS). Only a film whose about.json, or the line.json above it, names a bible has this gate.
A program sees that they are there, that the bible knows the tone, and that nothing was copied. Whether they are any good it cannot see."""
import bible

READS = {"", ".md", ".txt", ".html", ".json"}                  # what a program can read. Of anything else the names of the tones are not compared


def named(M):
    """Is there such a gate in this film? Of a file from elsewhere nobody has planned anything here; a film with a machine of its own names the page of its plan in about.json, or has a register."""
    return bible.first_page(M.home) is not None and (M.made or bool(M.about.get("plan")) or (M.home / "register").is_dir())


def look(M, P):
    page = bible.first_page(M.home)
    if page is None:                                           # somebody goes through the whole table, also through what this film has not
        return {}
    if not page.is_file():
        return {p.key: {"weight": 3, "say": f"The bible of this film, {page}, is not there. Put it there, or say in about.json where it is: \"bible\": \"PATH\", or \"no, and why\""} for p in P}
    if not M.made and not M.about.get("plan"):
        return {p.key: {"open": "about.json does not say where the plan of this film stands (\"plan\": \"script.md\"), so nobody can see whether it was made with the bible in hand"} for p in P}
    bad = bible.by_the_bible(page.read_text(encoding="utf-8", errors="replace") if page.suffix.lower() in READS else None, bible.parts(M))
    at = lambda k: f"\"{bible.PART}\" at the top of boards/{k}.json" if M.made else f"\"## From the bible\" in {M.about.get('plan')}"
    return {k: {"weight": 3, "say": f"Planned without the bible of the film ({page}): {'; '.join(L)}. Its place: {at(k)}, with {', '.join(bible.ASKS)}"} for k, L in bad.items()}
