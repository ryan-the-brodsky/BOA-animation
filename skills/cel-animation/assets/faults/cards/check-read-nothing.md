# check-read-nothing | The check found nothing because it read nothing
group: checks
looks: a clean report from a program that crashed, stopped early or read an empty folder
when: running checks, long films in parts, several programs at once, a wrong path
words: check crash crashed nothing ok pass empty error program report failed clean stopped
why: "No faults" and "no pictures" look the same in a report. Three of four parts of one run had crashed.
do: Let every check say at its end how much it has read: frames, shots, first and last number.
  Compare that with the length of the film before you believe the result. Give each check a planted fault first, so that you have seen it say no. A crash must end with another code than "nothing found".
ask: Does the report say how many frames were read, and is it all of them?
check: the last lines of the report against filmcheck.py movie
