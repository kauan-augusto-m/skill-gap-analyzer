const form = document.querySelector("#analyzer-form");
const results = document.querySelector("#results");
const errorBox = document.querySelector("#error-message");
const submitButton = document.querySelector("#submit-button");
const exportButton = document.querySelector("#export-button");
const fileInput = document.querySelector("#resume-file");
const fileLabel = document.querySelector("#file-label");
const selectedSkills = new Set();
let markdownReport = "";

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  })[character]);
}

function selectedValue(name) {
  return document.querySelector(`input[name="${name}"]:checked`).value;
}

function refreshMode() {
  const profileIsPdf = selectedValue("profile-mode") === "pdf";
  document.querySelector("#pdf-fields").hidden = !profileIsPdf;
  document.querySelector("#manual-fields").hidden = profileIsPdf;
  const isBatch = selectedValue("analysis-mode") === "batch";
  document.querySelector("#single-fields").hidden = isBatch;
  document.querySelector("#batch-fields").hidden = !isBatch;
  document.querySelector(".button-label").textContent = isBatch
    ? "Comparar vagas" : "Analisar compatibilidade";
}

document.querySelectorAll('input[name="profile-mode"], input[name="analysis-mode"]').forEach((radio) => {
  radio.addEventListener("change", refreshMode);
});

function renderSkillChips() {
  const container = document.querySelector("#selected-skills");
  container.innerHTML = [...selectedSkills].map((skill) => `
    <span class="skill-chip">${escapeHtml(skill)}
      <button type="button" data-remove-skill="${escapeHtml(skill)}" aria-label="Remover ${escapeHtml(skill)}">×</button>
    </span>`).join("");
}

function addSkill() {
  const input = document.querySelector("#skill-input");
  const skill = input.value.trim();
  if (!skill) return;
  selectedSkills.add(skill);
  input.value = "";
  renderSkillChips();
  input.focus();
}

document.querySelector("#add-skill").addEventListener("click", addSkill);
document.querySelector("#skill-input").addEventListener("keydown", (event) => {
  if (event.key === "Enter") {
    event.preventDefault();
    addSkill();
  }
});
document.querySelector("#selected-skills").addEventListener("click", (event) => {
  const button = event.target.closest("[data-remove-skill]");
  if (!button) return;
  selectedSkills.delete(button.dataset.removeSkill);
  renderSkillChips();
});

fileInput.addEventListener("change", () => {
  const file = fileInput.files[0];
  fileLabel.textContent = file ? file.name : "Escolha um PDF ou arraste aqui";
  hideError();
});

const uploadBox = document.querySelector(".upload-box");
["dragenter", "dragover"].forEach((eventName) => uploadBox.addEventListener(eventName, (event) => {
  event.preventDefault();
  uploadBox.classList.add("dragging");
}));
["dragleave", "drop"].forEach((eventName) => uploadBox.addEventListener(eventName, (event) => {
  event.preventDefault();
  uploadBox.classList.remove("dragging");
}));
uploadBox.addEventListener("drop", (event) => {
  const file = event.dataTransfer.files[0];
  if (!file) return;
  const transfer = new DataTransfer();
  transfer.items.add(file);
  fileInput.files = transfer.files;
  fileInput.dispatchEvent(new Event("change"));
});

function hideError() {
  errorBox.hidden = true;
  errorBox.textContent = "";
}

function showError(message) {
  errorBox.textContent = message;
  errorBox.hidden = false;
}

function errorText(detail) {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg || "Dados inválidos").join("; ");
  }
  return "Não foi possível concluir a análise. Verifique os dados e tente novamente.";
}

function chips(items, kind) {
  if (!items?.length) return '<span class="result-chip neutral">Nenhuma</span>';
  return items.map((item) => `<span class="result-chip ${kind}">${escapeHtml(item)}</span>`).join("");
}

function metric(label, value, primary = false) {
  return `<div class="metric-card${primary ? " primary-metric" : ""}"><span>${escapeHtml(label)}</span><strong>${Number(value).toFixed(1)}%</strong></div>`;
}

function renderSingle(data) {
  const study = data.sugestoes_estudo?.length
    ? `<ul class="study-list">${data.sugestoes_estudo.map((skill) => `<li>Priorize o estudo de <strong>${escapeHtml(skill)}</strong></li>`).join("")}</ul>`
    : '<span class="result-chip found">Nenhuma lacuna identificada</span>';
  return `
    <div class="metric-grid">
      ${metric("Aderência geral", data.aderencia_geral, true)}
      ${metric("Requisitos obrigatórios", data.aderencia_obrigatoria)}
    </div>
    <section class="result-section"><h3>Habilidades encontradas <span class="count">${data.habilidades_identificadas.length}</span></h3><div class="list-chips">${chips(data.habilidades_identificadas, "found")}</div></section>
    <section class="result-section"><h3>Habilidades ausentes <span class="count">${data.habilidades_ausentes.length}</span></h3><div class="list-chips">${chips(data.habilidades_ausentes, "missing")}</div></section>
    <section class="result-section"><h3>Plano de estudo</h3>${study}</section>`;
}

function renderDemand(items) {
  if (!items?.length) return '<span class="result-chip neutral">Nenhuma lacuna encontrada</span>';
  return `<ul class="study-list">${items.map((item) => `<li><span><strong>${escapeHtml(item.habilidade)}</strong> · ${escapeHtml(item.categoria)} · aparece em ${item.ocorrencias_total} vaga(s) (${Number(item.percentual_vagas).toFixed(1)}%)</span></li>`).join("")}</ul>`;
}

function renderBatch(data) {
  const ranking = data.ranking.map((job, index) => `
    <article class="ranking-card">
      <div class="ranking-top"><strong>${index + 1}. ${escapeHtml(job.titulo)}</strong><span>${Number(job.aderencia_geral).toFixed(1)}%</span></div>
      <div class="progress-track" role="progressbar" aria-label="Aderência de ${escapeHtml(job.titulo)}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${job.aderencia_geral}"><div class="progress-fill" style="width:${Math.max(0, Math.min(100, job.aderencia_geral))}%"></div></div>
      <div class="ranking-meta">${Number(job.aderencia_obrigatoria).toFixed(1)}% nos requisitos obrigatórios · ${job.habilidades_ausentes.length} habilidade(s) ausente(s)</div>
    </article>`).join("");
  return `
    <div class="metric-grid">
      ${metric("Aderência média", data.aderencia_media_geral, true)}
      ${metric("Obrigatórios", data.aderencia_media_obrigatoria)}
    </div>
    <section class="result-section"><h3>Ranking de vagas <span class="count">${data.total_vagas}</span></h3><div class="ranking-list">${ranking}</div></section>
    <section class="result-section"><h3>Mais exigidas pelo mercado</h3>${renderDemand(data.habilidades_mais_exigidas.slice(0, 7))}</section>
    <section class="result-section"><h3>Lacunas prioritárias</h3>${renderDemand(data.plano_estudo_priorizado.slice(0, 7))}</section>`;
}

function displayResult(data, mode) {
  markdownReport = data.markdown || "";
  exportButton.disabled = !markdownReport;
  results.innerHTML = mode === "batch" ? renderBatch(data) : renderSingle(data);
  results.setAttribute("aria-busy", "false");
}

async function loadSkills() {
  try {
    const response = await fetch("/skills");
    if (!response.ok) return;
    const data = await response.json();
    const names = Object.values(data.categorias).flat();
    document.querySelector("#skills-suggestions").innerHTML = [...new Set(names)]
      .map((skill) => `<option value="${escapeHtml(skill)}"></option>`).join("");
  } catch {
    // A análise continua disponível mesmo se as sugestões não carregarem.
  }
}

function parseBatch(text) {
  return text.split(/^\s*---+\s*$/m).map((description, index) => {
    const normalized = description.trim();
    if (!normalized) return null;
    const firstLine = normalized.split(/\r?\n/, 1)[0].trim();
    const title = firstLine.length > 80 ? `Vaga ${index + 1}` : firstLine;
    return { titulo: title || `Vaga ${index + 1}`, descricao: normalized };
  }).filter(Boolean);
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  hideError();
  const profileMode = selectedValue("profile-mode");
  const mode = selectedValue("analysis-mode");
  const data = new FormData();

  if (profileMode === "pdf") {
    const file = fileInput.files[0];
    if (!file) return showError("Selecione o currículo em PDF.");
    if (!file.name.toLowerCase().endsWith(".pdf")) return showError("O currículo precisa ser um arquivo PDF.");
    if (file.size === 0) return showError("O arquivo PDF está vazio.");
    if (file.size > 10 * 1024 * 1024) return showError("O PDF excede o limite de 10 MB.");
    data.append("curriculo", file);
  } else {
    if (selectedSkills.size === 0) return showError("Adicione ao menos uma habilidade ao seu perfil.");
    data.append("habilidades_json", JSON.stringify([...selectedSkills]));
  }

  let endpoint;
  if (mode === "single") {
    const description = document.querySelector("#job-description").value.trim();
    if (!description) return showError("Cole a descrição da vaga antes de analisar.");
    data.append("descricao_vaga", description);
    endpoint = "/analisar";
  } else {
    const jobs = parseBatch(document.querySelector("#batch-descriptions").value);
    if (!jobs.length) return showError("Adicione ao menos uma descrição de vaga.");
    data.append("vagas_json", JSON.stringify(jobs));
    endpoint = "/analisar-lote";
  }

  submitButton.disabled = true;
  submitButton.querySelector(".button-label").textContent = "Analisando seu perfil...";
  results.setAttribute("aria-busy", "true");
  exportButton.disabled = true;
  try {
    const response = await fetch(endpoint, { method: "POST", body: data });
    const body = await response.json();
    if (!response.ok) throw new Error(errorText(body.detail));
    displayResult(body, mode);
  } catch (error) {
    results.setAttribute("aria-busy", "false");
    showError(error.message || "Falha de conexão. Tente novamente.");
  } finally {
    submitButton.disabled = false;
    submitButton.querySelector(".button-label").textContent = mode === "batch"
      ? "Comparar vagas" : "Analisar compatibilidade";
  }
});

exportButton.addEventListener("click", () => {
  if (!markdownReport) return;
  const blob = new Blob([markdownReport], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "relatorio-skill-gap.md";
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
});

refreshMode();
loadSkills();
