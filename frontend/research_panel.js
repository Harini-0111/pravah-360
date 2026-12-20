/**
 * PRAVAH360 Research Analytics, Explainable AI (SHAP), Multi-Event SAR & DSS Integration
 * Connects seamlessly to /api/v1/research/* endpoints without altering legacy workflows.
 */
(function () {
  const fmtNum = (v, d = 4) => (v === null || v === undefined || Number.isNaN(Number(v))) ? 'N/A' : Number(v).toFixed(d);
  const fmtInt = (v) => (v === null || v === undefined) ? '0' : Number(v).toLocaleString();

  function buildSvgRocChart(rocCurves, compRows) {
    const models = ['XGBoost', 'Hybrid_MCDM_Ensemble', 'Random_Forest', 'Logistic_Regression', 'Decision_Tree_NBTree', 'Naive_Bayes', 'AHP_5Factor', 'SAW', 'AHP', 'TOPSIS', 'VIKOR'];
    const colors = {
      XGBoost: '#dc2626', Hybrid_MCDM_Ensemble: '#7c3aed', Random_Forest: '#2563eb',
      Logistic_Regression: '#0891b2', Decision_Tree_NBTree: '#d97706', Naive_Bayes: '#9333ea',
      AHP_5Factor: '#334155', SAW: '#475569', AHP: '#0f172a', TOPSIS: '#64748b', VIKOR: '#94a3b8'
    };
    const byModel = {};
    (compRows || []).forEach(r => { byModel[r.model] = r; });

    const W = 380, H = 260, pad = 36;
    const sx = (x) => pad + x * (W - pad - 14);
    const sy = (y) => (H - pad) - y * (H - pad - 14);

    let paths = `<line x1="${sx(0)}" y1="${sy(0)}" x2="${sx(1)}" y2="${sy(1)}" stroke="#cbd5e1" stroke-dasharray="4 3" stroke-width="1"/>`;
    let legend = '';
    models.forEach((m, idx) => {
      const c = rocCurves && rocCurves[m];
      if (!c || !c.fpr || !c.fpr.length) return;
      const pts = c.fpr.map((fp, i) => `${sx(fp).toFixed(1)},${sy(c.tpr[i]).toFixed(1)}`).join(' ');
      const dash = byModel[m]?.family === 'MCDM' ? 'stroke-dasharray="4 2"' : '';
      const w = (m === 'XGBoost' || m === 'Hybrid_MCDM_Ensemble') ? '2.2' : '1.4';
      paths += `<polyline fill="none" stroke="${colors[m]}" stroke-width="${w}" ${dash} points="${pts}"/>`;
      const auc = byModel[m]?.roc_auc !== undefined ? byModel[m].roc_auc.toFixed(3) : '';
      legend += `<span style="display:inline-flex;align-items:center;gap:4px;margin-right:8px;font-size:10.5px;"><span style="width:10px;height:3px;background:${colors[m]};display:inline-block;"></span>${m.replace(/_/g, ' ')} (${auc})</span>`;
    });

    return `
      <div>
        <svg viewBox="0 0 ${W} ${H}" style="width:100%;max-width:420px;background:#fff;border:1px solid #e2e8f0;border-radius:8px;">
          <line x1="${pad}" y1="14" x2="${pad}" y2="${H - pad}" stroke="#475569" stroke-width="1.2"/>
          <line x1="${pad}" y1="${H - pad}" x2="${W - 14}" y2="${H - pad}" stroke="#475569" stroke-width="1.2"/>
          ${paths}
          <text x="${W / 2}" y="${H - 8}" text-anchor="middle" font-size="10.5" fill="#334155">False Positive Rate (Spatial Block CV)</text>
          <text x="12" y="${H / 2}" text-anchor="middle" font-size="10.5" fill="#334155" transform="rotate(-90 12 ${H / 2})">True Positive Rate</text>
        </svg>
        <div style="margin-top:6px;line-height:1.5;">${legend}</div>
      </div>`;
  }

  function buildSvgReliabilityChart(calCurves, compRows) {
    const models = ['Hybrid_MCDM_Ensemble', 'XGBoost', 'Random_Forest', 'AHP'];
    const colors = { Hybrid_MCDM_Ensemble: '#7c3aed', XGBoost: '#dc2626', Random_Forest: '#2563eb', AHP: '#0f172a' };
    const byModel = {};
    (compRows || []).forEach(r => { byModel[r.model] = r; });

    const W = 380, H = 260, pad = 36;
    const sx = (x) => pad + x * (W - pad - 14);
    const sy = (y) => (H - pad) - y * (H - pad - 14);
    let paths = `<line x1="${sx(0)}" y1="${sy(0)}" x2="${sx(1)}" y2="${sy(1)}" stroke="#94a3b8" stroke-dasharray="4 3" stroke-width="1.2"/>`;
    let legend = '';

    models.forEach(m => {
      const pts = calCurves && calCurves[m];
      if (!pts || !pts.length) return;
      const poly = pts.map(p => `${sx(p.mean_pred).toFixed(1)},${sy(p.frac_pos).toFixed(1)}`).join(' ');
      paths += `<polyline fill="none" stroke="${colors[m]}" stroke-width="1.8" points="${poly}"/>`;
      pts.forEach(p => {
        paths += `<circle cx="${sx(p.mean_pred).toFixed(1)}" cy="${sy(p.frac_pos).toFixed(1)}" r="2.8" fill="${colors[m]}"/>`;
      });
      const ece = byModel[m]?.ece !== undefined ? byModel[m].ece.toFixed(3) : '';
      legend += `<span style="display:inline-flex;align-items:center;gap:4px;margin-right:8px;font-size:10.5px;"><span style="width:10px;height:3px;background:${colors[m]};display:inline-block;"></span>${m.replace(/_/g, ' ')} (ECE=${ece})</span>`;
    });

    return `
      <div>
        <svg viewBox="0 0 ${W} ${H}" style="width:100%;max-width:420px;background:#fff;border:1px solid #e2e8f0;border-radius:8px;">
          <line x1="${pad}" y1="14" x2="${pad}" y2="${H - pad}" stroke="#475569" stroke-width="1.2"/>
          <line x1="${pad}" y1="${H - pad}" x2="${W - 14}" y2="${H - pad}" stroke="#475569" stroke-width="1.2"/>
          ${paths}
          <text x="${W / 2}" y="${H - 8}" text-anchor="middle" font-size="10.5" fill="#334155">Predicted Probability</text>
          <text x="12" y="${H / 2}" text-anchor="middle" font-size="10.5" fill="#334155" transform="rotate(-90 12 ${H / 2})">Observed Flood Fraction</text>
        </svg>
        <div style="margin-top:6px;line-height:1.5;">${legend}</div>
      </div>`;
  }

  // Upgrade Model Validation Workspace modal with live Spatial Block CV, Temporal Holdout, Calibration & SHAP
  window.openModelValidationWorkspace = async function () {
    const modal = document.getElementById('modelPerformanceModal');
    const content = document.getElementById('modelValidationContent');
    if (!modal || !content) return;
    modal.style.display = 'flex';
    content.innerHTML = '<div style="padding:32px;text-align:center;color:#64748b;">Loading reproducible Spatial Block CV, Temporal Holdout & SHAP benchmarks...</div>';

    try {
      const [benchRes, legRes] = await Promise.all([
        fetch('/api/v1/research/benchmarks'),
        fetch('/api/v1/prediction/validation-report'),
      ]);
      const b = await benchRes.json();
      const leg = legRes.ok ? await legRes.json() : null;
      const comp = b.model_comparison_spatial_cv || [];
      const temp = b.temporal_cross_event_validation || [];
      const abl = b.ablation_study || [];
      const shapList = (b.shap_global_physical || []).slice(0, 10);
      const sarOpt = (b.sar_multi_event_summary || {}).sentinel2_2022_optical_cross_validation || {};

      let html = `
        <div style="background:#f0fdf4;border:1px solid #86efac;padding:12px 16px;border-radius:10px;font-size:12px;color:#14532d;margin-bottom:16px;line-height:1.5;">
          <strong>Reproducible Empirical Benchmark:</strong> Evaluated across <strong>${fmtInt(b.metadata?.sampled_points_total)}</strong> stratified pixels inside all 21 Lower Godavari mandals (symmetric <code>JRC &lt; 15%</code> masking, <code>495 m</code> dry buffer, same-track Descending Trk19+Trk92). Spatial Block 5-Fold CV prevents pixel leakage; temporal tests separate Retrospective Held-Out (<code>2022_jul</code>), Chronological Forward (<code>2020+2022 &rarr; 2023+2024</code>), and Cross-Basin (<code>East &rarr; West</code>) generalization. McNemar tests confirm top tree models significantly outperform AHP/SAW (<i>p</i> &lt; 10<sup>-6</sup>) while remaining statistically comparable to each other (XGB vs RF <i>p</i> = 0.052).
        </div>

        <h4 style="margin:0 0 8px 0;font-size:14.5px;color:#0f172a;">1. MCDM vs. Machine Learning vs. Hybrid Comparison (5-Fold Spatial Block CV)</h4>
        <div style="overflow-x:auto;margin-bottom:18px;">
          <table style="width:100%;border-collapse:collapse;font-size:12px;background:#fff;color:#0f172a;border:1px solid #e2e8f0;">
            <thead>
              <tr style="background:#f1f5f9;color:#0f172a;text-align:left;">
                <th style="padding:7px 9px;border-bottom:1px solid #cbd5e1;">Model</th>
                <th style="padding:7px 9px;border-bottom:1px solid #cbd5e1;">Family</th>
                <th style="padding:7px 9px;border-bottom:1px solid #cbd5e1;">Random AUC</th>
                <th style="padding:7px 9px;border-bottom:1px solid #cbd5e1;">Spatial AUC</th>
                <th style="padding:7px 9px;border-bottom:1px solid #cbd5e1;">PR-AUC</th>
                <th style="padding:7px 9px;border-bottom:1px solid #cbd5e1;">F1</th>
                <th style="padding:7px 9px;border-bottom:1px solid #cbd5e1;">MCC</th>
                <th style="padding:7px 9px;border-bottom:1px solid #cbd5e1;">Kappa</th>
                <th style="padding:7px 9px;border-bottom:1px solid #cbd5e1;">Brier</th>
                <th style="padding:7px 9px;border-bottom:1px solid #cbd5e1;">ECE</th>
              </tr>
            </thead>
            <tbody>
              ${comp.map(r => `
                <tr style="border-bottom:1px solid #f1f5f9;${(r.model === 'Random_Forest' || r.model === 'XGBoost' || r.model === 'Hybrid_MCDM_Ensemble') ? 'background:#f8fafc;font-weight:700;' : ''}">
                  <td style="padding:6px 9px;">${r.model.replace(/_/g, ' ')}</td>
                  <td style="padding:6px 9px;">${r.family}</td>
                  <td style="padding:6px 9px;">${fmtNum(r.random_cv_roc_auc)}</td>
                  <td style="padding:6px 9px;color:#1d4ed8;">${fmtNum(r.roc_auc)}</td>
                  <td style="padding:6px 9px;">${fmtNum(r.pr_auc)}</td>
                  <td style="padding:6px 9px;">${fmtNum(r.f1)}</td>
                  <td style="padding:6px 9px;">${fmtNum(r.mcc)}</td>
                  <td style="padding:6px 9px;">${fmtNum(r.kappa)}</td>
                  <td style="padding:6px 9px;">${fmtNum(r.brier)}</td>
                  <td style="padding:6px 9px;">${fmtNum(r.ece)}</td>
                </tr>`).join('')}
            </tbody>
          </table>
        </div>

        <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:18px;">
          <div>
            <h4 style="margin:0 0 6px 0;font-size:13.5px;">2. ROC Curves (Spatial Block CV)</h4>
            ${buildSvgRocChart(b.roc_curves, comp)}
          </div>
          <div>
            <h4 style="margin:0 0 6px 0;font-size:13.5px;">3. Reliability &amp; Probability Calibration</h4>
            ${buildSvgReliabilityChart(b.calibration_curves, comp)}
          </div>
        </div>

        <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:16px;">
          <div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:12px;">
            <h4 style="margin:0 0 8px 0;font-size:13.5px;">4. TreeExplainer Global SHAP Feature Importance</h4>
            ${shapList.map(s => `
              <div style="margin-bottom:5px;font-size:11.5px;">
                <div style="display:flex;justify-content:space-between;">
                  <span><strong>${s.feature}</strong> (r=${s.corr_with_feature >= 0 ? '+' : ''}${s.corr_with_feature})</span>
                  <span>${s.relative_importance_pct}%</span>
                </div>
                <div style="height:6px;background:#e2e8f0;border-radius:4px;overflow:hidden;">
                  <div style="width:${Math.min(s.relative_importance_pct * 3.5, 100)}%;height:100%;background:${s.corr_with_feature >= 0 ? '#dc2626' : '#2563eb'};"></div>
                </div>
              </div>`).join('')}
          </div>

          <div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:12px;color:#0f172a;">
            <h4 style="margin:0 0 8px 0;font-size:13.5px;color:#0f172a;">5. Temporal / Spatio-Temporal Validation &amp; Ablation</h4>
            <table style="width:100%;border-collapse:collapse;font-size:11px;margin-bottom:10px;color:#0f172a;">
              <thead><tr style="background:#e2e8f0;color:#0f172a;"><th style="padding:4px 5px;text-align:left;">Regime</th><th style="padding:4px 5px;text-align:left;">Model</th><th style="padding:4px 5px;">AUC</th><th style="padding:4px 5px;">F1</th><th style="padding:4px 5px;">MCC</th></tr></thead>
              <tbody>
                ${temp.map(t => {
                  const reg = (t.validation_type || '').startsWith('Retrospective') ? 'Retro (Jul22)' : ((t.validation_type || '').startsWith('Chronological') ? 'Forward (23+24)' : 'Cross-Basin (W)');
                  return `<tr style="border-bottom:1px solid #e2e8f0;"><td style="padding:3px 5px;color:#475569;">${reg}</td><td style="padding:3px 5px;">${t.model.replace(/_/g, ' ')}</td><td style="padding:3px 5px;">${fmtNum(t.roc_auc)}</td><td style="padding:3px 5px;">${fmtNum(t.f1)}</td><td style="padding:3px 5px;">${fmtNum(t.mcc)}</td></tr>`;
                }).join('')}
              </tbody>
            </table>
            <h4 style="margin:6px 0 6px 0;font-size:12.5px;color:#0f172a;">Feature Ablation (XGBoost Spatial CV)</h4>
            <table style="width:100%;border-collapse:collapse;font-size:11.5px;color:#0f172a;">
              <thead><tr style="background:#e2e8f0;color:#0f172a;"><th style="padding:4px 6px;text-align:left;">Subset</th><th style="padding:4px 6px;">Feats</th><th style="padding:4px 6px;">AUC</th><th style="padding:4px 6px;">Brier</th></tr></thead>
              <tbody>
                ${abl.map(a => `<tr style="border-bottom:1px solid #e2e8f0;"><td style="padding:4px 6px;">${a.ablation.replace(/_/g, ' ')}</td><td style="padding:4px 6px;">${a.num_features}</td><td style="padding:4px 6px;">${fmtNum(a.roc_auc)}</td><td style="padding:4px 6px;">${fmtNum(a.brier)}</td></tr>`).join('')}
              </tbody>
            </table>
            <div style="margin-top:8px;font-size:11px;color:#475569;">
              <strong>S2 Clear-Sky Optical Check (Jul 2022):</strong> S1 Precision = <strong>${(sarOpt.precision * 100 || 0).toFixed(1)}%</strong>, S1 Recall vs S2 = <strong>${(sarOpt.recall * 100 || 0).toFixed(1)}%</strong>, IoU = <strong>${fmtNum(sarOpt.iou, 4)}</strong> (<code>${(sarOpt.omission_error * 100 || 0).toFixed(1)}%</code> SAR omission on wet paddy cropland across <code>${(sarOpt.clear_sky_pct_of_basin || 62.26).toFixed(1)}%</code> cloud-free S2 flat area).
            </div>
          </div>
        </div>`;

      if (leg && leg.model_metadata) {
        html += `<div style="background:#fffbeb;border:1px solid #fde68a;padding:10px 14px;border-radius:8px;font-size:11.5px;color:#92400e;">
          <strong>Legacy Endpoint Notice:</strong> <code>/api/v1/prediction/validation-report</code> (${leg.model_metadata.rf_version}) remains backward-compatible for experimental scenario benchmarks; real SAR-validated benchmarks above supersede it scientifically.
        </div>`;
      }
      content.innerHTML = html;
    } catch (e) {
      content.innerHTML = `<div style="padding:24px;color:#b91c1c;">Failed to load research benchmarks: ${e.message}</div>`;
    }
  };

  // Append Real-Time SHAP + Multi-Event SAR History inside GIS Explorer Inspection Drawer
  window.fetchPointShapIntoDrawer = async function (lat, lon) {
    const contentEl = document.getElementById('drawerLocationContent');
    if (!contentEl) return;
    const holderId = 'drawerResearchShapBlock';
    let holder = document.getElementById(holderId);
    if (!holder) {
      holder = document.createElement('div');
      holder.id = holderId;
      holder.style.marginTop = '10px';
      holder.style.paddingTop = '10px';
      holder.style.borderTop = '1px dashed #cbd5e1';
      holder.innerHTML = '<div style="font-size:11px;color:#64748b;">Computing real-time XGBoost SHAP explanation &amp; 2020–2024 SAR history...</div>';
      contentEl.appendChild(holder);
    }

    try {
      const res = await fetch(`/api/v1/research/explain-point?lat=${encodeURIComponent(lat)}&lon=${encodeURIComponent(lon)}`);
      const d = await res.json();
      if (!d.in_study_grid || !d.shap_explanation) {
        holder.innerHTML = '<div style="font-size:11px;color:#64748b;">Outside 165m Lower Godavari SHAP modeling grid.</div>';
        return;
      }
      const sh = d.shap_explanation;
      const ms = d.model_scores || {};
      const sar = d.observed_sar_events || {};
      const sarBadges = Object.keys(sar).map(ev => {
        const hit = sar[ev].inundation_detected;
        return `<span style="padding:2px 6px;border-radius:4px;font-size:10px;font-weight:700;background:${hit ? '#fee2e2' : '#f1f5f9'};color:${hit ? '#b91c1c' : '#475569'};">${ev.replace('_', ' ')}: ${hit ? 'FLOOD' : 'Dry'}</span>`;
      }).join(' ');

      const topBars = (sh.top_contributions || []).slice(0, 6).map(c => {
        const pct = Math.min(Math.abs(c.shap_value) * 35, 100);
        const pos = c.shap_value >= 0;
        return `
          <div style="margin-bottom:4px;font-size:10.5px;">
            <div style="display:flex;justify-content:space-between;">
              <span><strong>${c.feature}</strong> (${c.raw_value})</span>
              <span style="color:${pos ? '#dc2626' : '#2563eb'};font-weight:700;">${c.shap_value >= 0 ? '+' : ''}${c.shap_value}</span>
            </div>
            <div style="height:4px;background:#e2e8f0;border-radius:3px;">
              <div style="width:${pct}%;height:100%;background:${pos ? '#dc2626' : '#2563eb'};border-radius:3px;"></div>
            </div>
          </div>`;
      }).join('');

      holder.innerHTML = `
        <div style="font-size:11px;font-weight:800;color:#153D37;margin-bottom:4px;">Explainable AI (SHAP) &amp; Multi-Model Scores</div>
        <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:4px;margin-bottom:6px;font-size:10.5px;">
          <div style="background:#f8fafc;padding:4px 6px;border-radius:4px;">AHP: <strong>${fmtNum(ms.AHP, 3)}</strong></div>
          <div style="background:#f8fafc;padding:4px 6px;border-radius:4px;">RF: <strong>${fmtNum(ms.Random_Forest, 3)}</strong></div>
          <div style="background:#ecfdf5;padding:4px 6px;border-radius:4px;color:#065f46;">Hybrid: <strong>${fmtNum(ms.Hybrid_MCDM_XGB, 3)}</strong></div>
        </div>
        <div style="font-size:10.5px;color:#334155;line-height:1.4;margin-bottom:6px;">${sh.narrative}</div>
        ${topBars}
        <div style="margin-top:6px;font-size:10.5px;font-weight:700;color:#334155;">Observed Same-Track SAR (2020–2024):</div>
        <div style="display:flex;flex-wrap:wrap;gap:4px;margin-top:3px;">${sarBadges}</div>
      `;
    } catch (e) {
      holder.innerHTML = `<div style="font-size:10.5px;color:#94a3b8;">SHAP details unavailable (${e.message}).</div>`;
    }
  };

  // Hydrate Research Analytics Dashboard inside workspace-research
  window.renderResearchWorkspaceDashboard = async function () {
    const container = document.getElementById('researchLiveAnalyticsContainer');
    if (!container) return;
    if (container.dataset.loaded === 'true') return;
    container.innerHTML = '<div class="research-card full-width" style="padding:20px;text-align:center;">Loading live verified datasets, Sentinel-1 time series &amp; 21-mandal exposure analytics...</div>';

    try {
      const [statusRes, sarRes, expRes] = await Promise.all([
        fetch('/api/v1/research/data-status'),
        fetch('/api/v1/research/sar-events'),
        fetch('/api/v1/research/mandals-exposure'),
      ]);
      const st = await statusRes.json();
      const sar = await sarRes.json();
      const exp = await expRes.json();
      const events = sar.events || [];
      const mandals = exp.mandals || [];

      container.innerHTML = `
        <div class="research-card full-width" style="margin-bottom:16px;">
          <div class="res-card-header">
            <h3>6. Multi-Event Sentinel-1 SAR Inundation Series (2020–2024, Same-Track DESC Trk19+Trk92)</h3>
          </div>
          <div class="res-card-body">
            <div style="overflow-x:auto;">
              <table style="width:100%;border-collapse:collapse;font-size:12px;">
                <thead>
                  <tr style="background:#1e293b;color:#f8fafc;text-align:left;">
                    <th style="padding:7px;border-bottom:1px solid #334155;">Event</th>
                    <th style="padding:7px;border-bottom:1px solid #334155;">Peak Window</th>
                    <th style="padding:7px;border-bottom:1px solid #334155;">Flooded Area (km²)</th>
                    <th style="padding:7px;border-bottom:1px solid #334155;">% Basin</th>
                    <th style="padding:7px;border-bottom:1px solid #334155;">Otsu VH (dB)</th>
                    <th style="padding:7px;border-bottom:1px solid #334155;">Potentially Exposed Pop</th>
                  </tr>
                </thead>
                <tbody>
                  ${events.map(ev => `
                    <tr style="border-bottom:1px solid rgba(148,163,184,0.18);">
                      <td style="padding:6px 7px;font-weight:700;">${ev.title}</td>
                      <td style="padding:6px 7px;">${ev.peak_dates}</td>
                      <td style="padding:6px 7px;color:#f87171;font-weight:700;">${fmtNum(ev.flooded_area_km2, 2)} km²</td>
                      <td style="padding:6px 7px;">${ev.pct_of_basin}%</td>
                      <td style="padding:6px 7px;">${ev.otsu_vh_threshold_db}</td>
                      <td style="padding:6px 7px;">${fmtInt(ev.potentially_exposed_pop)}</td>
                    </tr>`).join('')}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        <div class="research-card full-width" style="margin-bottom:16px;">
          <div class="res-card-header">
            <h3>7. Mandal Exposure, OSM Road/Bridge Vulnerability &amp; DSS Priority Ranking (21 Mandals)</h3>
          </div>
          <div class="res-card-body">
            <p style="font-size:11.5px;color:#cbd5e1;margin-top:0;">${exp.methodology}</p>
            <div style="overflow-x:auto;max-height:360px;overflow-y:auto;">
              <table style="width:100%;border-collapse:collapse;font-size:11.5px;">
                <thead>
                  <tr style="background:#1e293b;color:#f8fafc;text-align:left;position:sticky;top:0;z-index:2;">
                    <th style="padding:6px;border-bottom:1px solid #334155;">Rank</th>
                    <th style="padding:6px;border-bottom:1px solid #334155;">Mandal</th>
                    <th style="padding:6px;border-bottom:1px solid #334155;">Hybrid Mean</th>
                    <th style="padding:6px;border-bottom:1px solid #334155;">AHP Mean</th>
                    <th style="padding:6px;border-bottom:1px solid #334155;">Exp. Pop</th>
                    <th style="padding:6px;border-bottom:1px solid #334155;">SAR Jul22 (km²)</th>
                    <th style="padding:6px;border-bottom:1px solid #334155;">Roads High Risk (km)</th>
                    <th style="padding:6px;border-bottom:1px solid #334155;">Bridges High Risk</th>
                    <th style="padding:6px;border-bottom:1px solid #334155;">Top SHAP Driver</th>
                    <th style="padding:6px;border-bottom:1px solid #334155;">DSS Tier</th>
                  </tr>
                </thead>
                <tbody>
                  ${mandals.map(m => `
                    <tr style="border-bottom:1px solid rgba(148,163,184,0.18);">
                      <td style="padding:5px 6px;">#${m.priority_rank}</td>
                      <td style="padding:5px 6px;font-weight:700;">${m.mandal}</td>
                      <td style="padding:5px 6px;">${fmtNum(m.mean_hybrid_susceptibility, 3)}</td>
                      <td style="padding:5px 6px;">${fmtNum(m.mean_ahp_susceptibility, 3)}</td>
                      <td style="padding:5px 6px;">${fmtInt(m.potentially_exposed_pop_hyb)}</td>
                      <td style="padding:5px 6px;">${m.sar_2022_flood_km2}</td>
                      <td style="padding:5px 6px;">${m.roads_km_high_susceptibility} / ${m.roads_km_total}</td>
                      <td style="padding:5px 6px;">${m.bridges_high_susceptibility} / ${m.bridges_total}</td>
                      <td style="padding:5px 6px;"><code>${m.top_shap_driver}</code></td>
                      <td style="padding:5px 6px;font-weight:700;color:${m.dss_priority_tier === 'CRITICAL' ? '#f87171' : m.dss_priority_tier === 'HIGH' ? '#fbbf24' : '#34d399'};">${m.dss_priority_tier} (${m.dss_priority_score})</td>
                    </tr>`).join('')}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        <div class="research-card full-width" style="margin-bottom:16px;">
          <div class="res-card-header">
            <h3>8. Data Quality, Provenance &amp; Real-Time Feed Transparency Dashboard</h3>
          </div>
          <div class="res-card-body">
            <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:10px;font-size:11.5px;margin-bottom:12px;">
              <div style="background:rgba(15,23,42,0.65);color:#e2e8f0;padding:10px;border-radius:8px;border:1px solid rgba(148,163,184,0.25);">
                <strong>Harmonized Grid:</strong> ${st.harmonized_grid?.dimensions?.join('×')} at ${st.harmonized_grid?.approx_resolution_m} m (${st.harmonized_grid?.crs})
              </div>
              <div style="background:rgba(15,23,42,0.65);color:#e2e8f0;padding:10px;border-radius:8px;border:1px solid rgba(148,163,184,0.25);">
                <strong>OSM Infrastructure:</strong> ${fmtInt(st.infrastructure_vectors?.road_features_inside_21_mandals)} road segments (${st.infrastructure_vectors?.total_road_km} km), ${fmtInt(st.infrastructure_vectors?.bridge_segments)} bridges
              </div>
              <div style="background:rgba(15,23,42,0.65);color:#e2e8f0;padding:10px;border-radius:8px;border:1px solid rgba(148,163,184,0.25);">
                <strong>CWC Gauges &amp; Weather API:</strong> ${st.external_services?.cwc_wrd_gauges} | Weather: ${st.external_services?.google_weather_api}
              </div>
            </div>
          </div>
        </div>

        <div class="research-card full-width" id="whatIfSimulatorSection">
          <div class="res-card-header">
            <h3>9. Live What-If XGBoost Susceptibility &amp; SHAP Scenario Simulator</h3>
          </div>
          <div class="res-card-body">
            <div style="display:flex;flex-wrap:wrap;gap:10px;align-items:flex-end;font-size:12px;color:#e2e8f0;">
              <label>Elevation (m)<br><input id="simElev" type="number" value="6" style="width:90px;padding:5px;background:#0f172a;color:#f8fafc;border:1px solid #475569;border-radius:4px;"></label>
              <label>HAND (m)<br><input id="simHand" type="number" value="1.5" step="0.5" style="width:90px;padding:5px;background:#0f172a;color:#f8fafc;border:1px solid #475569;border-radius:4px;"></label>
              <label>Slope (°)<br><input id="simSlope" type="number" value="0.4" step="0.1" style="width:90px;padding:5px;background:#0f172a;color:#f8fafc;border:1px solid #475569;border-radius:4px;"></label>
              <label>River Dist (m)<br><input id="simDist" type="number" value="450" style="width:100px;padding:5px;background:#0f172a;color:#f8fafc;border:1px solid #475569;border-radius:4px;"></label>
              <label>Cropland (0–1)<br><input id="simCrop" type="number" value="0.85" step="0.05" min="0" max="1" style="width:95px;padding:5px;background:#0f172a;color:#f8fafc;border:1px solid #475569;border-radius:4px;"></label>
              <label>Monsoon Rain (mm)<br><input id="simRain" type="number" value="980" style="width:110px;padding:5px;background:#0f172a;color:#f8fafc;border:1px solid #475569;border-radius:4px;"></label>
              <button type="button" id="btnRunCustomShap" class="btn-primary-glow" style="padding:7px 14px;cursor:pointer;">Run Live XGBoost + SHAP</button>
            </div>
            <div id="customShapResult" style="margin-top:10px;font-size:12px;color:#e2e8f0;"></div>
          </div>
        </div>`;

      document.getElementById('btnRunCustomShap')?.addEventListener('click', async () => {
        const resEl = document.getElementById('customShapResult');
        resEl.textContent = 'Running inference...';
        try {
          const r = await fetch('/api/v1/research/predict-scenario', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              elevation: parseFloat(document.getElementById('simElev').value),
              hand: parseFloat(document.getElementById('simHand').value),
              slope: parseFloat(document.getElementById('simSlope').value),
              dist_river_m: parseFloat(document.getElementById('simDist').value),
              crop_frac: parseFloat(document.getElementById('simCrop').value),
              rain_monsoon_mean_mm: parseFloat(document.getElementById('simRain').value),
            }),
          });
          const out = await r.json();
          const drivers = (out.top_shap_contributions || []).slice(0, 5).map(c => `${c.feature}: ${c.shap_value >= 0 ? '+' : ''}${c.shap_value}`).join(' | ');
          resEl.innerHTML = `<strong>Predicted Probability:</strong> ${(out.predicted_probability * 100).toFixed(1)}% (<strong>${out.susceptibility_tier}</strong>) &bull; <strong>Top SHAP Drivers:</strong> ${drivers}`;
        } catch (err) {
          resEl.textContent = `Error: ${err.message}`;
        }
      });

      container.dataset.loaded = 'true';
    } catch (e) {
      container.innerHTML = `<div class="research-card full-width" style="padding:16px;color:#b91c1c;">Error loading research dashboard: ${e.message}</div>`;
    }
  };
})();
