const API_BASE = window.MUSICXML_HARMONIZER_API_BASE || "http://localhost:8000";

const fileInput = document.getElementById("file-input");
const fileName = document.getElementById("file-name");
const submitBtn = document.getElementById("submit-btn");
const statusEl = document.getElementById("status");
const resultSection = document.getElementById("result-section");
const detectedKeyEl = document.getElementById("detected-key");
const chordProgressionEl = document.getElementById("chord-progression");
const downloadBtn = document.getElementById("download-btn");
const osmdContainer = document.getElementById("osmd-container");

let osmd = null;
let lastResultBlobUrl = null;

fileInput.addEventListener("change", () => {
  const file = fileInput.files[0];
  fileName.textContent = file ? file.name : "MusicXML ファイルを選択...";
  submitBtn.disabled = !file;
  resultSection.hidden = true;
});

submitBtn.addEventListener("click", async () => {
  const file = fileInput.files[0];
  if (!file) return;

  setStatus("編曲を生成しています...", false);
  submitBtn.disabled = true;
  resultSection.hidden = true;

  try {
    const formData = new FormData();
    formData.append("file", file);

    const response = await fetch(`${API_BASE}/api/harmonize`, {
      method: "POST",
      body: formData,
    });

    if (!response.ok) {
      const body = await response.json().catch(() => ({}));
      throw new Error(body.detail || `サーバーエラー (${response.status})`);
    }

    const key = response.headers.get("X-Detected-Key") || "unknown";
    const chords = response.headers.get("X-Chord-Progression") || "";
    const xmlBlob = await response.blob();
    const xmlText = await xmlBlob.text();

    detectedKeyEl.textContent = key;
    chordProgressionEl.textContent = chords.split(",").join(" - ");

    if (lastResultBlobUrl) URL.revokeObjectURL(lastResultBlobUrl);
    lastResultBlobUrl = URL.createObjectURL(xmlBlob);
    downloadBtn.onclick = () => {
      const a = document.createElement("a");
      a.href = lastResultBlobUrl;
      a.download = "harmonized.musicxml";
      a.click();
    };

    await renderMusicXml(xmlText);

    resultSection.hidden = false;
    setStatus("", false);
  } catch (err) {
    setStatus(err.message || String(err), true);
  } finally {
    submitBtn.disabled = false;
  }
});

async function renderMusicXml(xmlText) {
  if (!osmd) {
    osmd = new opensheetmusicdisplay.OpenSheetMusicDisplay(osmdContainer, {
      autoResize: true,
      drawTitle: true,
    });
  }
  await osmd.load(xmlText);
  osmd.render();
}

function setStatus(message, isError) {
  statusEl.hidden = !message;
  statusEl.textContent = message;
  statusEl.classList.toggle("error", isError);
}
