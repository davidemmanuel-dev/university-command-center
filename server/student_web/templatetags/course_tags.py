"""Course colours (UniCommand 2.0): each course shows one of eight colours, the student's own choice or,
when none is chosen, an automatic one that stays the same for that course. Display only."""
from django import template

from academics.models import COURSE_COLOURS

register = template.Library()

# Names shown in the course form, in the design's order (docs/design/unicommand-2.0, "course 1-8").
COLOUR_NAMES = ('Blue', 'Violet', 'Teal', 'Amber', 'Pink', 'Olive', 'Cyan', 'Orange')


def colour_of(course):
    """1-8: the saved colour, or an automatic one taken from the course's own id (never saved)."""
    chosen = getattr(course, 'colour', None)
    if chosen:
        return chosen
    identifier = getattr(course, 'pk', None)
    return int(identifier.hex[:8], 16) % COURSE_COLOURS + 1 if identifier else 1


@register.filter
def course_colour(course):
    return colour_of(course)
