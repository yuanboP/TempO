"""A finished lay as it sits on the loft books."""

from ropewalk.hemp import count_kind, count_yarns, yarn_run


class Lay:
    """One rope as booked after the walk: root mark plus the loft totals."""

    def __init__(self, root, walk_id=""):
        self.root = root
        self.walk_id = walk_id
        self.run = yarn_run(root)
        self.yarn_count = count_yarns(root)
        self.strand_count = count_kind(root, "strand")
        self.hawser_count = count_kind(root, "hawser")
        self.cable_count = count_kind(root, "cable")

    def yarn_run(self):
        return self.run

    def label(self):
        if self.walk_id:
            return "%s:%s" % (self.walk_id, self.root.mark)
        return self.root.mark
