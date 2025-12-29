"""UI routes - Serves the web interface"""
from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter()

@router.get("/", response_class=HTMLResponse)
async def index():
    return """
<!DOCTYPE html>
<html lang="pt-BR" class="h-full bg-gray-900">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Continuum Agent</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <script>
        tailwind.config = {
            theme: {
                extend: {
                    fontFamily: { sans: ['Inter', 'sans-serif'] },
                    colors: {
                        dark: { 800: '#1a1a2e', 900: '#0f0f1a' },
                        accent: { 400: '#4ade80', 500: '#22c55e', 600: '#16a34a' }
                    }
                }
            }
        }
    </script>
    <style>
        body { font-family: 'Inter', sans-serif; }
        .tab-active { border-color: #22c55e; color: #22c55e; }
        .upload-zone { border: 2px dashed #374151; }
        .upload-zone.dragover { border-color: #22c55e; background: rgba(34, 197, 94, 0.1); }
        .mode-active { background: #22c55e; color: #0f0f1a; }
    </style>
</head>
<body class="h-full bg-dark-900 text-gray-100">
    <div class="min-h-full">
        <!-- Header -->
        <nav class="bg-dark-800 border-b border-gray-700">
            <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                <div class="flex justify-between h-16">
                    <div class="flex items-center gap-3">
                        <div class="h-8 w-8 bg-accent-500 rounded-lg flex items-center justify-center text-dark-900 font-bold">A</div>
                        <h1 class="text-xl font-bold">Continuum <span class="text-gray-500 font-normal">Agent</span></h1>
                    </div>
                    <!-- Mode Toggle -->
                    <div class="flex items-center gap-2">
                        <button onclick="setMode('single')" id="btnSingle" class="mode-active px-4 py-1.5 rounded-lg text-sm font-medium transition-colors">Single</button>
                        <button onclick="setMode('batch')" id="btnBatch" class="px-4 py-1.5 rounded-lg text-sm font-medium bg-dark-900 hover:bg-gray-700 transition-colors">Batch</button>
                    </div>
                </div>
            </div>
        </nav>

        <main class="py-8">
            <div class="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
                
                <!-- ==================== SINGLE MODE ==================== -->
                <div id="singleMode">
                    <!-- Upload Section -->
                    <div id="uploadSection" class="bg-dark-800 rounded-xl p-6 mb-6">
                        <h2 class="text-lg font-medium mb-4">Upload EPUB</h2>
                        <div id="dropZone" class="upload-zone rounded-xl p-12 text-center cursor-pointer hover:border-gray-500 transition-colors">
                            <input type="file" id="fileInput" accept=".epub" class="hidden">
                            <div class="text-4xl mb-3">ðŸ“š</div>
                            <p class="text-gray-400">Arraste um EPUB ou clique para selecionar</p>
                        </div>
                    </div>

                    <!-- Book Info -->
                    <div id="bookSection" class="hidden">
                        <!-- Tabs -->
                        <div class="border-b border-gray-700 mb-6">
                            <nav class="flex gap-8">
                                <button onclick="showTab('general')" id="tabGeneral" class="tab-active pb-4 border-b-2 font-medium">Geral</button>
                                <button onclick="showTab('chapters')" id="tabChapters" class="pb-4 border-b-2 border-transparent text-gray-500 hover:text-gray-300">Capitulos</button>
                                <button onclick="showTab('tts')" id="tabTTS" class="pb-4 border-b-2 border-transparent text-gray-500 hover:text-gray-300">Audio/TTS</button>
                                <button onclick="showTab('x4')" id="tabX4" class="pb-4 border-b-2 border-transparent text-gray-500 hover:text-gray-300">X4 Preview</button>
                            </nav>
                        </div>

                        <!-- Tab: General -->
                        <div id="panelGeneral" class="bg-dark-800 rounded-xl p-6 mb-6">
                            <h3 class="text-lg font-medium mb-4">Metadata</h3>
                            <div class="grid grid-cols-2 gap-4">
                                <div>
                                    <label class="block text-sm text-gray-400 mb-1">Titulo</label>
                                    <input type="text" id="bookTitle" class="w-full bg-dark-900 border border-gray-700 rounded-lg px-4 py-2 focus:border-accent-500 focus:outline-none">
                                </div>
                                <div>
                                    <label class="block text-sm text-gray-400 mb-1">Autor</label>
                                    <input type="text" id="bookAuthor" class="w-full bg-dark-900 border border-gray-700 rounded-lg px-4 py-2 focus:border-accent-500 focus:outline-none">
                                </div>
                            </div>
                            <div class="mt-4 p-4 bg-dark-900 rounded-lg">
                                <div class="grid grid-cols-4 gap-4 text-center">
                                    <div><div id="statChapters" class="text-2xl font-bold text-accent-400">0</div><div class="text-xs text-gray-500">Capitulos</div></div>
                                    <div><div id="statPages" class="text-2xl font-bold text-accent-400">0</div><div class="text-xs text-gray-500">Paginas</div></div>
                                    <div><div id="statWords" class="text-2xl font-bold text-accent-400">0</div><div class="text-xs text-gray-500">Palavras</div></div>
                                    <div><div id="statAudio" class="text-2xl font-bold text-accent-400">0h</div><div class="text-xs text-gray-500">Audio Est.</div></div>
                                </div>
                            </div>
                        </div>

                        <!-- Tab: Chapters -->
                        <div id="panelChapters" class="hidden bg-dark-800 rounded-xl p-6 mb-6">
                            <div class="flex justify-between items-center mb-4">
                                <h3 class="text-lg font-medium">Capitulos</h3>
                                <div class="flex gap-2">
                                    <button onclick="selectAllChapters(true)" class="text-sm text-accent-400 hover:text-accent-300">Todos</button>
                                    <span class="text-gray-600">|</span>
                                    <button onclick="selectAllChapters(false)" class="text-sm text-gray-400 hover:text-gray-300">Limpar</button>
                                </div>
                            </div>
                            <div id="chapterList" class="space-y-2 max-h-96 overflow-y-auto"></div>
                        </div>

                        <!-- Tab: TTS -->
                        <div id="panelTTS" class="hidden bg-dark-800 rounded-xl p-6 mb-6">
                            <h3 class="text-lg font-medium mb-4">Configuracoes de Audio</h3>
                            <div class="space-y-4">
                                <div>
                                    <label class="flex items-center gap-3 cursor-pointer">
                                        <input type="checkbox" id="generateAudio" checked class="w-5 h-5 rounded bg-dark-900 border-gray-600 text-accent-500 focus:ring-accent-500">
                                        <span>Gerar audiobook</span>
                                    </label>
                                </div>
                                <div>
                                    <label class="block text-sm text-gray-400 mb-1">Voz</label>
                                    <div class="flex gap-2">
                                        <select id="ttsVoice" class="flex-1 bg-dark-900 border border-gray-700 rounded-lg px-4 py-2">
                                            <option value="">Carregando vozes...</option>
                                        </select>
                                        <button onclick="previewVoice()" id="btnPreview" class="px-4 py-2 bg-dark-900 border border-gray-700 rounded-lg hover:bg-gray-700 flex items-center gap-2">
                                            <span id="previewIcon">ðŸ”Š</span>
                                            <span>Preview</span>
                                        </button>
                                    </div>
                                    <audio id="voicePreviewAudio" class="hidden"></audio>
                                </div>
                                <div>
                                    <label class="flex items-center gap-3 cursor-pointer">
                                        <input type="checkbox" id="useGPU" checked class="w-5 h-5 rounded bg-dark-900 border-gray-600 text-accent-500">
                                        <span>Usar GPU (CUDA)</span>
                                    </label>
                                </div>
                            </div>
                        </div>

                        <!-- Tab: X4 Preview -->
                        <div id="panelX4" class="hidden bg-dark-800 rounded-xl p-6 mb-6">
                            <h3 class="text-lg font-medium mb-4">Preview X4</h3>
                            <div class="grid grid-cols-3 gap-6">
                                <div class="space-y-4">
                                    <div>
                                        <label class="block text-sm text-gray-400 mb-1">Profile</label>
                                        <select id="x4Profile" onchange="updateX4Preview()" class="w-full bg-dark-900 border border-gray-700 rounded-lg px-4 py-2">
                                            <option value="x4_fast">X4 (480x800) 1-bit</option>
                                            <option value="x4_quality">X4 (480x800) 2-bit</option>
                                        </select>
                                    </div>
                                    <div>
                                        <label class="block text-sm text-gray-400 mb-1">Fonte</label>
                                        <select id="x4Font" class="w-full bg-dark-900 border border-gray-700 rounded-lg px-4 py-2">
                                            <option value="serif">Serif</option>
                                            <option value="sans-serif">Sans-Serif</option>
                                            <option value="monospace">Monospace</option>
                                        </select>
                                    </div>
                                    <div>
                                        <label class="block text-sm text-gray-400 mb-1">Tamanho</label>
                                        <select id="x4FontSize" class="w-full bg-dark-900 border border-gray-700 rounded-lg px-4 py-2">
                                            <option value="18">18px</option>
                                            <option value="20" selected>20px</option>
                                            <option value="22">22px</option>
                                            <option value="24">24px</option>
                                        </select>
                                    </div>
                                </div>
                                <div class="col-span-2">
                                    <div class="bg-white rounded-lg p-2 inline-block">
                                        <img id="x4PreviewImg" src="" alt="X4 Preview" class="max-h-80">
                                    </div>
                                    <div class="flex items-center gap-4 mt-4">
                                        <button onclick="prevPage()" class="px-4 py-2 bg-dark-900 rounded-lg hover:bg-gray-700">â†</button>
                                        <span id="pageIndicator">Pagina 1 / 1</span>
                                        <button onclick="nextPage()" class="px-4 py-2 bg-dark-900 rounded-lg hover:bg-gray-700">â†’</button>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <!-- Process Button -->
                        <div class="flex gap-4">
                            <button onclick="startProcessing()" id="btnProcess" class="flex-1 bg-accent-500 hover:bg-accent-600 text-dark-900 font-medium py-3 px-6 rounded-lg transition-colors">
                                Processar
                            </button>
                        </div>

                        <!-- Progress -->
                        <div id="progressSection" class="hidden mt-6 bg-dark-800 rounded-xl p-6">
                            <div class="flex justify-between mb-2">
                                <span id="progressMessage">Processando...</span>
                                <span id="progressPercent">0%</span>
                            </div>
                            <div class="w-full bg-dark-900 rounded-full h-2">
                                <div id="progressBar" class="bg-accent-500 h-2 rounded-full transition-all" style="width: 0%"></div>
                            </div>
                        </div>

                        <!-- Result -->
                        <div id="resultSection" class="hidden mt-6 bg-dark-800 rounded-xl p-6">
                            <h3 class="text-lg font-medium text-accent-400 mb-4">Concluido!</h3>
                            <div class="flex gap-4">
                                <button onclick="downloadResult()" class="flex-1 bg-dark-900 hover:bg-gray-700 py-3 px-6 rounded-lg border border-gray-700">Baixar ZIP</button>
                                <button onclick="sendToServer()" class="flex-1 bg-accent-500 hover:bg-accent-600 text-dark-900 font-medium py-3 px-6 rounded-lg">Enviar pro Server</button>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- ==================== BATCH MODE ==================== -->
                <div id="batchMode" class="hidden">
                    <!-- Batch Upload -->
                    <div class="bg-dark-800 rounded-xl p-6 mb-6">
                        <h2 class="text-lg font-medium mb-4">Batch Upload</h2>
                        <div id="batchDropZone" class="upload-zone rounded-xl p-12 text-center cursor-pointer hover:border-gray-500 transition-colors">
                            <input type="file" id="batchFileInput" accept=".epub" multiple class="hidden">
                            <div class="text-4xl mb-3">ðŸ“šðŸ“šðŸ“š</div>
                            <p class="text-gray-400">Arraste multiplos EPUBs ou clique para selecionar</p>
                        </div>
                    </div>

                    <!-- Batch List -->
                    <div id="batchListSection" class="hidden bg-dark-800 rounded-xl p-6 mb-6">
                        <div class="flex justify-between items-center mb-4">
                            <h3 class="text-lg font-medium">Livros para processar</h3>
                            <span id="batchCount" class="text-gray-400">0 livros</span>
                        </div>
                        <div id="batchList" class="space-y-2 max-h-64 overflow-y-auto mb-4"></div>
                        
                        <div class="border-t border-gray-700 pt-4 mt-4">
                            <h4 class="font-medium mb-3">Configuracoes para todos</h4>
                            <div class="grid grid-cols-2 gap-4">
                                <div>
                                    <label class="flex items-center gap-3 cursor-pointer">
                                        <input type="checkbox" id="batchGenerateAudio" checked class="w-5 h-5 rounded bg-dark-900 border-gray-600 text-accent-500">
                                        <span>Gerar audio</span>
                                    </label>
                                </div>
                                <div>
                                    <label class="block text-sm text-gray-400 mb-1">Voz</label>
                                    <select id="batchVoice" class="w-full bg-dark-900 border border-gray-700 rounded-lg px-4 py-2">
                                        <option value="">Carregando...</option>
                                    </select>
                                </div>
                            </div>
                        </div>
                        
                        <button onclick="startBatchProcessing()" id="btnBatchProcess" class="w-full mt-4 bg-accent-500 hover:bg-accent-600 text-dark-900 font-medium py-3 px-6 rounded-lg">
                            Processar Todos
                        </button>
                    </div>

                    <!-- Batch Progress -->
                    <div id="batchProgressSection" class="hidden bg-dark-800 rounded-xl p-6 mb-6">
                        <div class="flex justify-between mb-2">
                            <span id="batchProgressMessage">Processando...</span>
                            <span id="batchProgressCount">0 / 0</span>
                        </div>
                        <div class="w-full bg-dark-900 rounded-full h-2 mb-4">
                            <div id="batchProgressBar" class="bg-accent-500 h-2 rounded-full transition-all" style="width: 0%"></div>
                        </div>
                        <div id="batchResults" class="space-y-2 max-h-48 overflow-y-auto"></div>
                    </div>

                    <!-- Batch Complete -->
                    <div id="batchCompleteSection" class="hidden bg-dark-800 rounded-xl p-6">
                        <h3 class="text-lg font-medium text-accent-400 mb-4">Batch Concluido!</h3>
                        <div class="flex gap-4">
                            <button onclick="downloadBatch()" class="flex-1 bg-dark-900 hover:bg-gray-700 py-3 px-6 rounded-lg border border-gray-700">Baixar Todos (ZIP)</button>
                            <button onclick="sendBatchToServer()" class="flex-1 bg-accent-500 hover:bg-accent-600 text-dark-900 font-medium py-3 px-6 rounded-lg">Enviar Todos pro Server</button>
                        </div>
                    </div>
                </div>

            </div>
        </main>
    </div>

    <script>
        // State
        let currentMode = 'single';
        let bookId = null;
        let bookData = null;
        let currentPage = 0;
        let totalPages = 0;
        let currentJobId = null;
        let batchBooks = [];
        let currentBatchId = null;
        let availableVoices = [];

        // ==================== MODE SWITCHING ====================
        function setMode(mode) {
            currentMode = mode;
            document.getElementById('singleMode').classList.toggle('hidden', mode !== 'single');
            document.getElementById('batchMode').classList.toggle('hidden', mode !== 'batch');
            document.getElementById('btnSingle').classList.toggle('mode-active', mode === 'single');
            document.getElementById('btnBatch').classList.toggle('mode-active', mode === 'batch');
            document.getElementById('btnSingle').classList.toggle('bg-dark-900', mode !== 'single');
            document.getElementById('btnBatch').classList.toggle('bg-dark-900', mode !== 'batch');
        }

        // ==================== VOICE MANAGEMENT ====================
        async function loadVoices() {
            try {
                const response = await fetch('/api/voices');
                const data = await response.json();
                availableVoices = data.voices;
                
                const voiceSelect = document.getElementById('ttsVoice');
                const batchVoiceSelect = document.getElementById('batchVoice');
                
                const options = availableVoices.map(v => 
                    `<option value="${v.id}">${v.name} (${v.language})</option>`
                ).join('');
                
                voiceSelect.innerHTML = options || '<option value="">Nenhuma voz encontrada</option>';
                batchVoiceSelect.innerHTML = options || '<option value="">Nenhuma voz</option>';
            } catch (err) {
                console.error('Failed to load voices:', err);
            }
        }

        async function previewVoice() {
            const voiceId = document.getElementById('ttsVoice').value;
            if (!voiceId) return;
            
            const btn = document.getElementById('btnPreview');
            const icon = document.getElementById('previewIcon');
            const audio = document.getElementById('voicePreviewAudio');
            
            btn.disabled = true;
            icon.textContent = 'â³';
            
            try {
                const response = await fetch(`/api/voices/${voiceId}/preview`);
                if (response.ok) {
                    const blob = await response.blob();
                    audio.src = URL.createObjectURL(blob);
                    audio.play();
                    icon.textContent = 'ðŸ”Š';
                } else {
                    throw new Error('Preview failed');
                }
            } catch (err) {
                alert('Erro ao gerar preview: ' + err.message);
                icon.textContent = 'ðŸ”Š';
            } finally {
                btn.disabled = false;
            }
        }

        // ==================== SINGLE MODE ====================
        function showTab(tab) {
            ['General', 'Chapters', 'TTS', 'X4'].forEach(t => {
                document.getElementById('panel' + t).classList.add('hidden');
                document.getElementById('tab' + t).classList.remove('tab-active');
                document.getElementById('tab' + t).classList.add('text-gray-500', 'border-transparent');
            });
            const panelName = 'panel' + tab.charAt(0).toUpperCase() + tab.slice(1);
            const tabName = 'tab' + tab.charAt(0).toUpperCase() + tab.slice(1);
            document.getElementById(panelName).classList.remove('hidden');
            document.getElementById(tabName).classList.add('tab-active');
            document.getElementById(tabName).classList.remove('text-gray-500', 'border-transparent');
            if (tab === 'x4' && bookId) updateX4Preview();
        }

        // File upload - Single
        const dropZone = document.getElementById('dropZone');
        const fileInput = document.getElementById('fileInput');
        dropZone.addEventListener('click', () => fileInput.click());
        dropZone.addEventListener('dragover', (e) => { e.preventDefault(); dropZone.classList.add('dragover'); });
        dropZone.addEventListener('dragleave', () => dropZone.classList.remove('dragover'));
        dropZone.addEventListener('drop', (e) => { e.preventDefault(); dropZone.classList.remove('dragover'); if (e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]); });
        fileInput.addEventListener('change', (e) => { if (e.target.files[0]) handleFile(e.target.files[0]); });

        async function handleFile(file) {
            if (!file.name.endsWith('.epub')) { alert('Selecione um EPUB'); return; }
            dropZone.innerHTML = '<div class="text-accent-400">Processando...</div>';
            const formData = new FormData();
            formData.append('file', file);
            try {
                const response = await fetch('/api/upload', { method: 'POST', body: formData });
                const data = await response.json();
                if (response.ok) { bookId = data.book_id; bookData = data.structure; showBookInfo(); }
                else throw new Error(data.detail);
            } catch (err) {
                alert('Erro: ' + err.message);
                dropZone.innerHTML = '<div class="text-4xl mb-3">ðŸ“š</div><p class="text-gray-400">Arraste um EPUB</p>';
            }
        }

        function showBookInfo() {
            document.getElementById('uploadSection').classList.add('hidden');
            document.getElementById('bookSection').classList.remove('hidden');
            document.getElementById('bookTitle').value = bookData.title;
            document.getElementById('bookAuthor').value = bookData.author;
            document.getElementById('statChapters').textContent = bookData.chapters.length;
            document.getElementById('statPages').textContent = Math.ceil(bookData.total_paragraphs / 5);
            document.getElementById('statWords').textContent = bookData.total_words.toLocaleString();
            document.getElementById('statAudio').textContent = bookData.estimated_audio_minutes + 'min';
            totalPages = Math.ceil(bookData.total_paragraphs / 5);
            document.getElementById('chapterList').innerHTML = bookData.chapters.map((ch, idx) => `
                <label class="flex items-center gap-3 p-3 bg-dark-900 rounded-lg cursor-pointer hover:bg-gray-800">
                    <input type="checkbox" ${ch.include_in_audio ? 'checked' : ''} data-chapter="${idx}" class="chapter-checkbox w-5 h-5 rounded">
                    <div class="flex-1">
                        <div class="font-medium">${ch.name.replace(/_/g, ' ')}</div>
                        <div class="text-sm text-gray-500">${ch.paragraphs.length} par. | ${ch.word_count} palavras</div>
                    </div>
                </label>
            `).join('');
        }

        function selectAllChapters(select) { document.querySelectorAll('.chapter-checkbox').forEach(cb => cb.checked = select); }
        function updateX4Preview() {
            if (!bookId) return;
            const profile = document.getElementById('x4Profile').value;
            document.getElementById('x4PreviewImg').src = `/api/x4-preview/${bookId}/${currentPage}?profile=${profile}&t=${Date.now()}`;
            document.getElementById('pageIndicator').textContent = `Pagina ${currentPage + 1} / ${totalPages}`;
        }
        function prevPage() { if (currentPage > 0) { currentPage--; updateX4Preview(); } }
        function nextPage() { if (currentPage < totalPages - 1) { currentPage++; updateX4Preview(); } }

        async function startProcessing() {
            const included = [];
            document.querySelectorAll('.chapter-checkbox:checked').forEach(cb => included.push(parseInt(cb.dataset.chapter)));
            const config = {
                book_id: bookId,
                generate_web: true,
                generate_audio: document.getElementById('generateAudio').checked,
                tts: { voice: document.getElementById('ttsVoice').value, use_gpu: document.getElementById('useGPU').checked },
                included_chapters: included
            };
            document.getElementById('btnProcess').disabled = true;
            document.getElementById('progressSection').classList.remove('hidden');
            document.getElementById('resultSection').classList.add('hidden');
            try {
                const response = await fetch('/api/process', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(config) });
                const data = await response.json();
                currentJobId = data.job_id;
                pollStatus();
            } catch (err) { alert('Erro: ' + err.message); document.getElementById('btnProcess').disabled = false; }
        }

        async function pollStatus() {
            try {
                const response = await fetch(`/api/status/${currentJobId}`);
                const job = await response.json();
                document.getElementById('progressMessage').textContent = job.message || job.status;
                document.getElementById('progressPercent').textContent = Math.round(job.progress * 100) + '%';
                document.getElementById('progressBar').style.width = (job.progress * 100) + '%';
                if (job.status === 'completed') {
                    document.getElementById('resultSection').classList.remove('hidden');
                    document.getElementById('btnProcess').disabled = false;
                } else if (job.status === 'failed') {
                    alert('Erro: ' + job.error);
                    document.getElementById('btnProcess').disabled = false;
                } else { setTimeout(pollStatus, 1000); }
            } catch (err) { setTimeout(pollStatus, 2000); }
        }

        function downloadResult() { window.location.href = `/api/download/${currentJobId}`; }
        async function sendToServer() {
            try {
                const response = await fetch(`/api/send-to-server/${currentJobId}`, { method: 'POST' });
                const data = await response.json();
                if (data.success) alert('Enviado!'); else throw new Error(data.message);
            } catch (err) { alert('Erro: ' + err.message); }
        }

        // ==================== BATCH MODE ====================
        const batchDropZone = document.getElementById('batchDropZone');
        const batchFileInput = document.getElementById('batchFileInput');
        batchDropZone.addEventListener('click', () => batchFileInput.click());
        batchDropZone.addEventListener('dragover', (e) => { e.preventDefault(); batchDropZone.classList.add('dragover'); });
        batchDropZone.addEventListener('dragleave', () => batchDropZone.classList.remove('dragover'));
        batchDropZone.addEventListener('drop', (e) => { e.preventDefault(); batchDropZone.classList.remove('dragover'); handleBatchFiles(e.dataTransfer.files); });
        batchFileInput.addEventListener('change', (e) => handleBatchFiles(e.target.files));

        async function handleBatchFiles(files) {
            const epubs = Array.from(files).filter(f => f.name.endsWith('.epub'));
            if (!epubs.length) { alert('Selecione arquivos EPUB'); return; }
            
            batchDropZone.innerHTML = '<div class="text-accent-400">Processando ' + epubs.length + ' arquivos...</div>';
            
            const formData = new FormData();
            epubs.forEach(f => formData.append('files', f));
            
            try {
                const response = await fetch('/api/batch/upload', { method: 'POST', body: formData });
                const data = await response.json();
                batchBooks = data.uploaded.filter(b => !b.error);
                showBatchList();
            } catch (err) {
                alert('Erro: ' + err.message);
                batchDropZone.innerHTML = '<div class="text-4xl mb-3">ðŸ“šðŸ“šðŸ“š</div><p class="text-gray-400">Arraste multiplos EPUBs</p>';
            }
        }

        function showBatchList() {
            document.getElementById('batchListSection').classList.remove('hidden');
            document.getElementById('batchCount').textContent = batchBooks.length + ' livros';
            document.getElementById('batchList').innerHTML = batchBooks.map(b => `
                <div class="flex items-center gap-3 p-3 bg-dark-900 rounded-lg">
                    <div class="flex-1">
                        <div class="font-medium">${b.title}</div>
                        <div class="text-sm text-gray-500">${b.author} | ${b.chapters} cap. | ${b.words} palavras</div>
                    </div>
                    <span class="text-xs text-gray-500">${b.book_id.slice(0,8)}</span>
                </div>
            `).join('');
        }

        async function startBatchProcessing() {
            const bookIds = batchBooks.map(b => b.book_id);
            const generateAudio = document.getElementById('batchGenerateAudio').checked;
            const voiceId = document.getElementById('batchVoice').value;
            
            document.getElementById('btnBatchProcess').disabled = true;
            document.getElementById('batchProgressSection').classList.remove('hidden');
            document.getElementById('batchCompleteSection').classList.add('hidden');
            
            try {
                const response = await fetch(`/api/batch/process?generate_audio=${generateAudio}&voice_id=${voiceId}&use_gpu=true`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(bookIds)
                });
                const data = await response.json();
                currentBatchId = data.batch_id;
                pollBatchStatus();
            } catch (err) {
                alert('Erro: ' + err.message);
                document.getElementById('btnBatchProcess').disabled = false;
            }
        }

        async function pollBatchStatus() {
            try {
                const response = await fetch(`/api/batch/status/${currentBatchId}`);
                const batch = await response.json();
                const total = batch.total;
                const done = batch.completed + batch.failed;
                document.getElementById('batchProgressMessage').textContent = batch.current_book || 'Processando...';
                document.getElementById('batchProgressCount').textContent = `${done} / ${total}`;
                document.getElementById('batchProgressBar').style.width = ((done / total) * 100) + '%';
                
                document.getElementById('batchResults').innerHTML = batch.results.map(r => `
                    <div class="flex items-center gap-2 text-sm">
                        <span class="${r.error ? 'text-red-400' : 'text-accent-400'}">${r.error ? 'âœ—' : 'âœ“'}</span>
                        <span>${r.book_id.slice(0,8)}</span>
                        <span class="text-gray-500">${r.error || 'OK'}</span>
                    </div>
                `).join('');
                
                if (batch.status === 'completed') {
                    document.getElementById('batchCompleteSection').classList.remove('hidden');
                    document.getElementById('btnBatchProcess').disabled = false;
                } else {
                    setTimeout(pollBatchStatus, 2000);
                }
            } catch (err) { setTimeout(pollBatchStatus, 3000); }
        }

        function downloadBatch() { window.location.href = `/api/batch/download/${currentBatchId}`; }
        async function sendBatchToServer() {
            // TODO: Implement send all to server
            alert('Funcionalidade em desenvolvimento');
        }

        // ==================== INIT ====================
        loadVoices();
    </script>
</body>
</html>
"""
