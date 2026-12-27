scene = dict(
    people=[{'who': 'woman', 'name': 'anna', 'at': (-.35, 0), 'face': 25, 'pose': 'sit', 'on': .46, 'look': ('ben', 'nose bridge'), 'short': 'yes',
             'left arm': dict(on=(-.10, -.24, .75), toward='right forward', palm=80), 'right arm': dict(on=(-.62, -.20, .75), toward=(.55, -.8, 0), palm=80)},
            {'who': 'man', 'name': 'ben', 'at': (.40, .05), 'face': -20, 'look': ('anna', 'nose bridge'), 'left hand': dict(to='left hip', elbow='out back'),
             'right hand': dict(to=('anna', 'left shoulder'))}],
    things=[dict(name='table', box=(1.4, .7, .04), at=(-.35, -.55, .71)), dict(name='chair', box=(.42, .42, .44), at=(-.35, .05))],
    camera=dict(at=(0, -4, 1.4), to=(0, 0, 1.0), lens=45), light=dict(sun='left front', height=45))
