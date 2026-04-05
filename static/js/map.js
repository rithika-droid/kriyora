(function () {
  const mapContainer = document.getElementById("map");
  const statusOutput = document.getElementById("map-status");
  const distanceOutput = document.getElementById("distance-output");
  const durationOutput = document.getElementById("duration-output");
  const workerLocationOutput = document.getElementById("worker-location-output");
  const startButton = document.getElementById("start-navigation-button");

  if (!mapContainer || typeof L === "undefined") {
    return;
  }

  let routeUrl = "";

  async function getText(key) {
    const app = window.KRIYORA_APP;
    const baseText = app ? app.getUIString(key) : key;
    const language = app ? app.getSelectedLanguage() : "en";
    return app ? app.translateText(baseText, language) : baseText;
  }

  async function geocodeLocation(query) {
    const response = await fetch(`https://nominatim.openstreetmap.org/search?format=json&q=${encodeURIComponent(query)}`);
    const results = await response.json();
    if (!results.length) {
      throw new Error("Location not found");
    }
    return {
      lat: Number(results[0].lat),
      lon: Number(results[0].lon),
      label: results[0].display_name
    };
  }

  async function buildRoute(userPosition) {
    const jobLocation = mapContainer.dataset.jobLocation;
    const destination = await geocodeLocation(jobLocation);
    const map = L.map("map").setView([userPosition.lat, userPosition.lon], 12);

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: "&copy; OpenStreetMap contributors"
    }).addTo(map);

    L.marker([userPosition.lat, userPosition.lon]).addTo(map).bindPopup("You");
    L.marker([destination.lat, destination.lon]).addTo(map).bindPopup("Job");

    const routeResponse = await fetch(
      `https://router.project-osrm.org/route/v1/driving/${userPosition.lon},${userPosition.lat};${destination.lon},${destination.lat}?overview=full&geometries=geojson`
    );
    const routeData = await routeResponse.json();
    if (!routeData.routes || !routeData.routes.length) {
      throw new Error("Route unavailable");
    }

    const route = routeData.routes[0];
    const coordinates = route.geometry.coordinates.map((point) => [point[1], point[0]]);
    const routeLine = L.polyline(coordinates, { color: "#e26d22", weight: 6 }).addTo(map);
    map.fitBounds(routeLine.getBounds(), { padding: [25, 25] });

    routeUrl = `https://www.google.com/maps/dir/${userPosition.lat},${userPosition.lon}/${destination.lat},${destination.lon}`;
    workerLocationOutput.textContent = `${userPosition.lat.toFixed(5)}, ${userPosition.lon.toFixed(5)}`;
    distanceOutput.textContent = `${(route.distance / 1000).toFixed(1)} km`;
    durationOutput.textContent = `${Math.ceil(route.duration / 60)} min`;
    statusOutput.textContent = await getText("routeReady");
  }

  function initMap() {
    if (!navigator.geolocation) {
      getText("geolocationUnsupported").then((text) => {
        statusOutput.textContent = text;
      });
      return;
    }

    navigator.geolocation.getCurrentPosition(
      async (position) => {
        try {
          const userPosition = {
            lat: position.coords.latitude,
            lon: position.coords.longitude
          };
          await buildRoute(userPosition);
        } catch (error) {
          statusOutput.textContent = await getText("routeFailed");
        }
      },
      async () => {
        statusOutput.textContent = await getText("locationPermissionNeeded");
      },
      { enableHighAccuracy: true, timeout: 15000 }
    );
  }

  if (startButton) {
    startButton.addEventListener("click", () => {
      if (routeUrl) {
        window.open(routeUrl, "_blank", "noopener");
      }
    });
  }

  initMap();
})();
