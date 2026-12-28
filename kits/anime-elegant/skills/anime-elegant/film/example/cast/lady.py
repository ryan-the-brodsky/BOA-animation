"""lady.py: the lady of the kit. She has nobody's face. A person of your own is a file of three lines, and has her portrait, her neck, her whole figure and her back at once. Say only what is different; every number is explained in kit/skull.py:
    from ladies import *
    HER = other(SHE, M=dict(mouth=(60, 190, 852)), lines=("194,656 222,670 262,670", "188,760 208,792 214,828"))
    M, BASE, draw, posed, behind = person('anna', HER, dict(LADY, hair=['#8d8a88', '#625e60', '#454145', '#252228'], dress=['#5b5f7a', '#3d405a', '#292b40', '#151624']), age=60, height=1.60)"""
from ladies import LADY as BASE, M, draw                      # the portrait: C.figure('lady', '34', ...)
from figures import lady as posed, lady_from_behind as behind  # the whole figure on a posed body: posed.py
