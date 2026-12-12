"""Print and verify the two eight-region audits in manuscript Figure 1c."""
from plot_exposure_figure import counts_for_example


def milestones(stages):
    opened = {}
    for step in stages:
        for label in step['milestone'].split(', '):
            if label:
                opened[label] = step['opening']
    return tuple(opened[key] for key in ('D','I','C'))


if __name__ == '__main__':
    expected = [(2,5,5),(8,4,8)]
    observed = [milestones(stages) for stages in counts_for_example()]
    if observed != expected:
        raise ValueError(f'Figure 1c audit milestones changed: {observed}')
    print('order,D,I,C')
    for order, (d,i,c) in enumerate(observed, start=1):
        print(f'{order},{d},{i},{c}')
