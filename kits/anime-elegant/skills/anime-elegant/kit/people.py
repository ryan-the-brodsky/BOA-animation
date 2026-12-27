"""people.py: the bodies, for the posable figure of the main plugin (Stage.md, "who"). A scene says only who and which pose.
film_head: the drawn head (top of the hair to the chin) over the true one: women stand 6.5 heads high in this style, men 7. Shoulders are drawn slighter than in life, hence `build`.

Your own people: people.PEOPLE['name'] = dict(sex=, age=, height=, kg=, ...) before the first poses(). muscle, build (-1.5 slight to 1.5 broad), weight (0 to 1, where the weight sits): Stage.md has the words."""
PEOPLE = {
    'lady':      dict(sex='f', age=30, height=1.65, kg=55, build=-1.4, film_head=1.18),
    'gentleman': dict(sex='m', age=30, height=1.80, kg=68, build=-1.1, film_head=1.12),
}
