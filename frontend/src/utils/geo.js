/**
 * Utility functions for custom client-side geospatial projection
 * to project GeoJSON lat/lon coordinates into SVG coordinate space.
 */

/**
 * Calculates the bounding box of a GeoJSON FeatureCollection
 */
export function getBoundingBox(geojson) {
  let minLon = Infinity;
  let minLat = Infinity;
  let maxLon = -Infinity;
  let maxLat = -Infinity;

  if (!geojson || !geojson.features) {
    return { minLon: 72.6, minLat: 15.6, maxLon: 80.9, maxLat: 22.0 }; // Default Maharashtra BB
  }

  const checkPoint = (lon, lat) => {
    if (lon < minLon) minLon = lon;
    if (lat < minLat) minLat = lat;
    if (lon > maxLon) maxLon = lon;
    if (lat > maxLat) maxLat = lat;
  };

  const processCoords = (coords, depth) => {
    if (depth === 0) {
      checkPoint(coords[0], coords[1]);
    } else {
      coords.forEach(c => processCoords(c, depth - 1));
    }
  };

  geojson.features.forEach(feature => {
    if (!feature.geometry) return;
    const { type, coordinates } = feature.geometry;
    if (type === 'Polygon') {
      processCoords(coordinates, 2);
    } else if (type === 'MultiPolygon') {
      processCoords(coordinates, 3);
    }
  });

  // Handle defaults or errors
  if (minLon === Infinity) {
    return { minLon: 72.6, minLat: 15.6, maxLon: 80.9, maxLat: 22.0 };
  }

  // Add padding
  const paddingLon = (maxLon - minLon) * 0.05;
  const paddingLat = (maxLat - minLat) * 0.05;

  return {
    minLon: minLon - paddingLon,
    minLat: minLat - paddingLat,
    maxLon: maxLon + paddingLon,
    maxLat: maxLat + paddingLat
  };
}

/**
 * Creates a projector function that maps [lon, lat] to [x, y] in SVG space
 */
export function createProjector(bbox, width, height) {
  const { minLon, minLat, maxLon, maxLat } = bbox;
  const lonRange = maxLon - minLon;
  const latRange = maxLat - minLat;

  // Preserve aspect ratio
  const mapAspect = lonRange / latRange;
  const viewAspect = width / height;

  let scaleX, scaleY;
  let offsetX = 0;
  let offsetY = 0;

  if (mapAspect > viewAspect) {
    // Map is wider than view
    scaleX = width / lonRange;
    scaleY = scaleX;
    offsetY = (height - latRange * scaleY) / 2;
  } else {
    // Map is taller than view
    scaleY = height / latRange;
    scaleX = scaleY;
    offsetX = (width - lonRange * scaleX) / 2;
  }

  return (lon, lat) => {
    const x = offsetX + (lon - minLon) * scaleX;
    // Invert Y axis for SVG rendering (SVG Y runs top-to-bottom)
    const y = height - (offsetY + (lat - minLat) * scaleY);
    return [x, y];
  };
}

/**
 * Converts a geometry object into an SVG path 'd' string
 */
export function geometryToPath(geometry, project) {
  if (!geometry) return '';
  const { type, coordinates } = geometry;

  const ringToPath = (ring) => {
    if (ring.length === 0) return '';
    const points = ring.map(coord => project(coord[0], coord[1]));
    const start = points[0];
    const pathPoints = points.slice(1).map(p => `L${p[0].toFixed(2)},${p[1].toFixed(2)}`);
    return `M${start[0].toFixed(2)},${start[1].toFixed(2)}${pathPoints.join('')}Z`;
  };

  if (type === 'Polygon') {
    return coordinates.map(ringToPath).join(' ');
  } else if (type === 'MultiPolygon') {
    return coordinates.map(polygon => polygon.map(ringToPath).join(' ')).join(' ');
  }

  return '';
}
