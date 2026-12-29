import json
from collections import Counter

case = "startup"
counts = Counter()


def log(event, **args):
    import os

    line = "PROBE " + json.dumps(dict(case=case, event=event, **args), default=str)
    os.write(1, (line + "\n").encode())
