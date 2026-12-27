# arm-piece-missing | Half a forearm is gone for a drawing or two
group: arms
looks: a hole in the arm that flashes by
when: any moving limb that a program joins or cuts from shapes
words: hole gap forearm piece missing gone flash blink bite
why: Joining or cutting shapes can return a shape with a piece missing, and it reports no error.
do: After every such step test a point that must lie inside. If it does not, repeat with a tiny shift.
  A test that only asks whether the picture is filled does not notice it.
ask: Is the arm whole in every drawing?
check: filmcheck.py pops
