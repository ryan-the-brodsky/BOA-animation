"""Who speaks: a child, a young, a grown or an old person, a man or a woman? The bible or the person file knows it. Asked only where one of them says age and sex."""
import ears
import _talk

WHO = ["a boy or a girl, about ten", "a young woman", "a grown woman", "an old woman", "a young man", "a grown man", "an old man"]


def right(one):
    """The number in WHO, and what else counts as right: nobody hears whether somebody is 38 or 42."""
    age, k = one["age"], 1 if one.get("sex") == "f" else 4
    if age < 13:
        return 0, set()
    n = k + (0 if age < 28 else 1 if age < 62 else 2)
    return n, {k + (age >= 20)} | ({k + 1} if age < 40 else set()) | ({k + 2} if age >= 52 else set())


def card(key, shot, file, one, seconds=1.):
    n, near = right(one)
    others = [w for i, w in enumerate(WHO) if i != n and i not in near]      # a neighbour that could be right as well is no wrong answer: it is left away
    return {"key": key, "shot": shot, "file": file, "seconds": seconds, "choices": {"who": [WHO[n], *others]}, "right": {"who": 0}, "tell": {"who": f"The person is {WHO[n]}: take another voice"}}


def cards(m, P, d):
    out = []
    for p in _talk.recorded(m, P):
        one = ears.person(m.home, p.about["who"])
        if one.get("sex") or 0 < one.get("age", 99) < 13:
            out.append(card(p.key, p.shots[0], _talk.save(_talk.file(d, "speaks", p.key), _talk.level(ears.load(p.about["file"]))), one, p.seconds))
    return out


def planted(d):
    out = []
    for i, (sex, _, y) in enumerate(_talk.spoken(d)):
        file = _talk.save(_talk.file(d, "speaks", i), y)
        if i % 5 < 2:                                          # the voice of a man for a woman, or of a grown person for a child
            one = {"sex": "f" if sex == "m" else "m", "age": 40} if i % 5 else {"sex": sex, "age": 9}
            out.append((card(f"p{i}", "x", file, one), {"who": True}))
        else:
            out.append((card(f"p{i}", "x", file, {"sex": sex, "age": 40}), {}))
    return out
