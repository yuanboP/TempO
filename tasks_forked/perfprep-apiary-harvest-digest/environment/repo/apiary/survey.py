"""Forage survey.

Turns hive coordinates into forage band codes by matching them against the
parcel register.  The register is a flat list, so the survey folds it into
band centroids before matching anything.
"""

from .parcels import PARCELS


class ForageSurvey:
    """Resolves coordinates to forage bands using a parcel register."""

    def __init__(self, parcels=None):
        self.parcels = tuple(PARCELS if parcels is None else parcels)

    def sweep(self, points):
        """Resolve a batch of ``(easting, northing)`` points to band codes.

        Returns a list of band codes, one per point, in the order given.
        """
        centroids = self._centroids()
        return [_nearest(centroids, e, n) for e, n in points]

    def _centroids(self):
        totals = {}
        for _pid, easting, northing, band in self.parcels:
            acc = totals.get(band)
            if acc is None:
                totals[band] = [easting, northing, 1]
            else:
                acc[0] += easting
                acc[1] += northing
                acc[2] += 1
        out = []
        for band in sorted(totals):
            se, sn, count = totals[band]
            out.append((band, se / float(count), sn / float(count)))
        return out


def _nearest(centroids, easting, northing):
    best_band = None
    best_dist = None
    for band, ce, cn in centroids:
        de = easting - ce
        dn = northing - cn
        dist = de * de + dn * dn
        if best_dist is None or dist < best_dist:
            best_dist = dist
            best_band = band
    return best_band
