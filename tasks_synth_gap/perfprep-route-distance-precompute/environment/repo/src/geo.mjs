// Geographic points and great-circle math.

const EARTH_RADIUS_KM = 6371.0088;

function toRadians(deg) {
  return (deg * Math.PI) / 180;
}

export class GeoPoint {
  constructor(lat, lon) {
    if (!Number.isFinite(lat) || !Number.isFinite(lon)) {
      throw new TypeError("invalid coordinates: " + lat + ", " + lon);
    }
    this.lat = lat;
    this.lon = lon;
  }

  distanceTo(other) {
    const phi1 = toRadians(this.lat);
    const phi2 = toRadians(other.lat);
    const dPhi = toRadians(other.lat - this.lat);
    const dLambda = toRadians(other.lon - this.lon);
    const h =
      Math.sin(dPhi / 2) ** 2 +
      Math.cos(phi1) * Math.cos(phi2) * Math.sin(dLambda / 2) ** 2;
    return 2 * EARTH_RADIUS_KM * Math.asin(Math.sqrt(h));
  }

  toString() {
    return "(" + this.lat.toFixed(5) + ", " + this.lon.toFixed(5) + ")";
  }
}
