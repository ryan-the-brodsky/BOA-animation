scene = dict(
    people=[{'who': 'slim man', 'at': (0, 0), 'face': 10, 'pose': 'lean side', 'side': 'left',
             'right hand': dict(to=(-.54, -.34, 1.2), hold=.07, along='up', elbow='down'),
             'left hand': dict(to=(.42, .02, .98), shape='flat', palm='down', elbow='back out')}],
    things=[dict(name='counter', box=(1.2, .6, .98), at=(.80, .1)),
            dict(name='glass', cylinder=(.07, .14), at=(-.54, -.34, 1.13))],
    camera=dict(at=(-.3, -4.2, 1.4), to=(.1, 0, .95), lens=50),
    light=dict(sun='right front', height=50))
