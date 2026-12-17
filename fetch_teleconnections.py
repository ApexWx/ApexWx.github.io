<div id="apex-teleconnections" style="font-family: Arial, sans-serif; max-width: 960px; margin: 0 auto; color: #222;">
  <div style="display: flex; justify-content: space-between; align-items: baseline; border-bottom: 2px solid #0b3c5d; padding-bottom: 6px; margin-bottom: 12px;">
    <div>
      <strong style="font-size: 16px; color: #0b3c5d;">Hemispheric Teleconnection Trends</strong>
      <div style="font-size: 12px; color: #666;">Daily Standardized Indices (Positive = Red, Negative = Blue) &amp; MJO Phase</div>
    </div>
    <div id="tc-updated" style="font-size: 11px; color: #666;">Loading...</div>
  </div>

  <div id="tc-enso-card" style="display: none; background: #fff5f5; border-left: 4px solid #b3261e; border-radius: 4px; padding: 10px 14px; margin-bottom: 12px; font-size: 13px; color: #333;">
    <strong id="tc-enso-label" style="color: #b3261e;">ENSO Status (El Niño / La Niña):</strong>
    <span id="tc-enso-text"></span>
  </div>

  <div id="tc-cards" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 8px; margin-bottom: 14px;"></div>
  <div id="tc-charts" style="display: flex; flex-direction: column; gap: 12px;"></div>
  <div id="tc-mjo-wrap" style="margin-top: 12px; display: none;"></div>

  <div style="font-size: 13px; line-height: 1.5; color: #333; background: #f4f7fa; border-left: 4px solid #0b3c5d; border-radius: 4px; padding: 10px 14px; margin-top: 12px;">
    <strong style="color: #0b3c5d; font-size: 14px;">About These Patterns (Teleconnections, MJO &amp; ENSO)</strong>
    <p style="margin: 6px 0 8px;">
      Large-scale atmospheric and oceanic patterns—known as <em>teleconnections</em>—help steer the jet stream and shape weather regimes across North America and the tropics over days to seasons.
    </p>
    <ul style="margin: 0 0 10px; padding-left: 18px;">
      <li><strong>ENSO (El Niño–Southern Oscillation):</strong> Tracks sea surface temperature anomalies in the equatorial Pacific over months to seasons using NOAA's Relative Oceanic Niño Index (RONI). Values &ge; +0.5&deg;C signal El Niño (warmer Pacific), while &le; &minus;0.5&deg;C signal La Niña (cooler Pacific). El Niño typically shifts the winter jet stream south and increases Atlantic hurricane wind shear; La Niña generally does the reverse.</li>
      <li><strong>AO (Arctic Oscillation) &amp; NAO (North Atlantic Oscillation):</strong> Measure pressure differences between the Arctic/Greenland and mid-latitudes. Positive phases (red) generally favor a stronger, faster jet stream; negative phases (blue) indicate high-latitude blocking that can push colder air south and alter Atlantic storm tracks.</li>
      <li><strong>PNA (Pacific–North American Pattern):</strong> Tracks the ridge/trough pattern across North America. Positive phases typically bring ridging out West and troughing (cooler/stormier weather) in the East; negative phases tend to flip that setup.</li>
      <li><strong>MJO (Madden–Julian Oscillation):</strong> A slow-moving pulse of tropical clouds and rainfall that circles the globe eastward. When active, it can enhance or suppress tropical cyclone development while influencing downstream U.S. weather patterns.</li>
    </ul>

    <strong style="color: #0b3c5d; font-size: 13px;">How to Read the MJO Phase-Space Diagram</strong>
    <ul style="margin: 4px 0 0; padding-left: 18px;">
      <li><strong>Direction (Phases 1–8) = Location:</strong> Follow the track <em>counter-clockwise</em> to trace the pulse moving eastward around the equator (P2–3: Indian Ocean; P4–5: Maritime Continent; P6–7: Western Pacific; P8–1: Western Hemisphere &amp; Africa).</li>
      <li><strong>Distance from Center = Strength:</strong> Inside the center circle (amplitude &lt; 1.0), the MJO is weak or indiscernible. Outside the circle (&ge; 1.0), the MJO is active—the farther out the red dot, the stronger the signal.</li>
      <li><strong>Dot Spacing = Speed:</strong> Each dot represents one day. Widely spaced dots indicate a fast-moving pulse; tightly clustered or looping dots indicate a stalling pattern.</li>
    </ul>
  </div>

  <div style="font-size: 11px; color: #666; font-style: italic; margin-top: 10px;">
    Data sources: NOAA Climate Prediction Center (AO, NAO, PNA, ENSO RONI), NOAA Physical Sciences Laboratory (EPO, WPO, GBI) &amp; Australian BoM (MJO RMM).
  </div>

</div>

<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.3/dist/chart.umd.min.js"></script>
<script>
(async function () {
  const META = {
    AO:  { label: "AO — Arctic Oscillation", pos: "Zonal / Mild", neg: "Blocking / Cold" },
    NAO: { label: "NAO — North Atlantic Oscillation", pos: "Zonal / Mild", neg: "Greenland Block" },
    PNA: { label: "PNA — Pacific-North American", pos: "West Ridge / East Trough", neg: "West Trough / East Ridge" },
    EPO: { label: "EPO — Eastern Pacific Oscillation", pos: "Zonal Pacific", neg: "Alaska Ridge / East Cold" },
    WPO: { label: "WPO — Western Pacific Oscillation", pos: "Mild East", neg: "High-Lat Blocking" },
    GBI: { label: "GBI — Greenland Blocking Index", pos: "Blocking / Cold East", neg: "Progressive Flow" }
  };

  try {
    const res = await fetch("teleconnections.json", { cache: "no-store" });
    if (!res.ok) throw new Error("Could not load teleconnections.json");
    const data = await res.json();

    document.getElementById("tc-updated").textContent = "Updated: " + data.updated_utc;
    const cardsEl = document.getElementById("tc-cards");
    const chartsEl = document.getElementById("tc-charts");

    // ENSO Status Banner (RONI)
    if (data.enso) {
      const ensoCard = document.getElementById("tc-enso-card");
      const ensoLabel = document.getElementById("tc-enso-label");
      const ensoText = document.getElementById("tc-enso-text");
      const v = data.enso.value;
      const sign = v > 0 ? "+" : "";

      if (v >= 0.5) {
        ensoCard.style.borderLeftColor = "#b3261e";
        ensoCard.style.background = "#fff5f5";
        ensoLabel.style.color = "#b3261e";
      } else if (v <= -0.5) {
        ensoCard.style.borderLeftColor = "#0b5394";
        ensoCard.style.background = "#f0f6fc";
        ensoLabel.style.color = "#0b5394";
      } else {