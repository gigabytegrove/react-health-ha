(() => {
  const type = "react-health-therapy-card";
  const editor = "react-health-therapy-editor";
  const ending = "_retrieved_reports";

  const fields = {
    ahi: "_latest_reported_ahi_raw",
    level: "_ahi_level",
    duration: "_therapy_duration",
    date: "_last_therapy_report",
    summary: "_therapy_summary",
    low: "_minimum_retrieved_ahi_raw",
    high: "_maximum_retrieved_ahi_raw",
    notice: "_medical_disclaimer"
  };

  const labels = [
    ["duration", "Therapy duration"],
    ["date", "Last therapy report"],
    ["low", "Lowest recorded AHI"],
    ["high", "Highest recorded AHI"],
    ["reports", "Therapy reports available"]
  ];

  const list = hass => Object.keys(hass?.states || {})
    .filter(id =>
      id.startsWith("sensor.") &&
      (
        id.endsWith(ending) ||
        id.endsWith("_therapy_reports_available")
      )
    )
    .sort();

  function related(hass, anchor, config) {
    const prefix = anchor.replace(
      /_(retrieved_reports|therapy_reports_available)$/,
      ""
    );

    const registry = hass?.entities || {};
    const device = registry[anchor]?.device_id;

    const result = { reports: anchor };

    for (const [key, suffix] of Object.entries(fields)) {
      result[key] = prefix + suffix;

      if (!hass.states[result[key]] && device) {
        const found = Object.entries(registry).find(
          ([id, item]) =>
            item.device_id === device &&
            id.endsWith(suffix) &&
            hass.states[id]
        );

        if (found) result[key] = found[0];
      }
    }

    const alternatives = {
      ahi: "_latest_ahi_reported",
      low: "_lowest_recorded_ahi",
      high: "_highest_recorded_ahi"
    };

    for (const [key, suffix] of Object.entries(alternatives)) {
      if (!hass.states[result[key]]) {
        result[key] = prefix + suffix;
      }
    }

    return { ...result, ...(config.entities || {}) };
  }

  class TherapyCard extends HTMLElement {
    constructor() {
      super();

      this.attachShadow({ mode: "open" });

      this.shadowRoot.innerHTML = `
        <style>
          :host {
            display: block;
            color: var(--primary-text-color);
            font: inherit;
          }

          .content {
            padding: 16px;
            line-height: 1.5;
            overflow-wrap: anywhere;
          }

          .secondary {
            color: var(--secondary-text-color);
          }

          .reading {
            display: flex;
            align-items: baseline;
            gap: 12px;
          }

          #ahi {
            font-size: 36px;
            font-weight: 500;
            font-variant-numeric: tabular-nums;
          }

          #level {
            font-weight: 500;
          }

          .row {
            display: flex;
            justify-content: space-between;
            gap: 16px;
            padding: 8px 0;
          }

          .row span:last-child {
            text-align: right;
          }

          hr {
            border: none;
            border-top: 1px solid var(--divider-color);
            margin: 16px 0;
          }

          summary {
            cursor: pointer;
          }

          summary:focus-visible {
            outline: 2px solid var(--primary-color);
            outline-offset: 4px;
          }

          #disclaimer {
            white-space: pre-wrap;
          }
        </style>

        <ha-card>
          <div class="content">
            <div class="secondary">Latest reported AHI</div>

            <div class="reading">
              <span id="ahi"></span>
              <span id="level"></span>
            </div>

            <p id="summary"></p>

            <hr>
            <div id="metrics"></div>
            <hr>

            <strong>
              <ha-icon icon="mdi:alert-circle-outline"></ha-icon>
              Important medical disclaimer
            </strong>

            <p>
              This application does not and will never replace
              a doctor. Always consult your physician.
            </p>

            <details>
              <summary>Read the complete medical disclaimer</summary>
              <p id="disclaimer"></p>
            </details>
          </div>
        </ha-card>
      `;

      this.shadowRoot.getElementById(
        "disclaimer"
      ).textContent = "React Health for Home Assistant is intended solely for informational and personal monitoring purposes.\n\nThis application does not and will never replace a licensed physician, sleep specialist, respiratory therapist or other qualified healthcare professional.\n\nThe measurements, classifications, summaries and notifications provided by this application do not constitute medical advice, diagnosis or treatment recommendations.\n\nAlways consult your physician regarding your readings, symptoms, equipment settings and prescribed treatment. Never change prescribed therapy settings, discontinue treatment or delay seeking medical attention based on information provided by this application.\n\nData may be incomplete, delayed, inaccurate or unavailable. A low AHI reading does not guarantee effective treatment or establish that a medical condition is controlled.\n\nThis application is not a medical device, emergency monitoring system or substitute for professional medical care. Do not rely on it for medical alarms or safety-critical decisions.\n\nIf you are experiencing a medical emergency, seek immediate medical assistance.";

      const metrics = this.shadowRoot.getElementById("metrics");

      for (const [key, label] of labels) {
        const row = document.createElement("div");
        row.className = "row";

        const name = document.createElement("span");
        name.textContent = label;

        const value = document.createElement("span");
        value.id = key;

        row.append(name, value);
        metrics.append(row);
      }
    }

    setConfig(config) {
      this.config = { ...config };
      this.render();
    }

    set hass(hass) {
      this._hass = hass;
      this.render();
    }

    getCardSize() {
      return 6;
    }

    static getStubConfig(hass) {
      const entities = list(hass);

      return {
        title: "CPAP therapy",
        entity: entities.length === 1 ? entities[0] : ""
      };
    }

    static getConfigElement() {
      return document.createElement(editor);
    }

    render() {
      if (!this.config || !this._hass) return;

      const hass = this._hass;
      const anchor = this.config.entity || "";
      const entities = related(hass, anchor, this.config);

      const state = key => {
        const value = hass.states[entities[key]]?.state;

        return value &&
          !["unknown", "unavailable", "none"].includes(value)
          ? value : null;
      };

      const root = this.shadowRoot;

      const show = (key, value) => {
        root.getElementById(key).textContent =
          value ?? "Unavailable";
      };

      root.querySelector("ha-card").header =
        this.config.title || "CPAP therapy";

      show("ahi", state("ahi"));
      show("level", state("level"));

      show(
        "summary",
        !anchor
          ? "Select a React Health device in the card editor."
          : state("summary") ||
            "No current therapy summary is available. Missing data " +
            "does not establish that therapy was missed."
      );

      for (const [key] of labels) {
        show(key, state(key));
      }
    }
  }

  class TherapyEditor extends HTMLElement {
    constructor() {
      super();

      this.attachShadow({ mode: "open" });

      this.shadowRoot.innerHTML = `
        <style>
          :host {
            color: var(--primary-text-color);
            font: inherit;
          }

          label {
            display: block;
            margin: 16px 0 8px;
          }

          input, select {
            width: 100%;
            box-sizing: border-box;
            padding: 12px;
            min-height: 48px;
            font: inherit;
            color: var(--primary-text-color);
            background: var(--card-background-color);
            border: 1px solid var(--divider-color);
            border-radius: 4px;
          }

          input:focus-visible, select:focus-visible {
            outline: 2px solid var(--primary-color);
          }
        </style>

        <label for="entity">React Health device</label>
        <select id="entity"></select>

        <label for="title">Card title</label>
        <input id="title" maxlength="80">
      `;

      for (const key of ["entity", "title"]) {
        this.shadowRoot.getElementById(key)
          .addEventListener("change", event => {
            this.config = {
              ...this.config,
              [key]: event.target.value
            };

            if (key === "entity") {
              delete this.config.entities;
            }

            this.dispatchEvent(new CustomEvent("config-changed", {
              detail: { config: this.config },
              bubbles: true,
              composed: true
            }));
          });
      }
    }

    setConfig(config) {
      this.config = { ...config };
      this.update();
    }

    set hass(hass) {
      this._hass = hass;
      this.update();
    }

    update() {
      if (!this.config) return;

      const select = this.shadowRoot.getElementById("entity");
      const selected = this.config.entity || "";

      const entities = list(this._hass);

      if (selected && !entities.includes(selected)) {
        entities.push(selected);
      }

      const signature = JSON.stringify(entities);

      if (signature !== this.signature) {
        select.replaceChildren(new Option("Select a device", ""));

        for (const id of entities) {
          select.add(new Option(
            this._hass?.states[id]?.attributes?.friendly_name || id,
            id
          ));
        }

        this.signature = signature;
      }

      select.value = selected;

      const title = this.shadowRoot.getElementById("title");

      if (this.shadowRoot.activeElement !== title) {
        title.value = this.config.title || "CPAP therapy";
      }
    }
  }

  if (!customElements.get(type)) {
    customElements.define(type, TherapyCard);
  }

  if (!customElements.get(editor)) {
    customElements.define(editor, TherapyEditor);
  }

  window.customCards = window.customCards || [];

  if (!window.customCards.some(card => card.type === type)) {
    window.customCards.push({
      type,
      name: "React Health Therapy Summary",
      description: "Therapy readings and plain-English explanations.",
      preview: true
    });
  }
})();
