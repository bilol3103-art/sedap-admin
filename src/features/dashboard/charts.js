import { escapeHtml } from "../../shared/dom.js";
import { formatMoney } from "../../shared/format.js";

export function renderDonutSvg(percent, color, label) {
  const clamped = Math.max(0, Math.min(100, Number(percent) || 0));
  const r = 42;
  const circumference = 2 * Math.PI * r;
  const offset = circumference - (clamped / 100) * circumference;

  return `
    <div class="donut-item">
      <svg width="112" height="112" viewBox="0 0 112 112">
        <circle cx="56" cy="56" r="${r}" fill="none" stroke="var(--bg-surface-alt)" stroke-width="14" />
        <circle
          cx="56"
          cy="56"
          r="${r}"
          fill="none"
          stroke="${escapeHtml(color)}"
          stroke-width="14"
          stroke-linecap="round"
          stroke-dasharray="${circumference.toFixed(1)}"
          stroke-dashoffset="${offset.toFixed(1)}"
          transform="rotate(-90 56 56)"
        />
        <text x="56" y="61" text-anchor="middle" fill="var(--text-primary)" font-size="20" font-weight="800">
          ${clamped}%
        </text>
      </svg>
      <div class="donut-label">${escapeHtml(label)}</div>
    </div>
  `;
}

export function renderAreaLineChart(series, { valueKey = "orders", color = "#2D9CDB", isMoney = false } = {}) {
  const items = series && series.length ? series : [{ label: "—", [valueKey]: 0 }];
  const w = 640;
  const h = 230;
  const padL = 48;
  const padR = 20;
  const padT = 20;
  const padB = 34;
  const chartW = w - padL - padR;
  const chartH = h - padT - padB;

  const maxVal = Math.max(1, ...items.map((d) => Number(d[valueKey]) || 0));
  const stepX = items.length > 1 ? chartW / (items.length - 1) : chartW / 2;

  const points = items.map((d, idx) => {
    const val = Number(d[valueKey]) || 0;
    const x = padL + (items.length > 1 ? idx * stepX : chartW / 2);
    const y = padT + chartH - (val / maxVal) * chartH;
    return { x, y, val, label: d.label };
  });

  const linePath = points.map((p, i) => `${i === 0 ? "M" : "L"}${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ");
  const areaPath = `${linePath} L${points[points.length - 1].x.toFixed(1)},${(padT + chartH).toFixed(1)} L${points[0].x.toFixed(1)},${(padT + chartH).toFixed(1)} Z`;
  const gradId = `grad-${valueKey}-${color.replace("#", "")}`;

  const gridLines = [0, 0.25, 0.5, 0.75, 1].map((ratio) => {
    const y = padT + chartH - ratio * chartH;
    const val = Math.round(maxVal * ratio);
    const labelText = isMoney ? `${Math.round(val / 1000)}k` : String(val);
    return `
      <line x1="${padL}" y1="${y.toFixed(1)}" x2="${w - padR}" y2="${y.toFixed(1)}" stroke="var(--border)" stroke-dasharray="4 4" />
      <text x="${padL - 8}" y="${(y + 4).toFixed(1)}" text-anchor="end" fill="var(--text-muted)" font-size="11">${escapeHtml(labelText)}</text>
    `;
  });

  const xLabels = points
    .filter((_, i) => items.length <= 10 || i % Math.ceil(items.length / 8) === 0 || i === items.length - 1)
    .map(
      (p) =>
        `<text x="${p.x.toFixed(1)}" y="${h - 10}" text-anchor="middle" fill="var(--text-muted)" font-size="11">${escapeHtml(p.label)}</text>`,
    );

  const dots = points.map(
    (p) => `
      <circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="4.5" fill="var(--bg-surface)" stroke="${escapeHtml(color)}" stroke-width="2.5">
        <title>${escapeHtml(p.label)}: ${escapeHtml(isMoney ? formatMoney(p.val) : String(p.val))}</title>
      </circle>
    `,
  );

  return `
    <svg viewBox="0 0 ${w} ${h}" class="chart-svg">
      <defs>
        <linearGradient id="${gradId}" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="${escapeHtml(color)}" stop-opacity="0.28" />
          <stop offset="100%" stop-color="${escapeHtml(color)}" stop-opacity="0.02" />
        </linearGradient>
      </defs>
      ${gridLines.join("")}
      <path d="${areaPath}" fill="url(#${gradId})" />
      <path d="${linePath}" fill="none" stroke="${escapeHtml(color)}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" />
      ${dots.join("")}
      ${xLabels.join("")}
    </svg>
  `;
}

export function renderBarChart(series, { valueKey = "revenue", defaultColor = "#00B074", isMoney = true } = {}) {
  const items = series && series.length ? series : [{ label: "—", [valueKey]: 0 }];
  const w = 520;
  const h = 230;
  const padL = 48;
  const padR = 16;
  const padT = 20;
  const padB = 34;
  const chartW = w - padL - padR;
  const chartH = h - padT - padB;
  const maxVal = Math.max(1, ...items.map((d) => Number(d[valueKey]) || 0));
  const slotW = chartW / items.length;
  const barW = Math.min(34, Math.max(12, slotW * 0.56));

  const gridLines = [0, 0.5, 1].map((ratio) => {
    const y = padT + chartH - ratio * chartH;
    const val = Math.round(maxVal * ratio);
    const labelText = isMoney ? `${Math.round(val / 1000)}k` : String(val);
    return `
      <line x1="${padL}" y1="${y.toFixed(1)}" x2="${w - padR}" y2="${y.toFixed(1)}" stroke="var(--border)" stroke-dasharray="4 4" />
      <text x="${padL - 8}" y="${(y + 4).toFixed(1)}" text-anchor="end" fill="var(--text-muted)" font-size="11">${escapeHtml(labelText)}</text>
    `;
  });

  const bars = items.map((d, idx) => {
    const val = Number(d[valueKey]) || 0;
    const barH = Math.max(3, (val / maxVal) * chartH);
    const x = padL + idx * slotW + (slotW - barW) / 2;
    const y = padT + chartH - barH;
    const fill = d.color || (idx % 2 === 0 ? defaultColor : "#FF5B5B");
    return `
      <rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${barW.toFixed(1)}" height="${barH.toFixed(1)}" rx="7" fill="${escapeHtml(fill)}">
        <title>${escapeHtml(d.label || d.name)}: ${escapeHtml(isMoney ? formatMoney(val) : String(val))}</title>
      </rect>
      <text x="${(x + barW / 2).toFixed(1)}" y="${h - 10}" text-anchor="middle" fill="var(--text-muted)" font-size="11">
        ${escapeHtml((d.label || d.name || "").slice(0, 8))}
      </text>
    `;
  });

  return `
    <svg viewBox="0 0 ${w} ${h}" class="chart-svg">
      ${gridLines.join("")}
      ${bars.join("")}
    </svg>
  `;
}
