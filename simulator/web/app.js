let presetsData = {};
let playTimer = null;
let lastState = null;

async function api(url, method = "GET", body = null) {
  const opts = { method, headers: {} };
  if (body !== null) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  const res = await fetch(url, opts);
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.error || "Request failed");
  }
  return data;
}

function showError(msg) {
  const el = document.getElementById("error-banner");
  if (!msg) {
    el.classList.add("hidden");
    el.textContent = "";
  } else {
    el.textContent = msg;
    el.classList.remove("hidden");
  }
}

function readConfigFromUI() {
  return {
    address_bits: Number(document.getElementById("cfg-addr-bits").value),
    cache_size_bytes: Number(document.getElementById("cfg-cache-size").value),
    block_size_bytes: Number(document.getElementById("cfg-block-size").value),
    associativity: Number(document.getElementById("cfg-assoc").value),
    cache_policy: document.getElementById("cfg-cache-policy").value,
    write_policy: document.getElementById("cfg-write-policy").value,
    cache_latency_cycles: Number(document.getElementById("cfg-cache-lat").value),
    ram_size_bytes: Number(document.getElementById("cfg-ram-size").value),
    page_size_bytes: Number(document.getElementById("cfg-page-size").value),
    page_policy: document.getElementById("cfg-page-policy").value,
    ram_latency_cycles: Number(document.getElementById("cfg-ram-lat").value),
    disk_latency_cycles: Number(document.getElementById("cfg-disk-lat").value),
  };
}

function applyConfigToUI(cfg) {
  if (!cfg) return;
  if (cfg.cache_size_bytes) document.getElementById("cfg-cache-size").value = String(cfg.cache_size_bytes);
  if (cfg.block_size_bytes) document.getElementById("cfg-block-size").value = String(cfg.block_size_bytes);
  if (cfg.associativity !== undefined) document.getElementById("cfg-assoc").value = String(cfg.associativity);
  if (cfg.cache_policy) document.getElementById("cfg-cache-policy").value = cfg.cache_policy;
  if (cfg.write_policy) document.getElementById("cfg-write-policy").value = cfg.write_policy;
  if (cfg.ram_size_bytes) document.getElementById("cfg-ram-size").value = String(cfg.ram_size_bytes);
  if (cfg.page_size_bytes) document.getElementById("cfg-page-size").value = String(cfg.page_size_bytes);
  if (cfg.page_policy) document.getElementById("cfg-page-policy").value = cfg.page_policy;
}

function stopAutoPlay() {
  if (playTimer) {
    clearInterval(playTimer);
    playTimer = null;
    document.getElementById("btn-play").textContent = "Auto Play";
  }
}

function render(state) {
  lastState = state;
  const cfg = state.config;
  const stats = state.stats;
  const metrics = state.metrics;
  const lastEv = state.last_event || (state.history.length ? state.history[state.history.length - 1] : null);

  // Geometry pills & bit fields
  document.getElementById("bit-geometry").textContent =
    `${cfg.address_bits}-bit address | ${cfg.num_cache_sets} set(s) x ${cfg.effective_associativity}-way (${cfg.num_cache_lines} lines) | ${cfg.num_ram_frames} RAM frames`;
  document.getElementById("cache-bits-summary").textContent =
    `Tag ${cfg.tag_bits}b | Index ${cfg.set_index_bits}b | Offset ${cfg.block_offset_bits}b`;
  document.getElementById("vm-bits-summary").textContent =
    `VPN ${cfg.vpn_bits}b | Page Offset ${cfg.page_offset_bits}b`;
  document.getElementById("cache-geom-pill").textContent = `${cfg.num_cache_sets} sets x ${cfg.effective_associativity}w`;
  document.getElementById("ram-geom-pill").textContent = `${cfg.num_ram_frames} frames (${cfg.page_size_bytes}B)`;
  document.getElementById("disk-geom-pill").textContent = `${state.disk_pages.length} pages`;

  const doneSteps = state.total_trace_steps - state.remaining_steps;
  document.getElementById("progress-pill").textContent = `Step ${doneSteps} / ${state.total_trace_steps}`;

  // Address breakdown + flow animation
  const nCpu = document.getElementById("node-cpu");
  const nCache = document.getElementById("node-cache");
  const nRam = document.getElementById("node-ram");
  const nDisk = document.getElementById("node-disk");
  [nCpu, nCache, nRam, nDisk].forEach((n) => n.classList.remove("active-hit", "active-miss", "active-fault"));

  if (lastEv) {
    document.getElementById("addr-badge").textContent = `${lastEv.op} ${lastEv.address_hex}`;
    document.getElementById("val-tag").textContent = `0x${lastEv.tag.toString(16).toUpperCase()}`;
    document.getElementById("val-idx").textContent = String(lastEv.set_index);
    document.getElementById("val-boff").textContent = `0x${lastEv.block_offset.toString(16).toUpperCase()}`;
    document.getElementById("val-vpn").textContent = `0x${lastEv.vpn.toString(16).toUpperCase()} -> F${lastEv.pfn}`;
    document.getElementById("val-poff").textContent = `0x${lastEv.page_offset.toString(16).toUpperCase()}`;
    document.getElementById("step-cycles-pill").textContent = `${lastEv.cycles} cycles`;
    document.getElementById("flow-message").textContent = `${lastEv.path} — ${lastEv.notes}`;

    nCpu.classList.add("active-hit");
    document.getElementById("node-cpu-sub").textContent = `${lastEv.op} ${lastEv.address_hex}`;
    if (lastEv.cache_hit) {
      nCache.classList.add("active-hit");
      document.getElementById("node-cache-sub").textContent = "HIT";
      document.getElementById("node-ram-sub").textContent = "Bypassed";
      document.getElementById("node-disk-sub").textContent = "Idle";
    } else if (!lastEv.page_fault) {
      nCache.classList.add("active-miss");
      nRam.classList.add("active-hit");
      document.getElementById("node-cache-sub").textContent = `MISS (${lastEv.miss_type})`;
      document.getElementById("node-ram-sub").textContent = `HIT (Frame ${lastEv.pfn})`;
      document.getElementById("node-disk-sub").textContent = "Idle";
    } else {
      nCache.classList.add("active-miss");
      nRam.classList.add("active-miss");
      nDisk.classList.add("active-fault");
      document.getElementById("node-cache-sub").textContent = `MISS (${lastEv.miss_type})`;
      document.getElementById("node-ram-sub").textContent = `FAULT -> Frame ${lastEv.pfn}`;
      document.getElementById("node-disk-sub").textContent =
        lastEv.disk_writes > 0 ? "Read + Swap-Out" : "Page-In Read";
    }
  } else {
    document.getElementById("addr-badge").textContent = "Idle";
    document.getElementById("val-tag").textContent = "-";
    document.getElementById("val-idx").textContent = "-";
    document.getElementById("val-boff").textContent = "-";
    document.getElementById("val-vpn").textContent = "-";
    document.getElementById("val-poff").textContent = "-";
    document.getElementById("step-cycles-pill").textContent = "0 cycles";
    document.getElementById("flow-message").textContent = 'Load a trace or click "Step Next" to inspect memory traversal.';
    document.getElementById("node-cpu-sub").textContent = "Ready";
    document.getElementById("node-cache-sub").textContent = "SRAM";
    document.getElementById("node-ram-sub").textContent = "DRAM";
    document.getElementById("node-disk-sub").textContent = "SSD / HDD";
  }

  // KPIs
  document.getElementById("kpi-hit-rate").textContent = `${metrics.cache_hit_rate}%`;
  document.getElementById("kpi-hit-sub").textContent = `${stats.cache_hits} hits / ${stats.cache_misses} misses`;
  document.getElementById("kpi-3c").textContent = `${stats.compulsory_misses} / ${stats.capacity_misses} / ${stats.conflict_misses}`;
  document.getElementById("kpi-pf-rate").textContent = `${metrics.page_fault_rate}%`;
  document.getElementById("kpi-pf-sub").textContent = `${stats.page_faults} faults | ${stats.ram_hits} RAM hits`;
  document.getElementById("kpi-amat").textContent = `${metrics.amat_cycles} cy`;
  document.getElementById("kpi-cycles-sub").textContent = `Total: ${stats.total_cycles.toLocaleString()} cycles`;
  document.getElementById("kpi-disk").textContent = `${stats.disk_reads} / ${stats.disk_writes}`;
  document.getElementById("kpi-speedup").textContent = `Speedup vs Disk: ${metrics.speedup_vs_disk}x`;

  // Cache sets view
  const cacheEl = document.getElementById("cache-view");
  cacheEl.innerHTML = state.cache_sets
    .map((cset, sIdx) => {
      const ways = cset
        .map((ln, wIdx) => {
          const isHl = lastEv && lastEv.set_index === sIdx && ln.valid && ln.tag === lastEv.tag;
          const cls = ["line-box", ln.valid ? "valid" : "", ln.dirty ? "dirty" : "", isHl ? "highlight" : ""]
            .filter(Boolean)
            .join(" ");
          if (!ln.valid) {
            return `<div class="${cls}"><div>Way ${wIdx}</div><div class="muted">Empty</div></div>`;
          }
          return `<div class="${cls}">
            <div>W${wIdx} ${ln.dirty ? '<span class="badge b-dirty">DIRTY</span>' : '<span class="badge b-hit">VALID</span>'}</div>
            <div>Tag: 0x${ln.tag.toString(16).toUpperCase()}</div>
            <div class="muted">VPN 0x${ln.vpn.toString(16).toUpperCase()} | u=${ln.last_used}</div>
          </div>`;
        })
        .join("");
      return `<div class="cache-set-row"><div class="set-label">Set ${sIdx}</div><div class="ways-grid">${ways}</div></div>`;
    })
    .join("");

  // RAM frames view
  const ramEl = document.getElementById("ram-view");
  ramEl.innerHTML = `<div class="ways-grid">${state.ram_frames
    .map((f) => {
      const isHl = lastEv && lastEv.pfn === f.frame_id;
      const cls = ["line-box", f.valid ? "valid" : "", f.dirty ? "dirty" : "", isHl ? "highlight" : ""]
        .filter(Boolean)
        .join(" ");
      if (!f.valid) {
        return `<div class="${cls}"><div>Frame ${f.frame_id}</div><div class="muted">Free</div></div>`;
      }
      return `<div class="${cls}">
        <div>F${f.frame_id} ${f.dirty ? '<span class="badge b-dirty">DIRTY</span>' : '<span class="badge b-hit">IN RAM</span>'}</div>
        <div>VPN: 0x${f.vpn.toString(16).toUpperCase()}</div>
        <div class="muted">Ref=${f.ref_bit ? 1 : 0} | u=${f.last_used}</div>
      </div>`;
    })
    .join("")}</div>`;

  // Page table chips
  const ptEl = document.getElementById("pagetable-view");
  ptEl.innerHTML = state.page_table.length
    ? state.page_table.map((p) => `<div class="pt-chip">${p.vpn_hex} &rarr; F${p.pfn}</div>`).join("")
    : '<span class="muted small-note">No virtual pages mapped yet.</span>';

  // Disk pages view
  const diskEl = document.getElementById("disk-view");
  diskEl.innerHTML = state.disk_pages.length
    ? `<div class="ways-grid">${state.disk_pages
        .map(
          (d) => `<div class="line-box valid">
            <div>VPN 0x${d.vpn.toString(16).toUpperCase()}</div>
            <div class="muted">Reads: ${d.reads} | Writes: ${d.writes}</div>
          </div>`
        )
        .join("")}</div>`
    : '<span class="muted small-note">Backing store idle.</span>';

  // History log (reverse chronological)
  const histEl = document.getElementById("history-body");
  const rows = [...state.history].reverse().slice(0, 100);
  histEl.innerHTML = rows
    .map((ev) => {
      const badge = ev.cache_hit
        ? '<span class="badge b-hit">CACHE HIT</span>'
        : ev.page_fault
        ? '<span class="badge b-pf">PAGE FAULT</span>'
        : '<span class="badge b-ram">RAM HIT</span>';
      return `<tr>
        <td class="mono">${ev.step}</td>
        <td class="mono">${ev.op}</td>
        <td class="mono">${ev.address_hex}</td>
        <td class="mono">0x${ev.vpn.toString(16).toUpperCase()} &rarr; F${ev.pfn}</td>
        <td class="mono">0x${ev.tag.toString(16).toUpperCase()} / S${ev.set_index} / 0x${ev.block_offset.toString(16).toUpperCase()}</td>
        <td>${badge}</td>
        <td>${ev.miss_type || "-"}</td>
        <td class="mono">${ev.cycles}</td>
        <td>${ev.notes}</td>
      </tr>`;
    })
    .join("");

  if (state.remaining_steps === 0) {
    stopAutoPlay();
  }
}

async function initWithCurrentUI() {
  stopAutoPlay();
  showError("");
  try {
    const state = await api("/api/init", "POST", {
      config: readConfigFromUI(),
      trace: document.getElementById("trace-input").value,
    });
    render(state);
  } catch (err) {
    showError(err.message);
  }
}

async function runCompare() {
  showError("");
  try {
    const data = await api("/api/compare", "POST", {
      config: readConfigFromUI(),
      trace: document.getElementById("trace-input").value,
      mode: document.getElementById("compare-mode").value,
    });
    const maxAmat = Math.max(...data.results.map((r) => r.metrics.amat_cycles), 1);

    document.getElementById("compare-charts").innerHTML = `
      <div class="chart-card">
        <h3>Cache Hit Rate (%)</h3>
        ${data.results
          .map(
            (r) => `<div class="bar-row">
              <span>${r.label}</span>
              <div class="bar-track"><div class="bar-fill" style="width:${r.metrics.cache_hit_rate}%"></div></div>
              <span class="mono">${r.metrics.cache_hit_rate}%</span>
            </div>`
          )
          .join("")}
      </div>
      <div class="chart-card">
        <h3>AMAT (Cycles — Lower is Better)</h3>
        ${data.results
          .map(
            (r) => `<div class="bar-row">
              <span>${r.label}</span>
              <div class="bar-track"><div class="bar-fill amat" style="width:${Math.round((r.metrics.amat_cycles / maxAmat) * 100)}%"></div></div>
              <span class="mono">${r.metrics.amat_cycles}</span>
            </div>`
          )
          .join("")}
      </div>
    `;

    document.getElementById("compare-body").innerHTML = data.results
      .map(
        (r) => `<tr>
          <td><strong>${r.label}</strong></td>
          <td class="mono">${r.metrics.cache_hit_rate}%</td>
          <td class="mono">${r.stats.cache_hits} / ${r.stats.cache_misses}</td>
          <td class="mono">${r.stats.compulsory_misses} / ${r.stats.capacity_misses} / ${r.stats.conflict_misses}</td>
          <td class="mono">${r.stats.page_faults} (${r.metrics.page_fault_rate}%)</td>
          <td class="mono">${r.stats.disk_reads} / ${r.stats.disk_writes}</td>
          <td class="mono">${r.metrics.amat_cycles}</td>
          <td class="mono">${r.stats.total_cycles.toLocaleString()}</td>
        </tr>`
      )
      .join("");
  } catch (err) {
    showError(err.message);
  }
}

async function bootstrap() {
  // Tab switching
  document.querySelectorAll(".tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(btn.dataset.tab).classList.add("active");
    });
  });

  // Load presets
  presetsData = await api("/api/presets");
  const sel = document.getElementById("preset-select");
  Object.entries(presetsData).forEach(([key, p]) => {
    const opt = document.createElement("option");
    opt.value = key;
    opt.textContent = p.name;
    sel.appendChild(opt);
  });

  const selectPreset = (key) => {
    const p = presetsData[key];
    if (!p) return;
    document.getElementById("preset-desc").textContent = p.description;
    document.getElementById("trace-input").value = p.trace;
    applyConfigToUI(p.recommended_config);
  };

  sel.addEventListener("change", () => {
    selectPreset(sel.value);
    initWithCurrentUI();
  });

  selectPreset("sequential_locality");
  await initWithCurrentUI();
  if (new URLSearchParams(window.location.search).get("autorun") === "1") {
    const state = await api("/api/run", "POST", {});
    render(state);
  }

  document.getElementById("btn-apply").addEventListener("click", initWithCurrentUI);
  document.getElementById("btn-step").addEventListener("click", async () => {
    showError("");
    const state = await api("/api/step", "POST", {});
    render(state);
  });
  document.getElementById("btn-run-all").addEventListener("click", async () => {
    stopAutoPlay();
    showError("");
    const state = await api("/api/run", "POST", {});
    render(state);
  });
  document.getElementById("btn-reset").addEventListener("click", async () => {
    stopAutoPlay();
    showError("");
    const state = await api("/api/reset", "POST", {});
    render(state);
  });
  document.getElementById("btn-play").addEventListener("click", () => {
    if (playTimer) {
      stopAutoPlay();
      return;
    }
    document.getElementById("btn-play").textContent = "Pause";
    const delay = Number(document.getElementById("play-speed").value);
    playTimer = setInterval(async () => {
      if (!lastState || lastState.remaining_steps === 0) {
        stopAutoPlay();
        return;
      }
      const state = await api("/api/step", "POST", {});
      render(state);
    }, delay);
  });
  document.getElementById("btn-manual").addEventListener("click", async () => {
    showError("");
    try {
      const state = await api("/api/op", "POST", {
        op: document.getElementById("manual-op").value,
        address: document.getElementById("manual-addr").value,
      });
      render(state);
    } catch (err) {
      showError(err.message);
    }
  });
  document.getElementById("btn-run-compare").addEventListener("click", runCompare);
}

bootstrap().catch((err) => showError(err.message));
