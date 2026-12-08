# Service window arithmetic.
#
# A valve falls due `service_interval` days after it was last serviced. The
# bench calendar pushes a due day off any blackout day and opens a grace tail
# behind it.


class ServiceCalendar:
    def __init__(self, blackout_days=(), grace_days=7):
        self.blackout_days = frozenset(blackout_days)
        self.grace_days = grace_days

    def window_from(self, due_day):
        day = due_day
        while day in self.blackout_days:
            day += 1
        return (day, day + self.grace_days)


def service_window_for(row, calendar):
    due = row["last_service_day"] + row["service_interval"]
    return calendar.window_from(due)


def render_window(window):
    return "%d-%d" % (window[0], window[1])
