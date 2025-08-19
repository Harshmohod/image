const fileInput = document.getElementById('file-input');
const dropzone = document.getElementById('dropzone');
const analyzeBtn = document.getElementById('analyze-btn');
const statusEl = document.getElementById('status');
const resultSection = document.getElementById('result');
const resultJson = document.getElementById('result-json');
const preview = document.getElementById('preview');

let selectedFile = null;

function resetUI() {
  statusEl.textContent = '';
  resultSection.classList.add('hidden');
  resultJson.textContent = '';
  preview.classList.add('hidden');
  preview.innerHTML = '';
}

function setStatus(text) {
  statusEl.textContent = text;
}

dropzone.addEventListener('click', () => fileInput.click());

dropzone.addEventListener('dragover', (e) => {
  e.preventDefault();
  dropzone.style.borderColor = '#6ca0ff';
});

dropzone.addEventListener('dragleave', () => {
  dropzone.style.borderColor = '';
});

dropzone.addEventListener('drop', (e) => {
  e.preventDefault();
  dropzone.style.borderColor = '';
  if (e.dataTransfer.files && e.dataTransfer.files.length) {
    selectedFile = e.dataTransfer.files[0];
    fileInput.files = e.dataTransfer.files;
    onFileChosen();
  }
});

fileInput.addEventListener('change', onFileChosen);

function onFileChosen() {
  resetUI();
  selectedFile = fileInput.files[0];
  analyzeBtn.disabled = !selectedFile;
  if (!selectedFile) return;

  const type = selectedFile.type || '';
  const url = URL.createObjectURL(selectedFile);
  preview.classList.remove('hidden');
  if (type.startsWith('image/')) {
    const img = document.createElement('img');
    img.className = 'preview-img';
    img.src = url;
    preview.appendChild(img);
  } else if (type.startsWith('video/')) {
    const video = document.createElement('video');
    video.className = 'preview-video';
    video.controls = true;
    video.src = url;
    preview.appendChild(video);
  } else {
    const p = document.createElement('p');
    p.textContent = 'Selected file is not recognized as image/video. The server will try to analyze it.';
    preview.appendChild(p);
  }
}

analyzeBtn.addEventListener('click', async () => {
  if (!selectedFile) return;
  setStatus('Analyzing...');
  analyzeBtn.disabled = true;
  try {
    const form = new FormData();
    form.append('file', selectedFile);
    const res = await fetch('/api/analyze', { method: 'POST', body: form });
    if (!res.ok) {
      const t = await res.text();
      throw new Error(t);
    }
    const data = await res.json();
    resultJson.textContent = JSON.stringify(data, null, 2);
    resultSection.classList.remove('hidden');
    setStatus('Done');
  } catch (err) {
    setStatus('Error: ' + (err.message || err));
  } finally {
    analyzeBtn.disabled = false;
  }
});


