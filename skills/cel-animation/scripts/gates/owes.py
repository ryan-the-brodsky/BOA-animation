"""Does the storyboard say what a drawer would otherwise invent? Hands, key poses, necks, the picture behind an old hair style, the light of a place, its floor plan, the people of a crowd. What is asked: scripts/owed.py. The refusal
carries the form, so no page has to. A finished drawing is not asked about any more: others look at it."""
import json

import composed
import owed

MOST = 14                                                      # so many places are named in one sentence


def _ask(M, P, find, head, tail):
    out = {}
    for p in P:
        try:
            c = owed.scene(M, p.key)
            R = find(M, c) if c.ok else ()                     # a storyboard without shots is named by the gate "board"
        except (KeyError, TypeError, ValueError, AttributeError, IndexError) as e:      # these are asked whenever somebody looks, so one slip of the pen must not stop the line
            out[p.key] = {"weight": 2, "say": f"A field of the storyboard has another form than it should ({type(e).__name__}: {e}), so nobody could ask what it says for whoever draws. board.py check says where. {tail}"}
            continue
        if R:
            shots = [s["shot"] for s in M.shots() if any(s["shot"] in S for S, _ in R)]      # of a person or a place all of them in the film: nobody draws a face of which the plan says nothing
            out[p.key] = {"weight": 2, "units": [p.key], "say": f"{head} {'; '.join(t for _, t in R[:MOST])}{f'; and {len(R) - MOST} more' if len(R) > MOST else ''}. {tail}", "numbers": {"missing": len(R)}, "shots": shots}
    return out


def hands(M, P):
    return _ask(M, P, owed.hands, "Hands that are larger than a twelfth of the picture have no line, or not a whole one:",
                f"In the shot, or in the set-up for all its shots: {owed.form('hands')}. \"touch\": thumb, first finger, the others, and what bears the weight. \"palm\" (where it faces) and \"points\" (the fingers) as the person has them: {', '.join(owed.SIX)}; in is towards the middle "
                "of the own body, front away from the chest. Which side of the hand one sees is worked out from that: cel owed FILM. \"both\" for two hands that do one thing. A hand that tells nothing is better not in the picture, and then the plan says so")


def poses(M, P):
    return _ask(M, P, owed.poses, "Nobody has said what these bodies do:",
                f"In the shot: {owed.form('poses')}. \"turned\": hips, then shoulders, in degrees: 0 looks at us, -90 to the left edge, 90 to the right one, 180 away. \"weight\": on which foot. \"seat\" only for somebody who sits: what it does to thighs and clothes; and \"lap\", in this order of choice: " + "; ".join(f"{k} ({v})" for k, v in owed.LAPS.items()) + ". Take the easier pose: whoever is seen to the waist wins only with a right hand and right joints, so a difficult hand lies on something or is hidden. Two or three strong poses, never one on its way")


def necks(M, P):
    return _ask(M, P, owed.necks, "What lies at the neck?", f"Once for everybody, in the start of \"states\": {owed.form('neck')}. The first word is one of these: " + "; ".join(f"{k} ({v})" for k, v in owed.NECKS.items()))


def models(M, P):
    return _ask(M, P, owed.models, "A new face, and nobody has said what hair, beard and headdress are taken from:",
                f"Once for everybody, in the start of \"states\": \"model\": \"plain\" for somebody who looks like people of today, else {owed.form('model')}: a real picture of that time in the folder of the film, and how it sits there, never the likeness. No such picture to be found? Then give them a plain look: from a word alone (whiskers, a wig) comes something absurd")


def light(M, P):
    return _ask(M, P, owed.light, "A place that is still to be painted lacks its sentence:",
                f"At the top of the storyboard, once for each place: {owed.form('places')}. \"light\": where it comes from; \"dark\": what lies in it; \"stands\": at most {owed.STANDS} things; \"free\": where the floor is free when people come")


def plan(M, P):
    return _ask(M, P, owed.plans, "Where does everybody stand?",
                f"A place with more than {owed.SHOTS} shots has one plan from above, with walls, doors, things, people and every camera: cel places new PLACE KIND FILM (cel places shelf names the kinds), then \"people\" and \"views\" in places/PLACE.plan.json, then cel places plan PLACE FILM and cel places views PLACE FILM. Its views "
                "are the painted sides (\"painting\": \"PLACE_VIEW\"), also when somebody paints them by hand. A place that no plan can show: \"places\": {\"PLACE\": {\"plan\": \"none: why\"}} at the top of the storyboard")


def crowd(M, P):
    return _ask(M, P, owed.crowds, "A crowd is people, and nobody has said who they are:",
                f"At the top of the storyboard, once for the film: {owed.form('crowds')}. In the shot or its set-up: {owed.form('crowd')}. In front 1 to {owed.FRONT} whole people with a name, the same ones in every picture; behind them others, close together: twelve judges found a hall with nine well drawn people alone worse than one that was "
                "full. Is nobody to be seen? \"crowd\": \"none: one only hears them\"")


def picture(M, P):
    kinds = "; ".join(f"{k} ({v})" for k, v in composed.LIGHTS.items())
    return _ask(M, P, composed.pictures, "The plan does not say what the picture is, so whoever draws would light every head alike and fill every corner:",
                f"In the set-up, in the shot only what is different: {json.dumps(composed.FORMS['picture'], ensure_ascii=False)}. \"heads\": which one stands light on dark, which dark on light. \"gap\" between two people or groups. \"lines\" only for a set-up that shows the whole place. "
                f"\"light\" begins with one of these: {kinds}; then hard or soft, from where, and what it covers")


def special(M, P):
    return _ask(M, P, composed.specials, "The plan speaks of something that has to be said exactly:", "In the shot, or in its set-up")


def garment(M, P):
    return _ask(M, P, composed.garments, "Clothes that nobody can draw from their name:", f"Once for everybody, in the start of \"states\": {json.dumps(composed.FORMS['garment'], ensure_ascii=False)}")
