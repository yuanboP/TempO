import pathlib

ADDITION = """

from .timeline import arrange


def render_timeline(client, posts):
    return [post_view(client, post) for post in arrange(posts)]
"""

path = pathlib.Path("feedlib/views.py")
path.write_text(path.read_text() + ADDITION)
