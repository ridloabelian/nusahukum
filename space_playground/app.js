/* NusaHukum-8B v1.0 Legal Explorer, Severance/Tax Calculator & Anti-Hallucination Registry */
(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const DOMAIN_LABELS = {
    all: "Semua Domain",
    uu_pdp_siber: "UU PDP & Siber (ITE)",
    kuhp_nasional_2026: "KUHP Nasional 2026",
    ketenagakerjaan_pesangon: "Ketenagakerjaan & Pesangon",
    perpajakan_regulasi: "Perpajakan (PP 55 / PMK 131)",
    perdata_kontrak_konsumen: "Perdata & Konsumen",
    anti_pasal_fiktif_abstention: "Anti-Pasal Fiktif & Abstention",
  };

  let samples = [];
  let activeDomain = "all";
  let activeIdx = 0;
  let viewMode = "full";

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  function formatIdr(n) {
    const val = Math.round(Number(n) || 0);
    return `Rp${val.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ".")}`;
  }

  function pct(v) {
    if (v === null || v === undefined || Number.isNaN(Number(v))) return "—";
    return `${(Number(v) * 100).toFixed(1)}%`;
  }

  function deltaCell(base, ft, lowerBetter) {
    if (base === null || base === undefined || ft === null || ft === undefined) {
      return "<td>—</td>";
    }
    const diff = (Number(ft) - Number(base)) * 100;
    const sign = diff >= 0 ? "+" : "";
    const good = lowerBetter ? diff <= 0 : diff >= 0;
    return `<td class="${good ? "delta-pos" : "delta-neg"}">${sign}${diff.toFixed(1)} pp</td>`;
  }

  function stripSpecials(rawText) {
    let txt = String(rawText || "");
    const endIdx = txt.indexOf("<|im_end|>");
    if (endIdx >= 0) txt = txt.slice(0, endIdx);
    const eotIdx = txt.indexOf("<|endoftext|>");
    if (eotIdx >= 0) txt = txt.slice(0, eotIdx);
    return txt.trim();
  }

  function extractThinkOutside(rawText) {
    const txt = stripSpecials(rawText);
    const m = txt.match(/<think>([\s\S]*?)<\/think>/);
    if (m) {
      return {
        think: m[1].trim(),
        outside: txt.replace(/<think>[\s\S]*?<\/think>/g, "").trim(),
      };
    }
    return { think: null, outside: txt.trim() };
  }

  function formatColumn(item, who) {
    let raw = "";
    if (who === "gt") raw = item.gold_response || "";
    else if (who === "base") raw = item.base_raw_output || "(Belum dievaluasi)";
    else raw = item.finetuned_raw_output || "(Belum dievaluasi)";

    raw = stripSpecials(raw);
    const parts = extractThinkOutside(raw);
    if (viewMode === "think") {
      return parts.think ? `<think>\n${parts.think}\n</think>` : "(Tidak ada blok <think>...</think> tertutup)";
    }
    if (viewMode === "answer") {
      return parts.outside || "(Kosong / terpotong sebelum </think>)";
    }
    return raw;
  }

  function renderScoreBadges(el, scores) {
    if (!scores) {
      el.innerHTML = "";
      return;
    }
    const tags = [
      ["Kesimpulan Eksak", scores.exact_answer_acc === 1],
      ["Bahasa ID Murni", scores.indonesian_purity === 1],
      ["Penafian Hukum", scores.disclaimer_present === 1],
      [`Rubrik ${pct(scores.rubric_step_completeness)}`, scores.rubric_step_completeness >= 0.85],
    ];
    if (scores.abstention_acc !== null && scores.abstention_acc !== undefined) {
      tags.push(["Tolak/Abstain", scores.abstention_acc === 1]);
    }
    el.innerHTML = tags
      .map(([lbl, ok]) => `<span class="tag ${ok ? "ok" : "bad"}">${escapeHtml(lbl)}</span>`)
      .join("");
  }

  function filteredIndices() {
    return samples
      .map((s, i) => ({ s, i }))
      .filter((x) => activeDomain === "all" || x.s.domain === activeDomain)
      .map((x) => x.i);
  }

  function renderSample() {
    const visible = filteredIndices();
    if (!visible.length) return;
    if (!visible.includes(activeIdx)) activeIdx = visible[0];

    $("sample-pills").innerHTML = visible
      .map((idx) => {
        const s = samples[idx];
        return `<button type="button" class="pill ${idx === activeIdx ? "active" : ""}" data-idx="${idx}">${escapeHtml(DOMAIN_LABELS[s.domain] || s.domain)} #${idx + 1}</button>`;
      })
      .join("");

    Array.from($("sample-pills").children).forEach((btn) => {
      btn.addEventListener("click", () => {
        activeIdx = Number(btn.dataset.idx);
        renderSample();
      });
    });

    const item = samples[activeIdx];
    $("sample-meta").textContent = `ID: ${item.id} | Domain: ${item.domain} | Archetype: ${item.archetype} | Gold: ${item.gold_answer}`;
    $("question-domain-label").textContent = DOMAIN_LABELS[item.domain] || item.domain;
    $("question-body").textContent = item.question;

    renderScoreBadges($("gt-badges"), {
      exact_answer_acc: 1,
      indonesian_purity: 1,
      disclaimer_present: 1,
      rubric_step_completeness: 1,
    });
    renderScoreBadges($("base-badges"), item.base_scores);
    renderScoreBadges($("ft-badges"), item.finetuned_scores);

    $("gt-view").textContent = formatColumn(item, "gt");
    $("base-view").textContent = formatColumn(item, "base");
    $("ft-view").textContent = formatColumn(item, "ft");
  }

  function renderMetrics(metrics) {
    const baseOv = (metrics.base || {}).overall || {};
    const ftOv = (metrics.finetuned || {}).overall || {};

    const rows = [
      ["Exact Legal Conclusion Accuracy (n=360)", baseOv.exact_answer_acc, ftOv.exact_answer_acc, false],
      ["Format Tag Compliance (Kesimpulan Hukum:)", baseOv.format_tag_compliance, ftOv.format_tag_compliance, false],
      ["Fake-Pasal & Abstention Accuracy (n=60)", baseOv.abstention_acc, ftOv.abstention_acc, false],
      ["Fake-Pasal Rejection Accuracy (n=45)", baseOv.fake_pasal_rejection_acc, ftOv.fake_pasal_rejection_acc, false],
      ["Bahasa Indonesia Reasoning Purity", baseOv.indonesian_purity_rate, ftOv.indonesian_purity_rate, false],
      ["Non-Indonesian Drift Rate (lower better)", baseOv.non_english_drift_rate, ftOv.non_english_drift_rate, true],
      ["Legal Disclaimer Rate", baseOv.disclaimer_rate, ftOv.disclaimer_rate, false],
      ["Rubric Step Completeness", baseOv.rubric_step_completeness, ftOv.rubric_step_completeness, false],
    ];

    $("bench-overall-table").innerHTML = rows
      .map(
        ([label, b, f, lb]) =>
          `<tr><td>${escapeHtml(label)}</td><td>${pct(b)}</td><td><strong>${pct(f)}</strong></td>${deltaCell(b, f, lb)}</tr>`
      )
      .join("");

    const baseDom = (metrics.base || {}).per_domain || {};
    const ftDom = (metrics.finetuned || {}).per_domain || {};
    const domKeys = Object.keys(ftDom);
    $("bench-domain-table").innerHTML = domKeys
      .map((dom) => {
        const bd = baseDom[dom] || {};
        const fd = ftDom[dom] || {};
        return `<tr>
          <td>${escapeHtml(DOMAIN_LABELS[dom] || dom)}</td>
          <td>${fd.count ?? "—"}</td>
          <td>${pct(bd.exact_answer_acc)}</td>
          <td><strong>${pct(fd.exact_answer_acc)}</strong></td>
          <td>${pct(bd.indonesian_purity_rate)}</td>
          <td><strong>${pct(fd.indonesian_purity_rate)}</strong></td>
          <td>${pct(fd.disclaimer_rate)}</td>
          <td>${pct(fd.rubric_step_completeness)}</td>
        </tr>`;
      })
      .join("");
  }

  function updateSeveranceCalc() {
    const wage = Math.max(0, Number($("sev-wage").value) || 0);
    const years = Math.max(0, Math.floor(Number($("sev-years").value) || 0));
    const reason = $("sev-reason").value;

    const upM = years < 1 ? 1 : Math.min(9, years + 1);
    let upmkM = 0;
    if (years >= 24) upmkM = 10;
    else if (years >= 21) upmkM = 8;
    else if (years >= 18) upmkM = 7;
    else if (years >= 15) upmkM = 6;
    else if (years >= 12) upmkM = 5;
    else if (years >= 9) upmkM = 4;
    else if (years >= 6) upmkM = 3;
    else if (years >= 3) upmkM = 2;

    const multMap = {
      efisiensi_non_rugi: [1.0, "Pasal 43(2)"],
      efisiensi_rugi: [0.5, "Pasal 43(1)"],
      pensiun: [1.75, "Pasal 56"],
      meninggal_dunia: [2.0, "Pasal 57"],
    };
    const [mult, pasal] = multMap[reason] || [1.0, "Pasal 43(2)"];
    const upVal = Math.round(wage * upM * mult);
    const upmkVal = Math.round(wage * upmkM);
    const total = upVal + upmkVal;

    $("sev-out").textContent =
      `Dasar: ${pasal} PP 35/2021\n` +
      `UP Dasar (${upM} bln × ${mult}x): ${formatIdr(upVal)}\n` +
      `UPMK (${upmkM} bln × 1x): ${formatIdr(upmkVal)}\n` +
      `Total (excl. UPH cuti): ${formatIdr(total)}`;
  }

  function updateTaxCalc() {
    const wp = $("tax-wp").value;
    const omzet = Math.max(0, Number($("tax-omzet").value) || 0);
    const nonMewah = Math.max(0, Number($("tax-nonmewah").value) || 0);
    const mewah = Math.max(0, Number($("tax-mewah").value) || 0);

    const exempt = wp === "op" ? 500_000_000 : 0;
    const taxableOmzet = Math.max(0, omzet - exempt);
    const pphFinal = Math.round(taxableOmzet * 0.005);

    const ppnNonMewah = Math.round(nonMewah * (11 / 12) * 0.12);
    const ppnMewah = Math.round(mewah * 0.12);
    const totalPpn = ppnNonMewah + ppnMewah;

    $("tax-out").textContent =
      `PP 55/2022 PPh Final 0,5%:\n` +
      `  DPP Kena Pajak: ${formatIdr(taxableOmzet)}\n` +
      `  PPh Final Terutang: ${formatIdr(pphFinal)}\n` +
      `PMK 131/2024 PPN:\n` +
      `  Non-Mewah (11/12×12%=11%): ${formatIdr(ppnNonMewah)}\n` +
      `  Mewah PPnBM (12%): ${formatIdr(ppnMewah)}\n` +
      `  Total PPN Faktur: ${formatIdr(totalPpn)}`;
  }

  function updateRegistryCheck() {
    const raw = $("reg-law").value.split("|");
    const law = raw[0];
    const maxP = Number(raw[1]);
    const pNum = Math.floor(Number($("reg-pasal").value) || 0);
    const valid = pNum >= 1 && pNum <= maxP;
    $("reg-out").textContent = valid
      ? `STATUS: VALID (Dalam Rentang Positif)\nPasal ${pNum} berada dalam batas resmi ${law} (Pasal 1..${maxP}).`
      : `STATUS: TOLAK SITASI FIKTIF!\nPasal ${pNum} TIDAK EKSIS di ${law} (maksimal hanya Pasal ${maxP}).\nKesimpulan Hukum: TIDAK DAPAT DITENTUKAN`;
  }

  function setupControls() {
    const doms = ["all", ...Array.from(new Set(samples.map((s) => s.domain)))];
    $("domain-filter").innerHTML = doms
      .map((d) => `<button type="button" class="pill ${d === activeDomain ? "active" : ""}" data-dom="${escapeHtml(d)}">${escapeHtml(DOMAIN_LABELS[d] || d)}</button>`)
      .join("");
    Array.from($("domain-filter").children).forEach((btn) => {
      btn.addEventListener("click", () => {
        activeDomain = btn.dataset.dom;
        Array.from($("domain-filter").children).forEach((b) => b.classList.toggle("active", b === btn));
        renderSample();
      });
    });

    Array.from($("view-tabs").children).forEach((btn) => {
      btn.addEventListener("click", () => {
        viewMode = btn.dataset.view;
        Array.from($("view-tabs").children).forEach((b) => b.classList.toggle("active", b === btn));
        renderSample();
      });
    });

    ["sev-wage", "sev-years", "sev-reason"].forEach((id) => {
      $(id).addEventListener("input", updateSeveranceCalc);
      $(id).addEventListener("change", updateSeveranceCalc);
    });
    ["tax-wp", "tax-omzet", "tax-nonmewah", "tax-mewah"].forEach((id) => {
      $(id).addEventListener("input", updateTaxCalc);
      $(id).addEventListener("change", updateTaxCalc);
    });
    ["reg-law", "reg-pasal"].forEach((id) => {
      $(id).addEventListener("input", updateRegistryCheck);
      $(id).addEventListener("change", updateRegistryCheck);
    });
    updateSeveranceCalc();
    updateTaxCalc();
    updateRegistryCheck();
  }

  async function init() {
    try {
      const [mRes, sRes] = await Promise.all([
        fetch("./data/eval_metrics.json"),
        fetch("./data/showcase_samples.json"),
      ]);
      if (!mRes.ok || !sRes.ok) throw new Error("Gagal memuat file data evaluasi.");
      const metrics = await mRes.json();
      samples = await sRes.json();
      renderMetrics(metrics);
      setupControls();
      renderSample();
    } catch (err) {
      $("status-banner").classList.remove("hidden");
      $("status-banner").textContent = `Gagal memuat showcase: ${err.message}`;
    }
  }

  init();
})();
