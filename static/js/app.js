/**
 * JARVIS AI 2.0 â€” FRONTEND CONTROLLER & HUD VISUALIZER
 */

document.addEventListener('DOMContentLoaded', () => {
    // --- State Management ---
    let initialTrackData = null;
    let initialMusicHistory = [];
    let initialMusicQueue = [];
    try {
        initialTrackData = JSON.parse(localStorage.getItem('jarvis_current_track_data') || 'null');
        initialMusicHistory = JSON.parse(localStorage.getItem('jarvis_music_history') || '[]');
        initialMusicQueue = JSON.parse(localStorage.getItem('jarvis_music_queue') || '[]');
    } catch (e) {
        console.warn('LocalStorage music parsing error:', e);
    }

    const state = {
        isListening: false,
        isSpeaking: false,
        voiceEnabled: localStorage.getItem('jarvis_voice_enabled') !== 'false',
        currentTrackIndex: 0,
        songsList: [],
        isPlayingAudio: false,
        currentMode: 'IDLE', // 'IDLE', 'LISTENING', 'PROCESSING', 'SPEAKING'
        musicAutoplay: localStorage.getItem('jarvis_music_autoplay') !== 'false',
        currentTrackData: initialTrackData,
        musicHistory: initialMusicHistory,
        musicQueue: initialMusicQueue
    };

    let pendingSeekTime = null;

    // --- Offline Service Worker Registration ---
    if ('serviceWorker' in navigator) {
        window.addEventListener('load', () => {
            navigator.serviceWorker.register('/sw.js', { scope: '/' })
                .then(reg => console.log('[JARVIS HUD] Offline Service Worker registered:', reg.scope))
                .catch(err => console.warn('[JARVIS HUD] Service Worker registration note:', err));
        });
    }

    // --- DOM Elements ---
    const hudTime = document.getElementById('hud-time');
    const hudDate = document.getElementById('hud-date');
    const statusDot = document.getElementById('status-dot');
    const statusText = document.getElementById('status-text');
    const neuralState = document.getElementById('neural-state');

    // --- Live Network Online / Offline Detection ---
    function updateNetworkStatus(isOnline) {
        if (!isOnline) {
            if (statusDot) {
                statusDot.style.backgroundColor = '#ffaa00';
                statusDot.style.boxShadow = '0 0 10px #ffaa00';
            }
            if (statusText) {
                statusText.textContent = 'OFFLINE PROTOCOL â€¢ LOCAL CORE';
                statusText.style.color = '#ffaa00';
            }
        } else {
            if (statusDot) {
                statusDot.style.backgroundColor = 'var(--neon-green)';
                statusDot.style.boxShadow = '0 0 8px var(--neon-green)';
            }
            if (statusText) {
                statusText.textContent = 'ONLINE â€¢ HYBRID NEURAL';
                statusText.style.color = 'var(--neon-green)';
            }
        }
    }

    window.addEventListener('online', () => {
        updateNetworkStatus(true);
        appendMessage('JARVIS', 'Internet connectivity restored. Hybrid Neural Cloud Engine online.');
    });

    window.addEventListener('offline', () => {
        updateNetworkStatus(false);
        appendMessage('JARVIS', 'Internet disconnected. Autonomous Offline Protocol engaged: Local Core, Offline Audio Vault, App Launchers, and Math Engine active.');
    });

    updateNetworkStatus(navigator.onLine);

    // Telemetry
    const cpuVal = document.getElementById('cpu-val');
    const cpuBar = document.getElementById('cpu-bar');
    const cpuCores = document.getElementById('cpu-cores');
    const ramVal = document.getElementById('ram-val');
    const ramBar = document.getElementById('ram-bar');
    const ramDetails = document.getElementById('ram-details');
    const diskVal = document.getElementById('disk-val');
    const diskBar = document.getElementById('disk-bar');
    const diskDetails = document.getElementById('disk-details');
    const batteryVal = document.getElementById('battery-val');
    const batteryBar = document.getElementById('battery-bar');
    const uptimeText = document.getElementById('uptime-text');

    // Controls & Inputs
    const micBtn = document.getElementById('mic-trigger-btn');
    const micIcon = document.getElementById('mic-icon');
    const micStateLabel = document.getElementById('mic-state-label');
    const commandForm = document.getElementById('command-form');
    const commandInput = document.getElementById('command-input');
    const chatFeed = document.getElementById('chat-feed');
    const clearFeedBtn = document.getElementById('clear-feed-btn');
    const voiceToggleBtn = document.getElementById('voice-toggle-btn');
    const voiceIcon = document.getElementById('voice-icon');
    const voiceStatusLabel = document.getElementById('voice-status-label');

    // Music Player Cyber Deck
    const songsDropdown = document.getElementById('songs-dropdown');
    const playPauseBtn = document.getElementById('play-pause-btn');
    const playIcon = document.getElementById('play-icon');
    const prevTrackBtn = document.getElementById('prev-track-btn');
    const nextTrackBtn = document.getElementById('next-track-btn');
    const rewind10Btn = document.getElementById('rewind-10-btn');
    const forward10Btn = document.getElementById('forward-10-btn');
    const currentTrackName = document.getElementById('current-track-name');
    const currentTrackSource = document.getElementById('current-track-source');
    const currentTrackBadge = document.getElementById('current-track-badge');
    const musicDisc = document.getElementById('music-disc');
    const browserAudioPlayer = document.getElementById('browser-audio-player');
    const musicSeekBar = document.getElementById('music-seek-bar');
    const trackCurrentTime = document.getElementById('track-current-time');
    const trackTotalDuration = document.getElementById('track-total-duration');
    const musicSearchInput = document.getElementById('music-search-input');
    const musicSearchBtn = document.getElementById('music-search-btn');
    const musicMuteBtn = document.getElementById('music-mute-btn');
    const volumeIcon = document.getElementById('volume-icon');
    const musicVolumeSlider = document.getElementById('music-volume-slider');
    const musicVolumeBox = document.getElementById('music-volume-box');
    const musicVolumeBtn = document.getElementById('music-volume-btn');
    const volumePopover = document.getElementById('volume-popover');
    const volumePctDisplay = document.getElementById('volume-pct-display');
    const popoverVolumeIcon = document.getElementById('popover-volume-icon');
    const musicAutoplayBtn = document.getElementById('music-autoplay-btn');
    const musicTasteBtn = document.getElementById('music-taste-btn');

    // Modals
    const emailModal = document.getElementById('email-modal');
    const quickEmailBtn = document.getElementById('quick-email-btn');
    const emailCloseBtn = document.getElementById('email-close-btn');
    const emailCancelBtn = document.getElementById('email-cancel-btn');
    const emailForm = document.getElementById('email-form');
    const helpModal = document.getElementById('help-modal');
    const helpModalBtn = document.getElementById('help-modal-btn');
    const helpCloseBtn = document.getElementById('help-close-btn');
    const musicTasteModal = document.getElementById('music-taste-modal');
    const tasteModalCloseBtn = document.getElementById('taste-modal-close-btn');
    const tasteTotalListened = document.getElementById('taste-total-listened');
    const tasteTopArtists = document.getElementById('taste-top-artists');
    const tasteTopGenres = document.getElementById('taste-top-genres');
    const tasteMixContainer = document.getElementById('taste-mix-container');
    const tasteHistoryContainer = document.getElementById('taste-history-container');

    // Canvases
    const arcCanvas = document.getElementById('arc-reactor-canvas');
    const arcCtx = arcCanvas ? arcCanvas.getContext('2d') : null;
    const waveCanvas = document.getElementById('audio-wave-canvas');
    const waveCtx = waveCanvas ? waveCanvas.getContext('2d') : null;

    // --- 1. HUD Arc Reactor & Audio Waveform Visualizers ---
    let arcAngle = 0;
    let waveStep = 0;

    function renderArcReactor() {
        if (!arcCtx) return;
        const w = arcCanvas.width;
        const h = arcCanvas.height;
        const cx = w / 2;
        const cy = h / 2;

        arcCtx.clearRect(0, 0, w, h);

        arcAngle += state.isListening ? 0.04 : (state.isSpeaking ? 0.03 : 0.015);

        // Outer Arc Segments
        const numArcs = 8;
        const radius = 130;
        arcCtx.save();
        arcCtx.translate(cx, cy);
        arcCtx.rotate(arcAngle);

        for (let i = 0; i < numArcs; i++) {
            const angleStart = (i * 2 * Math.PI) / numArcs;
            const angleEnd = angleStart + (Math.PI / numArcs) * 0.75;
            arcCtx.beginPath();
            arcCtx.arc(0, 0, radius, angleStart, angleEnd);
            arcCtx.strokeStyle = state.isListening ? 'rgba(255, 51, 102, 0.7)' : 'rgba(0, 240, 255, 0.6)';
            arcCtx.lineWidth = 4;
            arcCtx.stroke();
        }
        arcCtx.restore();

        // Inner Counter-Rotating Ring
        arcCtx.save();
        arcCtx.translate(cx, cy);
        arcCtx.rotate(-arcAngle * 1.5);
        for (let i = 0; i < 4; i++) {
            const angleStart = (i * Math.PI) / 2;
            const angleEnd = angleStart + Math.PI / 4;
            arcCtx.beginPath();
            arcCtx.arc(0, 0, 95, angleStart, angleEnd);
            arcCtx.strokeStyle = state.isListening ? 'rgba(255, 170, 0, 0.8)' : 'rgba(0, 136, 255, 0.7)';
            arcCtx.lineWidth = 3;
            arcCtx.stroke();
        }
        arcCtx.restore();

        // Pulsing Core Glow
        const pulse = Math.sin(Date.now() * 0.005) * 6;
        const grad = arcCtx.createRadialGradient(cx, cy, 10, cx, cy, 70 + pulse);
        if (state.isListening) {
            grad.addColorStop(0, 'rgba(255, 51, 102, 0.6)');
            grad.addColorStop(1, 'rgba(255, 51, 102, 0)');
        } else {
            grad.addColorStop(0, 'rgba(0, 240, 255, 0.5)');
            grad.addColorStop(1, 'rgba(0, 240, 255, 0)');
        }
        arcCtx.beginPath();
        arcCtx.arc(cx, cy, 70 + pulse, 0, 2 * Math.PI);
        arcCtx.fillStyle = grad;
        arcCtx.fill();

        requestAnimationFrame(renderArcReactor);
    }

    function renderAudioWave() {
        if (!waveCtx) return;
        const w = waveCanvas.width;
        const h = waveCanvas.height;
        waveCtx.clearRect(0, 0, w, h);

        waveStep += 0.08;
        const bars = 36;
        const barWidth = w / bars;

        for (let i = 0; i < bars; i++) {
            let heightMultiplier = 0.2;
            if (state.isListening) {
                heightMultiplier = 0.8 + Math.sin(waveStep + i * 0.5) * 0.4;
            } else if (state.isSpeaking || state.isPlayingAudio) {
                heightMultiplier = 0.6 + Math.sin(waveStep * 1.5 + i * 0.8) * 0.35;
            } else {
                heightMultiplier = 0.15 + Math.sin(waveStep * 0.3 + i * 0.2) * 0.08;
            }

            const barH = Math.max(3, heightMultiplier * (h - 8));
            const x = i * barWidth;
            const y = (h - barH) / 2;

            const grad = waveCtx.createLinearGradient(0, y, 0, y + barH);
            if (state.isListening) {
                grad.addColorStop(0, '#ff3366');
                grad.addColorStop(1, '#ffaa00');
            } else {
                grad.addColorStop(0, '#00f0ff');
                grad.addColorStop(1, '#0088ff');
            }

            waveCtx.fillStyle = grad;
            waveCtx.fillRect(x + 2, y, barWidth - 4, barH);
        }

        requestAnimationFrame(renderAudioWave);
    }

    renderArcReactor();
    renderAudioWave();

    // --- 2. Real-time Telemetry & Time ---
    function updateClock() {
        const now = new Date();
        if (hudTime) {
            hudTime.textContent = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
        }
        if (hudDate) {
            hudDate.textContent = now.toLocaleDateString([], { weekday: 'short', month: 'short', day: 'numeric', year: 'numeric' }).toUpperCase();
        }
    }
    setInterval(updateClock, 1000);
    updateClock();

    async function fetchTelemetry() {
        try {
            const res = await fetch('/api/system-stats');
            if (!res.ok) return;
            const data = await res.json();

            if (cpuVal) cpuVal.textContent = `${data.cpu_percent}%`;
            if (cpuBar) cpuBar.style.width = `${Math.min(100, data.cpu_percent)}%`;
            if (cpuCores) cpuCores.textContent = `CORES: ${data.cpu_cores || 'N/A'}`;

            if (ramVal) ramVal.textContent = `${data.ram_percent}%`;
            if (ramBar) ramBar.style.width = `${data.ram_percent}%`;
            if (ramDetails) ramDetails.textContent = `${data.ram_used_gb} / ${data.ram_total_gb} GB`;

            if (diskVal) diskVal.textContent = `${data.disk_percent}%`;
            if (diskBar) diskBar.style.width = `${data.disk_percent}%`;
            if (diskDetails) diskDetails.textContent = `FREE: ${data.disk_free_gb} GB`;

            if (batteryVal) batteryVal.textContent = `${data.battery_percent}%`;
            if (batteryBar) batteryBar.style.width = `${data.battery_percent}%`;
            if (uptimeText) uptimeText.textContent = `UPTIME: ${data.uptime}`;

        } catch (err) {
            console.warn('Telemetry fetch error:', err);
        }
    }
    setInterval(fetchTelemetry, 3000);
    fetchTelemetry();

    // Neural Knowledge Memory Telemetry
    const learnedCountBadge = document.getElementById('learned-count-badge');
    const userTaughtCount = document.getElementById('user-taught-count');
    const autoScrapedCount = document.getElementById('auto-scraped-count');
    const memoryHitsCount = document.getElementById('memory-hits-count');

    async function fetchMemoryStats() {
        try {
            const res = await fetch('/api/memory/stats');
            if (!res.ok) return;
            const data = await res.json();
            if (data.success && data.stats) {
                const s = data.stats;
                if (learnedCountBadge) learnedCountBadge.textContent = `${s.total_learned} TOPICS`;
                if (userTaughtCount) userTaughtCount.textContent = s.user_taught || 0;
                if (autoScrapedCount) autoScrapedCount.textContent = s.auto_scraped || 0;
                if (memoryHitsCount) memoryHitsCount.textContent = s.hits || 0;
            }
        } catch (err) {
            console.warn('Memory stats fetch error:', err);
        }
    }
    setInterval(fetchMemoryStats, 5000);
    fetchMemoryStats();

    // --- 3. Chat Feed & Command Processor ---
    const stopSpeakingBtn = document.getElementById('stop-speaking-btn');

    let currentSpeechAudio = null;
    let speechPauseTimer = null;
    let speechAbortController = null;
    let activeSpeechSessionId = 0;
    let createdSpeechBlobUrls = [];

    function stopSpeaking() {
        activeSpeechSessionId++;
        if (speechPauseTimer) {
            clearTimeout(speechPauseTimer);
            speechPauseTimer = null;
        }
        if (speechAbortController) {
            try { speechAbortController.abort(); } catch (e) { }
            speechAbortController = null;
        }
        if (currentSpeechAudio) {
            try {
                currentSpeechAudio.pause();
                currentSpeechAudio.currentTime = 0;
            } catch (e) { }
            currentSpeechAudio = null;
        }
        if (createdSpeechBlobUrls && createdSpeechBlobUrls.length > 0) {
            createdSpeechBlobUrls.forEach(url => {
                try { URL.revokeObjectURL(url); } catch (e) { }
            });
            createdSpeechBlobUrls = [];
        }
        if ('speechSynthesis' in window) {
            window.speechSynthesis.cancel();
        }
        state.isSpeaking = false;
        if (stopSpeakingBtn) stopSpeakingBtn.style.display = 'none';
        setSystemState('IDLE', 'JARVIS NEURAL CORE â€¢ READY');
    }

    if (stopSpeakingBtn) {
        stopSpeakingBtn.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            stopSpeaking();
        });
    }

    window.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && state.isSpeaking) {
            stopSpeaking();
        }
    });

    function setSystemState(mode, text) {
        state.currentMode = mode;
        if (neuralState) neuralState.textContent = text || `JARVIS NEURAL CORE â€¢ ${mode}`;
        if (statusText) statusText.textContent = mode === 'IDLE' ? 'SYSTEM ONLINE' : mode;

        if (mode === 'LISTENING') {
            if (stopSpeakingBtn) stopSpeakingBtn.style.display = 'none';
            micBtn.classList.remove('speaking');
            micBtn.classList.add('listening');
            if (micIcon) micIcon.className = 'fa-solid fa-microphone';
            micStateLabel.textContent = 'LISTENING...';
            statusDot.style.backgroundColor = '#ff3366';
            statusDot.style.boxShadow = '0 0 8px #ff3366';
        } else if (mode === 'SPEAKING') {
            if (stopSpeakingBtn) stopSpeakingBtn.style.display = 'inline-flex';
            micBtn.classList.remove('listening');
            micBtn.classList.add('speaking');
            if (micIcon) micIcon.className = 'fa-solid fa-hand';
            micStateLabel.textContent = 'CLICK TO STOP';
            statusDot.style.backgroundColor = '#00f0ff';
            statusDot.style.boxShadow = '0 0 12px #00f0ff';
        } else {
            if (stopSpeakingBtn) stopSpeakingBtn.style.display = 'none';
            micBtn.classList.remove('speaking');
            micBtn.classList.remove('listening');
            if (micIcon) micIcon.className = 'fa-solid fa-microphone';
            micStateLabel.textContent = 'TAP TO SPEAK';
            statusDot.style.backgroundColor = '#00ff88';
            statusDot.style.boxShadow = '0 0 8px #00ff88';
        }
    }

    // --- Voice Model & Language Matrix Settings (Studio Quality Neural Voices) ---
    const voiceSettings = {
        lang: localStorage.getItem('jarvis_voice_lang') || 'en', // 'en' or 'hi'
        gender: localStorage.getItem('jarvis_voice_gender') || 'male', // 'male' or 'female'
        rate: parseFloat(localStorage.getItem('jarvis_voice_rate')) || 1.15,
        pitch: parseFloat(localStorage.getItem('jarvis_voice_pitch')) || 1.0,
        selectedVoiceURI: localStorage.getItem('jarvis_voice_uri') || ''
    };

    let synthVoices = [];
    let serverNeuralVoices = {};

    // DOM Elements for Voice Settings Modal
    const voiceSettingsBtn = document.getElementById('voice-settings-btn');
    const voicePersonaLabel = document.getElementById('voice-persona-label');
    const voiceSettingsModal = document.getElementById('voice-settings-modal');
    const voiceModalCloseBtn = document.getElementById('voice-modal-close-btn');
    const langEnBtn = document.getElementById('lang-en-btn');
    const langHiBtn = document.getElementById('lang-hi-btn');
    const genderMaleBtn = document.getElementById('gender-male-btn');
    const genderFemaleBtn = document.getElementById('gender-female-btn');
    const voiceSelectDropdown = document.getElementById('voice-select-dropdown');
    const voiceRateSlider = document.getElementById('voice-rate-slider');
    const voicePitchSlider = document.getElementById('voice-pitch-slider');
    const rateValLabel = document.getElementById('rate-val-label');
    const pitchValLabel = document.getElementById('pitch-val-label');
    const testVoiceBtn = document.getElementById('test-voice-btn');
    const saveVoiceBtn = document.getElementById('save-voice-btn');

    function updatePersonaLabel() {
        if (!voicePersonaLabel) return;
        const personaName = voiceSettings.gender === 'male' ? 'JARVIS' : 'FRIDAY';
        const langName = voiceSettings.lang === 'hi' ? 'हिंदी' : 'EN';
        voicePersonaLabel.textContent = `${personaName} (${langName})`;
    }

    async function loadServerVoices() {
        try {
            const res = await fetch('/api/voices');
            if (res.ok) {
                const data = await res.json();
                if (data.voices) {
                    serverNeuralVoices = data.voices;
                    populateVoiceDropdown();
                }
            }
        } catch (e) {
            console.warn('Could not fetch server voices list:', e);
        }
    }
    updatePersonaLabel();
    loadServerVoices();

    function initVoices() {
        if ('speechSynthesis' in window) {
            synthVoices = window.speechSynthesis.getVoices();
        }
        populateVoiceDropdown();
    }

    function populateVoiceDropdown() {
        if (!voiceSelectDropdown) return;
        voiceSelectDropdown.innerHTML = '';

        // 1. Add Studio Neural Voices (Human Accurate OpenAI/Google/Azure quality)
        const neuralGroup = document.createElement('optgroup');
        neuralGroup.label = 'âš¡ STUDIO NEURAL VOICES (Human Quality)';

        const matchingNeural = Object.values(serverNeuralVoices).filter(v => {
            return v.lang === voiceSettings.lang && v.gender === voiceSettings.gender;
        });

        const listToUse = matchingNeural.length > 0 ? matchingNeural : Object.values(serverNeuralVoices);

        listToUse.forEach(v => {
            const opt = document.createElement('option');
            opt.value = v.id;
            opt.textContent = `â˜… ${v.name}`;
            if (v.id === voiceSettings.selectedVoiceURI) {
                opt.selected = true;
            }
            neuralGroup.appendChild(opt);
        });
        voiceSelectDropdown.appendChild(neuralGroup);

        // 2. Add System / Browser Offline Fallback Voices
        if (synthVoices.length > 0) {
            const sysGroup = document.createElement('optgroup');
            sysGroup.label = 'â”€â”€ System Browser Voices (Offline) â”€â”€';

            const filteredBrowser = synthVoices.filter(v => {
                if (voiceSettings.lang === 'hi') {
                    return v.lang.startsWith('hi');
                } else {
                    return v.lang.startsWith('en');
                }
            });

            filteredBrowser.forEach(v => {
                const opt = document.createElement('option');
                opt.value = v.voiceURI;
                opt.textContent = `${v.name} (${v.lang})`;
                if (v.voiceURI === voiceSettings.selectedVoiceURI) {
                    opt.selected = true;
                }
                sysGroup.appendChild(opt);
            });
            voiceSelectDropdown.appendChild(sysGroup);
        }

        // Set default selection if none chosen
        if (!voiceSettings.selectedVoiceURI || !voiceSelectDropdown.querySelector(`option[value="${voiceSettings.selectedVoiceURI}"]`)) {
            const defaultVoice = getDefaultNeuralVoice();
            if (defaultVoice) {
                voiceSettings.selectedVoiceURI = defaultVoice;
                voiceSelectDropdown.value = defaultVoice;
            }
        }
    }

    function getDefaultNeuralVoice() {
        if (voiceSettings.lang === 'hi') {
            return voiceSettings.gender === 'female' ? 'hi-IN-SwaraNeural' : 'hi-IN-MadhurNeural';
        } else {
            return voiceSettings.gender === 'female' ? 'en-US-JennyNeural' : 'en-US-ChristopherNeural';
        }
    }

    initVoices();
    if ('speechSynthesis' in window) {
        window.speechSynthesis.onvoiceschanged = initVoices;
    }

    function speakBrowserFallback(cleanText) {
        if (!('speechSynthesis' in window)) {
            state.isSpeaking = false;
            setSystemState('IDLE', 'JARVIS NEURAL CORE â€¢ READY');
            return;
        }

        window.speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(cleanText);
        utterance.rate = voiceSettings.rate * 1.05;
        utterance.pitch = voiceSettings.pitch;

        if (synthVoices.length === 0) {
            synthVoices = window.speechSynthesis.getVoices();
        }

        if (synthVoices.length > 0) {
            let foundVoice = null;
            if (voiceSettings.selectedVoiceURI) {
                foundVoice = synthVoices.find(v => v.voiceURI === voiceSettings.selectedVoiceURI);
            }

            if (!foundVoice) {
                if (voiceSettings.lang === 'hi') {
                    const hindiVoices = synthVoices.filter(v =>
                        v.lang.startsWith('hi') || v.name.toLowerCase().includes('hindi') || v.name.toLowerCase().includes('madhur') || v.name.toLowerCase().includes('swara')
                    );
                    if (hindiVoices.length > 0) {
                        foundVoice = voiceSettings.gender === 'female'
                            ? (hindiVoices.find(v => v.name.toLowerCase().includes('swara') || v.name.toLowerCase().includes('female')) || hindiVoices[0])
                            : (hindiVoices.find(v => v.name.toLowerCase().includes('madhur') || v.name.toLowerCase().includes('male')) || hindiVoices[0]);
                    }
                } else {
                    const enVoices = synthVoices.filter(v => v.lang.startsWith('en'));
                    if (enVoices.length > 0) {
                        foundVoice = voiceSettings.gender === 'female'
                            ? (enVoices.find(v => v.name.includes('Jenny') || v.name.includes('Aria') || v.name.includes('Zira') || v.name.includes('Female')) || enVoices[0])
                            : (enVoices.find(v => v.name.includes('Christopher') || v.name.includes('Guy') || v.name.includes('David') || v.name.includes('Male') || v.name.includes('Natural')) || enVoices[0]);
                    }
                }
            }

            if (foundVoice) {
                utterance.voice = foundVoice;
                utterance.lang = foundVoice.lang;
            }
        }

        utterance.onstart = () => {
            state.isSpeaking = true;
            setSystemState('SPEAKING', `${voiceSettings.gender === 'male' ? 'JARVIS' : 'FRIDAY'} SPEAKING...`);
        };

        utterance.onend = () => {
            state.isSpeaking = false;
            setSystemState('IDLE', 'JARVIS NEURAL CORE â€¢ READY');
        };

        utterance.onerror = () => {
            state.isSpeaking = false;
            setSystemState('IDLE', 'JARVIS NEURAL CORE â€¢ READY');
        };

        window.speechSynthesis.speak(utterance);
    }

    async function speakText(text) {
        if (!state.voiceEnabled || !text) return;

        // Stop any running speech, pause timers, or prior requests
        stopSpeaking();

        const sessionId = ++activeSpeechSessionId;
        speechAbortController = new AbortController();
        const abortSignal = speechAbortController.signal;

        // Clean text for speech
        const cleanText = text
            .replace(/https?:\/\/\S+/g, '')
            .replace(/[*_~`#]/g, '')
            .replace(/\\n/g, ' ')
            .trim();

        if (!cleanText) return;

        let targetVoice = voiceSettings.selectedVoiceURI;
        if (!targetVoice || targetVoice.includes('Desktop') || targetVoice.includes('Microsoft David')) {
            targetVoice = getDefaultNeuralVoice();
        }

        // Trigger speaking visualizer immediately
        state.isSpeaking = true;
        setSystemState('SPEAKING', `${voiceSettings.gender === 'male' ? 'JARVIS' : 'FRIDAY'} SPEAKING...`);

        // Split text into distinct sentences (periods, question marks, exclamation marks, hindi purna viram)
        const rawChunks = cleanText.match(/[^.!?।\n]+[.!?।\n]*/g) || [cleanText];
        const chunks = rawChunks.map(c => c.trim()).filter(c => c.length > 0);

        if (chunks.length === 0) {
            state.isSpeaking = false;
            setSystemState('IDLE', 'JARVIS NEURAL CORE â€¢ READY');
            return;
        }

        // Crisp, fast rate calculation (+12% baseline speed, scaled smoothly by user slider)
        const rateParam = Math.round((voiceSettings.rate - 1.0) * 80 + 12);
        const pitchParam = Math.round((voiceSettings.pitch - 1.0) * 35);

        // Preloaded audio cache for this speech session: index -> Promise<HTMLAudioElement>
        const preloadedAudioMap = new Map();

        function preloadChunk(idx) {
            if (idx >= chunks.length || preloadedAudioMap.has(idx)) return;
            const chunkText = chunks[idx];
            const streamUrl = `/api/tts/neural?text=${encodeURIComponent(chunkText)}&voice=${encodeURIComponent(targetVoice)}&rate=${rateParam}&pitch=${pitchParam}&t=${Date.now()}`;

            const fetchPromise = fetch(streamUrl, { signal: abortSignal })
                .then(res => {
                    if (!res.ok) throw new Error(`HTTP ${res.status}`);
                    return res.blob();
                })
                .then(blob => {
                    if (sessionId !== activeSpeechSessionId) return null;
                    const blobUrl = URL.createObjectURL(blob);
                    createdSpeechBlobUrls.push(blobUrl);
                    const audio = new Audio(blobUrl);
                    audio.preload = 'auto';
                    return audio;
                })
                .catch(err => {
                    if (sessionId !== activeSpeechSessionId || err.name === 'AbortError') return null;
                    console.warn(`Preload fallback for chunk ${idx}:`, err);
                    const fallbackAudio = new Audio(streamUrl);
                    fallbackAudio.preload = 'auto';
                    return fallbackAudio;
                });

            preloadedAudioMap.set(idx, fetchPromise);
        }

        // Pipeline pre-fetch initial chunks in parallel for instant playback
        preloadChunk(0);
        if (chunks.length > 1) preloadChunk(1);
        if (chunks.length > 2) preloadChunk(2);

        async function playChunkIndex(idx) {
            if (sessionId !== activeSpeechSessionId || !state.isSpeaking) return;

            if (idx >= chunks.length) {
                state.isSpeaking = false;
                setSystemState('IDLE', 'JARVIS NEURAL CORE â€¢ READY');
                currentSpeechAudio = null;
                return;
            }

            // Continuously pipeline the next upcoming chunks ahead of time
            preloadChunk(idx + 1);
            preloadChunk(idx + 2);

            let audioObj = null;
            try {
                preloadChunk(idx);
                audioObj = await preloadedAudioMap.get(idx);
            } catch (err) {
                console.warn('Audio prefetch resolution error:', err);
            }

            if (sessionId !== activeSpeechSessionId || !state.isSpeaking) return;

            if (!audioObj) {
                // If neural stream fails completely, switch to browser synthesis
                speakBrowserFallback(cleanText);
                return;
            }

            currentSpeechAudio = audioObj;

            currentSpeechAudio.onplay = () => {
                if (sessionId !== activeSpeechSessionId) return;
                state.isSpeaking = true;
                setSystemState('SPEAKING', `${voiceSettings.gender === 'male' ? 'JARVIS' : 'FRIDAY'} SPEAKING...`);
            };

            currentSpeechAudio.onended = () => {
                if (sessionId !== activeSpeechSessionId || !state.isSpeaking) return;

                // When current sentence finishes, add a clean 0.5s pause after the full stop
                if (idx + 1 < chunks.length) {
                    speechPauseTimer = setTimeout(() => {
                        if (sessionId === activeSpeechSessionId && state.isSpeaking) {
                            playChunkIndex(idx + 1);
                        }
                    }, 500); // Natural 0.5 second pause after full stop
                } else {
                    state.isSpeaking = false;
                    setSystemState('IDLE', 'JARVIS NEURAL CORE â€¢ READY');
                    currentSpeechAudio = null;
                }
            };

            currentSpeechAudio.onerror = (e) => {
                if (sessionId !== activeSpeechSessionId) return;
                console.warn('Neural audio playback error, falling back:', e);
                speakBrowserFallback(cleanText);
            };

            const playPromise = currentSpeechAudio.play();
            if (playPromise !== undefined) {
                playPromise.catch(err => {
                    if (sessionId !== activeSpeechSessionId) return;
                    console.warn('Audio auto-play policy warning:', err);
                    speakBrowserFallback(cleanText);
                });
            }
        }

        playChunkIndex(0);
    }

    // --- Persistent Chat Feed System ---
    let chatHistory = [];
    try {
        chatHistory = JSON.parse(localStorage.getItem('jarvis_chat_history') || '[]');
    } catch (e) {
        chatHistory = [];
    }

    function saveChatHistoryItem(sender, text, isUser, richData, timeStr) {
        chatHistory.push({ sender, text, isUser, richData, timeStr });
        if (chatHistory.length > 50) {
            chatHistory = chatHistory.slice(-50);
        }
        try {
            localStorage.setItem('jarvis_chat_history', JSON.stringify(chatHistory));
        } catch (e) {
            console.warn('LocalStorage chat save error:', e);
        }
    }

    function renderFeedMessage(sender, text, isUser = false, richData = null, timeStr = null, isLive = true) {
        const msgEl = document.createElement('div');
        msgEl.className = `feed-message ${isUser ? 'user-msg' : 'assistant-msg'}`;

        const msgTime = timeStr || new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        const avatarIcon = isUser ? 'fa-user' : (voiceSettings.gender === 'female' ? 'fa-user-astronaut' : 'fa-robot');
        const defaultAssistantName = (voiceSettings.gender === 'female') ? 'FRIDAY CORE' : 'JARVIS CORE';
        const senderName = isUser ? 'USER' : (sender === 'JARVIS' ? defaultAssistantName : (sender === 'FRIDAY' ? 'FRIDAY CORE' : sender));

        if (isUser) {
            msgEl.innerHTML = `
                <div class="msg-avatar"><i class="fa-solid ${avatarIcon}"></i></div>
                <div class="msg-content">
                    <div class="msg-header">
                        <span class="msg-sender">${senderName}</span>
                        <span class="msg-time">${msgTime}</span>
                    </div>
                    <p>${text}</p>
                </div>
            `;
            chatFeed.appendChild(msgEl);
            chatFeed.scrollTop = chatFeed.scrollHeight;
            if (isLive) saveChatHistoryItem(sender, text, true, null, msgTime);
            return;
        }

        // Assistant Message (Instant for reload history)
        if (!isLive) {
            msgEl.innerHTML = `
                <div class="msg-avatar"><i class="fa-solid ${avatarIcon}"></i></div>
                <div class="msg-content">
                    <div class="msg-header">
                        <span class="msg-sender">${senderName}</span>
                        <span class="msg-time">${msgTime}</span>
                    </div>
                    <p class="stream-text">${text}</p>
                    <div class="rich-slot">
                        ${richData && richData.summary ? `
                            <div class="rich-card">
                                <div class="rich-card-title"><i class="fa-brands fa-wikipedia-w"></i> ${richData.topic || 'Wikipedia Result'}</div>
                                <div class="rich-card-body">${richData.summary}</div>
                            </div>
                        ` : ''}
                    </div>
                </div>
            `;
            chatFeed.appendChild(msgEl);
            chatFeed.scrollTop = chatFeed.scrollHeight;
            return;
        }

        // Live Assistant Message with typewriter animation
        msgEl.innerHTML = `
            <div class="msg-avatar"><i class="fa-solid ${avatarIcon}"></i></div>
            <div class="msg-content">
                <div class="msg-header">
                    <span class="msg-sender">${senderName}</span>
                    <span class="msg-time">${msgTime}</span>
                </div>
                <p class="stream-text"><span class="cursor-glow">â–Œ</span></p>
                <div class="rich-slot"></div>
            </div>
        `;

        chatFeed.appendChild(msgEl);
        chatFeed.scrollTop = chatFeed.scrollHeight;

        const textEl = msgEl.querySelector('.stream-text');
        const richSlot = msgEl.querySelector('.rich-slot');

        const tokens = text.split(/(\s+)/);
        let tokenIdx = 0;
        let displayed = '';

        function streamTokens() {
            if (tokenIdx < tokens.length) {
                displayed += tokens[tokenIdx];
                tokenIdx++;
                textEl.innerHTML = `${displayed}<span class="cursor-glow">â–Œ</span>`;
                chatFeed.scrollTop = chatFeed.scrollHeight;
                setTimeout(streamTokens, 16);
            } else {
                textEl.innerHTML = displayed;
                if (richData && richData.url && richData.filename) {
                    richSlot.innerHTML = `
                        <div class="rich-card">
                            <div class="rich-card-title"><i class="fa-solid fa-camera"></i> ${richData.filename}</div>
                            <div class="rich-card-body" style="margin-top: 6px;">
                                <a href="${richData.url}" target="_blank" style="text-decoration: none; display: block;">
                                    <img src="${richData.url}" alt="Screenshot" style="width: 100%; max-height: 180px; object-fit: contain; border-radius: 4px; border: 1px solid var(--neon-cyan); box-shadow: 0 0 10px rgba(0, 240, 255, 0.3);">
                                </a>
                            </div>
                        </div>
                    `;
                    chatFeed.scrollTop = chatFeed.scrollHeight;
                } else if (richData && richData.summary) {
                    richSlot.innerHTML = `
                        <div class="rich-card">
                            <div class="rich-card-title"><i class="fa-brands fa-wikipedia-w"></i> ${richData.topic || 'Wikipedia Result'}</div>
                            <div class="rich-card-body">${richData.summary}</div>
                        </div>
                    `;
                    chatFeed.scrollTop = chatFeed.scrollHeight;
                }
                saveChatHistoryItem(sender, text, false, richData, msgTime);
            }
        }

        streamTokens();
    }

    function appendMessage(sender, text, isUser = false, richData = null) {
        renderFeedMessage(sender, text, isUser, richData, null, true);
    }

    function restoreChatHistory() {
        if (!chatHistory || chatHistory.length === 0) return;
        chatFeed.innerHTML = '';
        chatHistory.forEach(item => {
            renderFeedMessage(item.sender, item.text, item.isUser, item.richData, item.timeStr, false);
        });
    }
    restoreChatHistory();

    async function executeCommand(query) {
        if (!query || !query.trim()) return;

        stopSpeaking(); // Cut off any previous speech immediately
        appendMessage('USER', query, true);
        setSystemState('PROCESSING', 'PROCESSING QUERY...');

        try {
            const res = await fetch('/api/command', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    query: query,
                    persona: voiceSettings.gender, // 'male' or 'female'
                    lang: voiceSettings.lang       // 'en' or 'hi'
                })
            });

            const data = await res.json();
            if (data.success) {
                appendMessage(voiceSettings.gender === 'female' ? 'FRIDAY' : 'JARVIS', data.response, false, data.data);
                speakText(data.response);

                // If action was music, update player; if web navigation, open in browser tab
                if (data.action === 'music_stream' && data.data && data.data.stream_url) {
                    playDynamicStream(data.data);
                } else if (data.action === 'music' && data.data && data.data.song) {
                    playLocalSong(data.data.song);
                } else if (data.action === 'web' && data.data && data.data.url) {
                    window.open(data.data.url, '_blank', 'noopener,noreferrer');
                }
            } else {
                appendMessage(voiceSettings.gender === 'female' ? 'FRIDAY' : 'JARVIS', data.error || 'Failed to process command.', false);
                speakText(data.error || 'Failed to process command.');
            }
        } catch (err) {
            const errText = `Connection error: ${err.message}`;
            appendMessage('JARVIS', errText, false);
            speakText('Connection error encountered.');
        } finally {
            if (!state.isSpeaking) {
                setSystemState('IDLE', 'JARVIS NEURAL CORE â€¢ READY');
            }
        }
    }

    commandForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const q = commandInput.value.trim();
        if (q) {
            executeCommand(q);
            commandInput.value = '';
        }
    });

    if (clearFeedBtn) {
        clearFeedBtn.addEventListener('click', () => {
            chatHistory = [];
            localStorage.removeItem('jarvis_chat_history');
            chatFeed.innerHTML = '';
            appendMessage('JARVIS', 'Feed cleared. Jarvis ready for new commands.');
            speakText('Command feed cleared.');
        });
    }

    // Quick Command Pills & App Launchers
    document.querySelectorAll('.command-pill').forEach(btn => {
        btn.addEventListener('click', () => {
            const q = btn.getAttribute('data-query');
            if (q) executeCommand(q);
        });
    });

    document.querySelectorAll('.app-launch-card').forEach(btn => {
        btn.addEventListener('click', () => {
            const cmd = btn.getAttribute('data-cmd');
            if (cmd) executeCommand(cmd);
        });
    });

    // --- 4. Voice Input (Web Speech API + Backend Mic Fallback) ---
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    let recognition = null;
    let speechSilenceTimer = null;
    let latestTranscript = '';

    if (SpeechRecognition) {
        recognition = new SpeechRecognition();
        recognition.continuous = true;
        recognition.interimResults = true;
        recognition.lang = voiceSettings.lang === 'hi' ? 'hi-IN' : 'en-IN';

        recognition.onstart = () => {
            stopSpeaking();
            state.isListening = true;
            latestTranscript = '';
            if (speechSilenceTimer) clearTimeout(speechSilenceTimer);
            setSystemState('LISTENING', 'LISTENING VIA BROWSER MICROPHONE...');
        };

        recognition.onresult = (event) => {
            let interim = '';
            let final = '';

            for (let i = event.resultIndex; i < event.results.length; ++i) {
                if (event.results[i].isFinal) {
                    final += event.results[i][0].transcript;
                } else {
                    interim += event.results[i][0].transcript;
                }
            }

            const currentSpoken = (final || interim || '').trim();
            if (currentSpoken) {
                latestTranscript = currentSpoken;
                if (commandInput) commandInput.value = latestTranscript;

                // Reset silence timer on every newly recognized word / syllable
                if (speechSilenceTimer) clearTimeout(speechSilenceTimer);

                // Natural Sentence Pause Detection (1.3s delay so it doesn't cut you off midway)
                const delayMs = (latestTranscript.split(/\s+/).length < 3) ? 1400 : 1250;
                speechSilenceTimer = setTimeout(() => {
                    if (latestTranscript.trim() && state.isListening) {
                        try {
                            recognition.stop();
                        } catch (e) { }
                        state.isListening = false;
                        setSystemState('PROCESSING', 'PROCESSING QUERY...');
                        const q = latestTranscript.trim();
                        latestTranscript = '';
                        executeCommand(q);
                    }
                }, delayMs);
            }
        };

        recognition.onerror = (event) => {
            if (speechSilenceTimer) clearTimeout(speechSilenceTimer);
            if (event.error !== 'no-speech') {
                console.warn('Browser SpeechRecognition error, attempting backend mic:', event.error);
                state.isListening = false;
                fallbackBackendMic();
            }
        };

        recognition.onend = () => {
            if (speechSilenceTimer) clearTimeout(speechSilenceTimer);
            if (state.isListening && latestTranscript.trim()) {
                state.isListening = false;
                const q = latestTranscript.trim();
                latestTranscript = '';
                executeCommand(q);
            } else {
                state.isListening = false;
                if (state.currentMode === 'LISTENING') {
                    setSystemState('IDLE', 'JARVIS NEURAL CORE â€¢ READY');
                }
            }
        };
    }

    async function fallbackBackendMic() {
        stopSpeaking();
        setSystemState('LISTENING', 'LISTENING VIA SYSTEM MICROPHONE...');
        state.isListening = true;
        try {
            const res = await fetch('/api/speech/listen');
            const data = await res.json();
            if (data.success && data.query) {
                appendMessage('USER', data.query, true);
                appendMessage('JARVIS', data.response, false, data.data);
                speakText(data.response);
            } else if (data.error) {
                appendMessage('JARVIS', `Voice Recognition: ${data.error}`, false);
                speakText(data.error);
            }
        } catch (err) {
            appendMessage('JARVIS', `Microphone capture failed: ${err.message}`, false);
        } finally {
            state.isListening = false;
            if (!state.isSpeaking) {
                setSystemState('IDLE', 'JARVIS NEURAL CORE â€¢ READY');
            }
        }
    }

    micBtn.addEventListener('click', () => {
        // If speaking, stop speaking immediately and start listening!
        if (state.isSpeaking) {
            stopSpeaking();
        }

        if (state.isListening) {
            if (recognition) recognition.stop();
            state.isListening = false;
            setSystemState('IDLE', 'JARVIS NEURAL CORE â€¢ READY');
            return;
        }

        // Initialize voices on first user gesture
        initVoices();

        if (recognition) {
            try {
                recognition.start();
            } catch (e) {
                fallbackBackendMic();
            }
        } else {
            fallbackBackendMic();
        }
    });

    // --- 5. Voice Output Toggle ---
    if (!state.voiceEnabled && voiceIcon && voiceStatusLabel && voiceToggleBtn) {
        voiceIcon.className = 'fa-solid fa-volume-xmark';
        voiceStatusLabel.textContent = 'VOICE OFF';
        voiceToggleBtn.classList.add('muted');
    }

    voiceToggleBtn.addEventListener('click', async () => {
        state.voiceEnabled = !state.voiceEnabled;
        localStorage.setItem('jarvis_voice_enabled', state.voiceEnabled);
        if (!state.voiceEnabled && 'speechSynthesis' in window) {
            window.speechSynthesis.cancel();
        }
        try {
            await fetch('/api/voice-toggle', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ enable: state.voiceEnabled })
            });

            if (state.voiceEnabled) {
                voiceIcon.className = 'fa-solid fa-volume-high';
                voiceStatusLabel.textContent = 'VOICE ON';
                voiceToggleBtn.classList.remove('muted');
                speakText('Voice output enabled.');
            } else {
                voiceIcon.className = 'fa-solid fa-volume-xmark';
                voiceStatusLabel.textContent = 'VOICE OFF';
                voiceToggleBtn.classList.add('muted');
            }
        } catch (err) {
            console.error('Failed to toggle voice:', err);
        }
    });

    // --- 6. Universal Dynamic Music Player Cyber Deck ---
    function formatAudioTime(seconds) {
        if (!seconds || isNaN(seconds)) return '00:00';
        const mins = Math.floor(seconds / 60);
        const secs = Math.floor(seconds % 60);
        return `${mins < 10 ? '0' : ''}${mins}:${secs < 10 ? '0' : ''}${secs}`;
    }

    async function loadLocalSongs() {
        try {
            const res = await fetch('/api/music/list');
            const data = await res.json();
            if (data.success && data.songs) {
                state.songsList = data.songs;
                if (songsDropdown) {
                    songsDropdown.innerHTML = '<option value="">Local Tracks...</option>';
                    data.songs.forEach((song, idx) => {
                        const opt = document.createElement('option');
                        opt.value = song;
                        opt.textContent = `${idx + 1}. ${song}`;
                        songsDropdown.appendChild(opt);
                    });
                }
            }
        } catch (err) {
            console.error('Failed to load local songs list:', err);
        }
    }
    loadLocalSongs();

    function cleanMusicTitle(rawTitle) {
        if (!rawTitle) return 'Streaming Track';
        let clean = rawTitle
            .replace(/^(full\s+video|official\s+video|video\s+song|lyrical\s+video|lyric\s+video|full\s+audio|official\s+audio|full\s+song|hd\s+video|full\s+hd\s+video)\s*[:|\-]\s*/gi, '')
            .replace(/[\(\[\{][^\)\]\}]*(official|video|audio|4k|8k|hd|lyrics|lyric|remix|slowed|reverb|full\s+screen|status|1080p|visualizer|prod\.|feat\.|song)[^\)\]\}]*[\)\]\}]/gi, '');

        const parts = clean.split('|').map(p => p.trim()).filter(p => p.length > 0);
        if (parts.length > 1) {
            clean = parts[0];
        }
        clean = clean.replace(/\s+[-|:]\s*$/g, '').replace(/^\s*[-|:]\s+/g, '').replace(/\s+/g, ' ').trim();
        return clean || rawTitle;
    }

    async function recordMusicTaste(title, artist, query) {
        try {
            await fetch('/api/music/taste/record', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ title, artist, query })
            });
        } catch (e) {
            console.warn('Taste record error:', e);
        }
    }

    function getProviderBadgeInfo(source) {
        const s = (source || '').toLowerCase();
        if (s.includes('jiosaavn')) {
            return {
                name: 'JioSaavn',
                icon: 'fa-solid fa-bolt',
                className: 'jiosaavn',
                label: 'via JioSaavn'
            };
        } else if (s.includes('soundcloud')) {
            return {
                name: 'SoundCloud',
                icon: 'fa-brands fa-soundcloud',
                className: 'soundcloud',
                label: 'via SoundCloud'
            };
        } else if (s.includes('youtube')) {
            return {
                name: 'YouTube',
                icon: 'fa-brands fa-youtube',
                className: 'youtube',
                label: 'via YouTube'
            };
        } else if (s.includes('local') || s.includes('vault') || s.includes('offline')) {
            return {
                name: 'Local Vault',
                icon: 'fa-solid fa-hard-drive',
                className: 'local',
                label: 'Local Vault'
            };
        }
        return {
            name: 'Cloud Stream',
            icon: 'fa-solid fa-cloud-arrow-down',
            className: '',
            label: 'Cloud Stream'
        };
    }

    function playDynamicStream(musicData, addToHistory = true) {
        if (!musicData || !musicData.stream_url) return;

        pendingSeekTime = null;
        state.currentTrackData = musicData;
        if (addToHistory) {
            state.musicHistory.unshift(musicData);
            if (state.musicHistory.length > 30) state.musicHistory.pop();
        }

        try {
            localStorage.setItem('jarvis_current_track_data', JSON.stringify(musicData));
            localStorage.setItem('jarvis_music_history', JSON.stringify(state.musicHistory));
            localStorage.setItem('jarvis_music_current_time', '0');
        } catch (e) {
            console.warn('LocalStorage music save error:', e);
        }

        browserAudioPlayer.pause();
        browserAudioPlayer.currentTime = 0;
        browserAudioPlayer.src = musicData.stream_url;
        browserAudioPlayer.load();

        const provider = getProviderBadgeInfo(musicData.source);
        currentTrackName.textContent = cleanMusicTitle(musicData.title || 'Streaming Track');
        if (currentTrackSource) {
            currentTrackSource.textContent = `${musicData.artist || 'Universal Stream'} • ${provider.label} • ${musicData.duration ? formatAudioTime(musicData.duration) : 'Live Stream'}`;
        }
        if (currentTrackBadge) {
            currentTrackBadge.className = `track-source-badge ${provider.className}`;
            currentTrackBadge.innerHTML = `<i class="${provider.icon}"></i> ${provider.name}`;
            currentTrackBadge.style.display = 'inline-flex';
        }
        if (trackTotalDuration && musicData.duration) {
            trackTotalDuration.textContent = formatAudioTime(musicData.duration);
        }
        if (musicSeekBar) {
            musicSeekBar.value = 0;
        }

        // Set artwork thumbnail in disc if present
        if (musicData.thumbnail && musicDisc) {
            musicDisc.style.backgroundImage = `url('${musicData.thumbnail}')`;
            musicDisc.innerHTML = '';
        } else if (musicDisc) {
            musicDisc.style.backgroundImage = 'none';
            musicDisc.innerHTML = '<i class="fa-solid fa-compact-disc"></i>';
        }

        // Immediately synchronize 3D deck metadata and thumbnail
        syncMusicModeTrackInfo();

        const playPromise = browserAudioPlayer.play();
        if (playPromise !== undefined) {
            playPromise.then(() => {
                state.isPlayingAudio = true;
                if (playIcon) playIcon.className = 'fa-solid fa-pause';
                if (musicDisc) musicDisc.classList.add('spinning');
                syncMusicModeTrackInfo();
            }).catch(err => {
                console.warn('Audio playback failed:', err);
                state.isPlayingAudio = false;
                if (playIcon) playIcon.className = 'fa-solid fa-play';
                if (musicDisc) musicDisc.classList.remove('spinning');
                if (currentTrackSource) currentTrackSource.textContent = err.name === 'NotAllowedError' ? 'Playback is blocked by the browser. Press Play to start.' : 'Stream could not start. Please try the track again.';
                syncMusicModeTrackInfo();
            });
        }

        // Record to neural taste matrix
        recordMusicTaste(musicData.title, musicData.artist, musicData.query || musicData.title);
    }

    function playLocalSong(songName) {
        if (!songName) return;
        pendingSeekTime = null;
        const localTrackData = {
            title: songName,
            artist: 'Local Library Track',
            source: 'Local Audio Vault',
            stream_url: `/songs/${encodeURIComponent(songName)}`,
            duration: 0
        };
        state.currentTrackData = localTrackData;
        try {
            localStorage.setItem('jarvis_current_track_data', JSON.stringify(localTrackData));
            localStorage.setItem('jarvis_music_current_time', '0');
        } catch (e) { }

        browserAudioPlayer.src = `/songs/${encodeURIComponent(songName)}`;
        currentTrackName.textContent = songName;
        if (currentTrackSource) currentTrackSource.textContent = 'Local Library Track • Local Vault';
        if (currentTrackBadge) {
            currentTrackBadge.className = 'track-source-badge local';
            currentTrackBadge.innerHTML = '<i class="fa-solid fa-hard-drive"></i> Local Vault';
            currentTrackBadge.style.display = 'inline-flex';
        }
        if (musicDisc) {
            musicDisc.style.backgroundImage = 'none';
            musicDisc.innerHTML = '<i class="fa-solid fa-music"></i>';
        }

        // Immediately synchronize 3D deck metadata
        syncMusicModeTrackInfo();

        browserAudioPlayer.play().then(() => {
            state.isPlayingAudio = true;
            if (playIcon) playIcon.className = 'fa-solid fa-pause';
            if (musicDisc) musicDisc.classList.add('spinning');
            syncMusicModeTrackInfo();
        }).catch(err => {
            console.warn('Local playback error:', err);
            syncMusicModeTrackInfo();
        });
    }

    // async function searchAndPlaySong(query) {
    //     if (!query || !query.trim()) return;
    //     const q = query.trim();
    //     currentTrackName.textContent = `SEARCHING: ${q}...`;
    //     if (currentTrackSource) currentTrackSource.textContent = 'Contacting Universal Audio Cloud...';

    //     try {
    //         const res = await fetch('/api/music/search-and-play', {
    //             method: 'POST',
    //             headers: { 'Content-Type': 'application/json' },
    //             body: JSON.stringify({ query: q })
    //         });
    //         const data = await res.json();
    //         if (data.success && data.stream_url) {
    //             playDynamicStream(data);
    //             appendMessage('JARVIS', `Streaming "${data.title}" by ${data.artist} on your cyber audio deck.`);
    //         } else {
    //             currentTrackName.textContent = `TRACK NOT FOUND`;
    //             if (currentTrackSource) currentTrackSource.textContent = 'Try another song title or artist';
    //             appendMessage('JARVIS', `Could not find an online stream for "${q}".`);
    //         }
    //     } catch (err) {
    //         console.warn('Online stream failed, falling back to local library:', err);
    //         if (state.songsList && state.songsList.length > 0) {
    //             const match = state.songsList.find(s => s.toLowerCase().includes(q.toLowerCase())) || state.songsList[0];
    //             playLocalSong(match);
    //             appendMessage('JARVIS', `[Offline Protocol] Streaming local library track "${match}".`);
    //         } else {
    //             currentTrackName.textContent = `OFFLINE: NO LOCAL TRACKS`;
    //             if (currentTrackSource) currentTrackSource.textContent = 'Add MP3 files to the songs/ folder';
    //             appendMessage('JARVIS', `[Offline Protocol] Offline mode active. Add MP3 files to the songs/ folder for local playback.`);
    //         }
    //     }
    // }

    async function searchAndPlaySong(query) {
    if (!query || !query.trim()) return;

    const q = query.trim();

    currentTrackName.textContent = `SEARCHING: ${q}...`;

    if (currentTrackSource) {
        currentTrackSource.textContent =
            'Contacting Universal Audio Cloud...';
    }

    try {
        const res = await fetch('/api/music/search-and-play', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                query: q
            })
        });

        // IMPORTANT:
        // Don't silently treat server errors as successful responses.
        if (!res.ok) {
            const errorText = await res.text();

            throw new Error(
                `Music API failed (${res.status}): ${errorText}`
            );
        }

        const data = await res.json();

        console.log('[MUSIC SEARCH] API response:', data);

        if (data.success && data.stream_url) {

            // ✅ Online stream
            playDynamicStream(data);

            appendMessage(
                'JARVIS',
                `Streaming "${data.title}" by ${data.artist} on your cyber audio deck.`
            );

            return;
        }

        // ❌ API responded but didn't provide a stream
        currentTrackName.textContent = 'TRACK NOT FOUND';

        if (currentTrackSource) {
            currentTrackSource.textContent =
                data.error || 'No online stream available';
        }

        appendMessage(
            'JARVIS',
            `Could not find an online stream for "${q}".`
        );

    } catch (err) {

        // ❌ DO NOT PLAY LOCAL MUSIC
        console.error('[MUSIC SEARCH] Online stream failed:', err);

        currentTrackName.textContent = 'ONLINE STREAM FAILED';

        if (currentTrackSource) {
            currentTrackSource.textContent =
                'Online music service unavailable';
        }

        appendMessage(
            'JARVIS',
            `Unable to stream "${q}" online. Please try again.`
        );
    }
}

    async function fetchAndPlayNextRecommendation() {
        currentTrackName.textContent = 'AUTOPLAYING NEXT TRACK...';
        if (currentTrackSource) currentTrackSource.textContent = 'Predicting next song based on your music taste...';
        if (musicDisc) musicDisc.classList.add('spinning');

        if (isMusicModeActive) {
            if (mmTrackTitle) mmTrackTitle.textContent = 'AUTOPLAYING NEXT TRACK...';
            if (mmTrackArtist) mmTrackArtist.textContent = 'Predicting next song based on your music taste...';
            if (mmArtDisc) mmArtDisc.classList.add('spinning');
        }

        try {
            const currentTitle = state.currentTrackData ? state.currentTrackData.title : '';
            const currentArtist = state.currentTrackData ? state.currentTrackData.artist : '';
            const historyTitles = state.musicHistory.map(h => h.title);

            const res = await fetch('/api/music/next-recommendation', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    current_title: currentTitle,
                    current_artist: currentArtist,
                    history: historyTitles
                })
            });

            if (!res.ok) {
                throw new Error(`Server returned status ${res.status}`);
            }

            const data = await res.json();
            if (data.success && data.stream_url) {
                playDynamicStream(data);
                appendMessage('JARVIS', `Autoplaying "${data.title}" by ${data.artist} (matched to your taste).`);
            } else {
                if (state.songsList && state.songsList.length > 0) {
                    state.currentTrackIndex = (state.currentTrackIndex + 1) % state.songsList.length;
                    playLocalSong(state.songsList[state.currentTrackIndex]);
                } else {
                    currentTrackName.textContent = 'AUTOPLAY UNAVAILABLE';
                    if (currentTrackSource) {
                        currentTrackSource.textContent = data.error || 'No next track is currently available.';
                    }
                    if (musicDisc) musicDisc.classList.remove('spinning');
                    if (isMusicModeActive) {
                        if (mmTrackTitle) mmTrackTitle.textContent = 'AUTOPLAY UNAVAILABLE';
                        if (mmTrackArtist) mmTrackArtist.textContent = data.error || 'No next track is currently available.';
                        if (mmArtDisc) mmArtDisc.classList.remove('spinning');
                    }
                }
            }
        } catch (err) {
            console.error('Failed to autoplay next recommendation:', err);
            currentTrackName.textContent = 'AUTOPLAY ERROR';
            if (isMusicModeActive) {
                if (mmTrackTitle) mmTrackTitle.textContent = 'AUTOPLAY ERROR';
                if (mmTrackArtist) mmTrackArtist.textContent = 'Unable to predict next track. Try another track.';
                if (mmArtDisc) mmArtDisc.classList.remove('spinning');
            }
        }
    }

    async function playNextTrack() {
        if (state.musicQueue && state.musicQueue.length > 0) {
            const nextTrack = state.musicQueue.shift();
            playDynamicStream(nextTrack);
            return;
        }

        if (state.currentTrackData || state.isPlayingAudio) {
            await fetchAndPlayNextRecommendation();
            return;
        }

        if (state.songsList && state.songsList.length > 0 && !state.currentTrackData) {
            state.currentTrackIndex = (state.currentTrackIndex + 1) % state.songsList.length;
            const nextSong = state.songsList[state.currentTrackIndex];
            if (songsDropdown) songsDropdown.value = nextSong;
            playLocalSong(nextSong);
            return;
        }

        // Universal fallback: Stream next recommendation based on learned taste
        await fetchAndPlayNextRecommendation();
    }

    function playPrevTrack() {
        if (state.musicHistory && state.musicHistory.length > 1) {
            state.musicHistory.shift(); // remove current
            const prevTrack = state.musicHistory[0];
            playDynamicStream(prevTrack, false);
            return;
        }

        if (state.songsList && state.songsList.length > 0) {
            state.currentTrackIndex = (state.currentTrackIndex - 1 + state.songsList.length) % state.songsList.length;
            const prevSong = state.songsList[state.currentTrackIndex];
            if (songsDropdown) songsDropdown.value = prevSong;
            playLocalSong(prevSong);
        }
    }

    // Music Search Input Event Listeners
    if (musicSearchBtn && musicSearchInput) {
        musicSearchBtn.addEventListener('click', () => {
            searchAndPlaySong(musicSearchInput.value);
        });
        musicSearchInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') {
                e.preventDefault();
                searchAndPlaySong(musicSearchInput.value);
            }
        });
    }

    // Play/Pause Toggle
    if (playPauseBtn) {
        playPauseBtn.addEventListener('click', () => {
            if (state.isPlayingAudio) {
                browserAudioPlayer.pause();
                state.isPlayingAudio = false;
                if (playIcon) playIcon.className = 'fa-solid fa-play';
                if (musicDisc) musicDisc.classList.remove('spinning');
            } else {
                if (browserAudioPlayer.src && browserAudioPlayer.src !== window.location.href) {
                    if (pendingSeekTime !== null && pendingSeekTime > 0) {
                        try {
                            browserAudioPlayer.currentTime = pendingSeekTime;
                        } catch (e) {
                            console.warn('Play button seek error:', e);
                        }
                    }
                    browserAudioPlayer.play().then(() => {
                        state.isPlayingAudio = true;
                        if (playIcon) playIcon.className = 'fa-solid fa-pause';
                        if (musicDisc) musicDisc.classList.add('spinning');
                    }).catch(e => console.warn(e));
                } else if (state.songsList && state.songsList.length > 0) {
                    playLocalSong(state.songsList[0]);
                } else {
                    fetchAndPlayNextRecommendation();
                }
            }
        });
    }

    // 10s Rewind / Fast Forward
    if (rewind10Btn) {
        rewind10Btn.addEventListener('click', () => {
            browserAudioPlayer.currentTime = Math.max(0, browserAudioPlayer.currentTime - 10);
        });
    }

    if (forward10Btn) {
        forward10Btn.addEventListener('click', () => {
            const dur = browserAudioPlayer.duration || 0;
            browserAudioPlayer.currentTime = Math.min(dur, browserAudioPlayer.currentTime + 10);
        });
    }

    // Previous / Next Tracks
    if (prevTrackBtn) {
        prevTrackBtn.addEventListener('click', () => {
            playPrevTrack();
        });
    }

    if (nextTrackBtn) {
        nextTrackBtn.addEventListener('click', () => {
            playNextTrack();
        });
    }

    if (songsDropdown) {
        songsDropdown.addEventListener('change', () => {
            const val = songsDropdown.value;
            if (val) {
                state.currentTrackIndex = state.songsList.indexOf(val);
                playLocalSong(val);
            }
        });
    }

    // Autoplay Toggle Button
    if (musicAutoplayBtn) {
        musicAutoplayBtn.classList.toggle('active', state.musicAutoplay);
        musicAutoplayBtn.addEventListener('click', () => {
            state.musicAutoplay = !state.musicAutoplay;
            localStorage.setItem('jarvis_music_autoplay', state.musicAutoplay);
            musicAutoplayBtn.classList.toggle('active', state.musicAutoplay);
            musicAutoplayBtn.title = `Autoplay Next Track: ${state.musicAutoplay ? 'ON' : 'OFF'}`;
            const statusMsg = state.musicAutoplay ? 'Continuous Autoplay enabled.' : 'Continuous Autoplay disabled.';
            appendMessage('JARVIS', statusMsg);
            speakText(statusMsg);
        });
    }

    // Music Taste Matrix Modal
    async function loadMusicTasteModal() {
        try {
            const res = await fetch('/api/music/taste/profile');
            const data = await res.json();
            if (data.success && data.profile) {
                const p = data.profile;
                if (tasteTotalListened) tasteTotalListened.textContent = p.total_listened || 0;
                if (tasteTopArtists) {
                    tasteTopArtists.textContent = (p.top_artists && p.top_artists.length > 0)
                        ? p.top_artists.slice(0, 3).join(', ')
                        : 'Learning habits...';
                }
                if (tasteTopGenres) {
                    tasteTopGenres.textContent = (p.top_genres && p.top_genres.length > 0)
                        ? p.top_genres.map(g => g.toUpperCase()).slice(0, 3).join(', ')
                        : 'Analyzing genres...';
                }

                // Populate recent tracks
                if (tasteHistoryContainer) {
                    if (p.recent_tracks && p.recent_tracks.length > 0) {
                        tasteHistoryContainer.innerHTML = '';
                        p.recent_tracks.forEach(track => {
                            const item = document.createElement('div');
                            item.className = 'taste-history-item';
                            item.innerHTML = `
                                <div class="taste-history-info">
                                    <div class="taste-history-title">${cleanMusicTitle(track.title)}</div>
                                    <div class="taste-history-artist">${track.artist || 'Artist'}</div>
                                </div>
                                <div class="taste-history-time">${track.played_at ? track.played_at.split(' ')[1] || '' : ''}</div>
                            `;
                            item.addEventListener('click', () => {
                                if (musicTasteModal) musicTasteModal.classList.remove('active');
                                searchAndPlaySong(track.query || track.title);
                            });
                            tasteHistoryContainer.appendChild(item);
                        });
                    } else {
                        tasteHistoryContainer.innerHTML = '<div class="taste-empty-state">Play tracks to populate your listening history.</div>';
                    }
                }
            }
        } catch (err) {
            console.warn('Failed to load taste profile:', err);
        }
    }

    if (musicTasteBtn) {
        musicTasteBtn.addEventListener('click', () => {
            loadMusicTasteModal();
            if (musicTasteModal) musicTasteModal.classList.add('active');
        });
    }

    if (tasteModalCloseBtn) {
        tasteModalCloseBtn.addEventListener('click', () => {
            if (musicTasteModal) musicTasteModal.classList.remove('active');
        });
    }

    // 1-Click Mix Buttons in Taste Modal
    if (tasteMixContainer) {
        const mixCards = tasteMixContainer.querySelectorAll('.taste-mix-card');
        mixCards.forEach(card => {
            card.addEventListener('click', () => {
                const query = card.getAttribute('data-query');
                if (query) {
                    if (musicTasteModal) musicTasteModal.classList.remove('active');
                    searchAndPlaySong(query);
                }
            });
        });
    }

    // Progress Bar Scrubber & Timing & Continuous Autoplay on End
    if (browserAudioPlayer) {
        browserAudioPlayer.addEventListener('error', () => {
            const mediaError = browserAudioPlayer.error;
            const reasons = { 1: 'Playback was cancelled.', 2: 'Network error while loading the stream.', 3: 'The provider returned an unsupported audio stream.', 4: 'This music stream expired or was rejected by the provider. Search again.' };
            const message = reasons[mediaError && mediaError.code] || 'Music playback failed. Please try again.';
            console.error('Music element error:', mediaError, message);
            state.isPlayingAudio = false;
            if (playIcon) playIcon.className = 'fa-solid fa-play';
            if (musicDisc) musicDisc.classList.remove('spinning');
            if (currentTrackSource) currentTrackSource.textContent = message;
            appendMessage('JARVIS', message);
        });
        browserAudioPlayer.addEventListener('timeupdate', () => {
            const cur = browserAudioPlayer.currentTime || 0;
            const dur = browserAudioPlayer.duration || 0;

            // If we have a pending seek and currentTime is still 0 while media is loading, enforce seek
            if (pendingSeekTime !== null && pendingSeekTime > 0) {
                if (cur < 0.5 && dur > 0) {
                    try {
                        browserAudioPlayer.currentTime = pendingSeekTime;
                        return;
                    } catch (e) { }
                } else if (Math.abs(cur - pendingSeekTime) <= 1.5 || cur >= pendingSeekTime) {
                    pendingSeekTime = null; // Successfully reached target position
                }
            }

            if (trackCurrentTime) trackCurrentTime.textContent = formatAudioTime(cur);
            if (trackTotalDuration && dur > 0) trackTotalDuration.textContent = formatAudioTime(dur);
            if (musicSeekBar && dur > 0) {
                musicSeekBar.value = (cur / dur) * 100;
            }
            if (cur > 0.5 && pendingSeekTime === null) {
                localStorage.setItem('jarvis_music_current_time', cur.toFixed(1));
            }
        });

        browserAudioPlayer.addEventListener('play', () => {
            state.isPlayingAudio = true;
            localStorage.setItem('jarvis_music_was_playing', 'true');
            if (playIcon) playIcon.className = 'fa-solid fa-pause';
            if (musicDisc) musicDisc.classList.add('spinning');
            syncMusicModeTrackInfo();
        });

        browserAudioPlayer.addEventListener('pause', () => {
            state.isPlayingAudio = false;
            localStorage.setItem('jarvis_music_was_playing', 'false');
            if (browserAudioPlayer.currentTime > 0.5 && pendingSeekTime === null) {
                localStorage.setItem('jarvis_music_current_time', browserAudioPlayer.currentTime.toFixed(1));
            }
            if (playIcon) playIcon.className = 'fa-solid fa-play';
            if (musicDisc) musicDisc.classList.remove('spinning');
            syncMusicModeTrackInfo();
        });

        browserAudioPlayer.addEventListener('ended', async () => {
            state.isPlayingAudio = false;
            localStorage.setItem('jarvis_music_was_playing', 'false');
            localStorage.removeItem('jarvis_music_current_time');
            pendingSeekTime = null;
            if (playIcon) playIcon.className = 'fa-solid fa-play';
            if (musicDisc) musicDisc.classList.remove('spinning');

            if (state.musicAutoplay) {
                await playNextTrack();
            }
        });
    }

    if (musicSeekBar) {
        musicSeekBar.addEventListener('input', () => {
            const dur = browserAudioPlayer.duration || 0;
            if (dur > 0) {
                const targetTime = (musicSeekBar.value / 100) * dur;
                browserAudioPlayer.currentTime = targetTime;
                localStorage.setItem('jarvis_music_current_time', targetTime.toFixed(1));
            }
        });
    }

    // Volume & Mute Controls with Dragger Popover
    function updateVolumeUI(vol, isMuted) {
        if (musicVolumeSlider) {
            musicVolumeSlider.value = vol;
        }
        if (volumePctDisplay) {
            if (isMuted || vol === 0) {
                volumePctDisplay.textContent = 'MUTED';
                volumePctDisplay.classList.add('muted');
            } else {
                volumePctDisplay.textContent = `${Math.round(vol * 100)}%`;
                volumePctDisplay.classList.remove('muted');
            }
        }

        let iconClass = 'fa-solid fa-volume-high';
        if (isMuted || vol === 0) {
            iconClass = 'fa-solid fa-volume-xmark';
        } else if (vol < 0.4) {
            iconClass = 'fa-solid fa-volume-low';
        }

        if (volumeIcon) volumeIcon.className = iconClass;
        if (popoverVolumeIcon) popoverVolumeIcon.className = iconClass;

        const mmVolumeIcon = document.getElementById('mm-volume-icon');
        const mmVolumeSlider = document.getElementById('mm-volume-slider');
        if (mmVolumeIcon) mmVolumeIcon.className = iconClass;
        if (mmVolumeSlider && Math.abs(parseFloat(mmVolumeSlider.value) - vol) > 0.01) {
            mmVolumeSlider.value = vol;
        }
    }

    if (musicVolumeBtn && musicVolumeBox) {
        musicVolumeBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            const isOpen = musicVolumeBox.classList.toggle('open');
            musicVolumeBtn.setAttribute('aria-expanded', isOpen.toString());
        });
    }

    if (volumePopover) {
        volumePopover.addEventListener('click', (e) => {
            e.stopPropagation();
        });
    }

    // Close volume popover when clicking outside or pressing Escape
    document.addEventListener('click', (e) => {
        if (musicVolumeBox && musicVolumeBox.classList.contains('open')) {
            if (!musicVolumeBox.contains(e.target)) {
                musicVolumeBox.classList.remove('open');
                if (musicVolumeBtn) musicVolumeBtn.setAttribute('aria-expanded', 'false');
            }
        }
    });

    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && musicVolumeBox && musicVolumeBox.classList.contains('open')) {
            musicVolumeBox.classList.remove('open');
            if (musicVolumeBtn) musicVolumeBtn.setAttribute('aria-expanded', 'false');
        }
    });

    if (musicVolumeSlider) {
        musicVolumeSlider.addEventListener('input', () => {
            const vol = parseFloat(musicVolumeSlider.value);
            if (browserAudioPlayer) {
                browserAudioPlayer.volume = vol;
                if (vol > 0 && browserAudioPlayer.muted) {
                    browserAudioPlayer.muted = false;
                    localStorage.setItem('jarvis_music_muted', 'false');
                }
            }
            localStorage.setItem('jarvis_music_volume', vol);
            updateVolumeUI(vol, browserAudioPlayer ? browserAudioPlayer.muted : false);
        });
    }

    if (musicMuteBtn) {
        musicMuteBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            if (browserAudioPlayer) {
                browserAudioPlayer.muted = !browserAudioPlayer.muted;
                localStorage.setItem('jarvis_music_muted', browserAudioPlayer.muted);
                updateVolumeUI(browserAudioPlayer.volume, browserAudioPlayer.muted);
            }
        });
    }

    // Save exact music state before window unload / refresh
    window.addEventListener('beforeunload', () => {
        if (browserAudioPlayer && browserAudioPlayer.currentTime > 0.5 && pendingSeekTime === null) {
            localStorage.setItem('jarvis_music_current_time', browserAudioPlayer.currentTime.toFixed(1));
            localStorage.setItem('jarvis_music_was_playing', (!browserAudioPlayer.paused && !browserAudioPlayer.ended).toString());
        }
    });

    // Restore Music Player State from LocalStorage
    function restoreMusicPlayerState() {
        // 1. Restore Volume & Mute
        const savedVol = localStorage.getItem('jarvis_music_volume');
        let initialVol = 0.85;
        if (savedVol !== null && !isNaN(parseFloat(savedVol))) {
            initialVol = parseFloat(savedVol);
        }
        if (browserAudioPlayer) {
            browserAudioPlayer.volume = initialVol;
        }

        const savedMute = localStorage.getItem('jarvis_music_muted') === 'true';
        if (savedMute && browserAudioPlayer) {
            browserAudioPlayer.muted = true;
        }
        updateVolumeUI(initialVol, savedMute);

        // 2. Restore Track Information, Position & Audio Element
        if (state.currentTrackData) {
            const track = state.currentTrackData;
            currentTrackName.textContent = cleanMusicTitle(track.title || 'Saved Track');
            if (currentTrackSource) {
                currentTrackSource.textContent = `${track.artist || 'Universal Stream'} â€¢ ${track.duration ? formatAudioTime(track.duration) : 'Ready to Play'}`;
            }
            if (trackTotalDuration && track.duration) {
                trackTotalDuration.textContent = formatAudioTime(track.duration);
            }
            if (track.thumbnail && musicDisc) {
                musicDisc.style.backgroundImage = `url('${track.thumbnail}')`;
                musicDisc.innerHTML = '';
            }

            const savedTime = parseFloat(localStorage.getItem('jarvis_music_current_time') || '0');
            const wasPlaying = localStorage.getItem('jarvis_music_was_playing') === 'true';

            if (savedTime > 0) {
                pendingSeekTime = savedTime;
                if (trackCurrentTime) trackCurrentTime.textContent = formatAudioTime(savedTime);
                const trackDur = track.duration || 0;
                if (trackDur > 0 && musicSeekBar) {
                    musicSeekBar.value = (savedTime / trackDur) * 100;
                }
            }

            if (track.stream_url && browserAudioPlayer) {
                browserAudioPlayer.src = track.stream_url;

                const applySeekPosition = () => {
                    if (pendingSeekTime !== null && pendingSeekTime > 0) {
                        try {
                            browserAudioPlayer.currentTime = pendingSeekTime;
                        } catch (e) { }
                    }
                };

                browserAudioPlayer.addEventListener('loadedmetadata', applySeekPosition);
                browserAudioPlayer.addEventListener('canplay', applySeekPosition);
                browserAudioPlayer.addEventListener('loadeddata', applySeekPosition);

                // If music was playing before refresh, resume playing automatically from that exact second
                if (wasPlaying) {
                    const resumePlayback = () => {
                        applySeekPosition();
                        const playPromise = browserAudioPlayer.play();
                        if (playPromise !== undefined) {
                            playPromise.then(() => {
                                state.isPlayingAudio = true;
                                if (playIcon) playIcon.className = 'fa-solid fa-pause';
                                if (musicDisc) musicDisc.classList.add('spinning');
                            }).catch(err => {
                                console.log('Autoplay on refresh waiting for user interaction:', err);
                            });
                        }
                    };

                    browserAudioPlayer.addEventListener('canplay', resumePlayback, { once: true });

                    // Fallback to resume on first click if browser audio policy prevents instant autoplay without gesture
                    const onFirstUserGesture = () => {
                        if (!state.isPlayingAudio && localStorage.getItem('jarvis_music_was_playing') === 'true') {
                            resumePlayback();
                        }
                    };
                    document.addEventListener('click', onFirstUserGesture, { once: true });
                }
            }
        }
    }
    restoreMusicPlayerState();

    // --- 7. Modals (Email & Commands Guide) ---
    quickEmailBtn.addEventListener('click', () => emailModal.classList.add('active'));
    emailCloseBtn.addEventListener('click', () => emailModal.classList.remove('active'));
    emailCancelBtn.addEventListener('click', () => emailModal.classList.remove('active'));

    emailForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const to = document.getElementById('email-to').value.trim();
        const subject = document.getElementById('email-subject').value.trim();
        const content = document.getElementById('email-content').value.trim();

        if (!to || !content) return;

        const sendBtn = document.getElementById('email-send-btn');
        sendBtn.disabled = true;
        sendBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> SENDING...';

        try {
            const res = await fetch('/api/email/send', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ to, subject, content })
            });
            const data = await res.json();
            if (data.success) {
                appendMessage('JARVIS', `Email successfully transmitted to ${to}.`);
                emailModal.classList.remove('active');
                emailForm.reset();
            } else {
                alert(`Email Error: ${data.error || 'Check SMTP configuration.'}`);
            }
        } catch (err) {
            alert(`Failed to send email: ${err.message}`);
        } finally {
            sendBtn.disabled = false;
            sendBtn.innerHTML = '<i class="fa-solid fa-paper-plane"></i> TRANSMIT EMAIL';
        }
    });

    helpModalBtn.addEventListener('click', () => helpModal.classList.add('active'));
    helpCloseBtn.addEventListener('click', () => helpModal.classList.remove('active'));

    // --- 8. Voice & Language Matrix Modal Controller ---
    function syncVoiceUI() {
        if (langEnBtn && langHiBtn) {
            langEnBtn.classList.toggle('active', voiceSettings.lang === 'en');
            langHiBtn.classList.toggle('active', voiceSettings.lang === 'hi');
        }
        if (genderMaleBtn && genderFemaleBtn) {
            genderMaleBtn.classList.toggle('active', voiceSettings.gender === 'male');
            genderFemaleBtn.classList.toggle('active', voiceSettings.gender === 'female');
        }
        if (voiceRateSlider && rateValLabel) {
            voiceRateSlider.value = voiceSettings.rate;
            rateValLabel.textContent = `${voiceSettings.rate.toFixed(2)}x`;
        }
        if (voicePitchSlider && pitchValLabel) {
            voicePitchSlider.value = voiceSettings.pitch;
            pitchValLabel.textContent = `${voiceSettings.pitch.toFixed(2)}x`;
        }
        updatePersonaLabel();
        populateVoiceDropdown();

        // Sync speech recognition language
        if (recognition) {
            recognition.lang = voiceSettings.lang === 'hi' ? 'hi-IN' : 'en-IN';
        }
    }

    if (voiceSettingsBtn) {
        voiceSettingsBtn.addEventListener('click', () => {
            syncVoiceUI();
            voiceSettingsModal.classList.add('active');
        });
    }

    if (voiceModalCloseBtn) {
        voiceModalCloseBtn.addEventListener('click', () => voiceSettingsModal.classList.remove('active'));
    }

    if (langEnBtn) {
        langEnBtn.addEventListener('click', () => {
            voiceSettings.lang = 'en';
            voiceSettings.selectedVoiceURI = '';
            localStorage.setItem('jarvis_voice_lang', 'en');
            syncVoiceUI();
            updatePersonaLabel();
        });
    }

    if (langHiBtn) {
        langHiBtn.addEventListener('click', () => {
            voiceSettings.lang = 'hi';
            voiceSettings.selectedVoiceURI = '';
            localStorage.setItem('jarvis_voice_lang', 'hi');
            syncVoiceUI();
            updatePersonaLabel();
        });
    }

    if (genderMaleBtn) {
        genderMaleBtn.addEventListener('click', () => {
            voiceSettings.gender = 'male';
            voiceSettings.selectedVoiceURI = '';
            localStorage.setItem('jarvis_voice_gender', 'male');
            syncVoiceUI();
            updatePersonaLabel();
        });
    }

    if (genderFemaleBtn) {
        genderFemaleBtn.addEventListener('click', () => {
            voiceSettings.gender = 'female';
            voiceSettings.selectedVoiceURI = '';
            localStorage.setItem('jarvis_voice_gender', 'female');
            syncVoiceUI();
            updatePersonaLabel();
        });
    }

    if (voiceSelectDropdown) {
        voiceSelectDropdown.addEventListener('change', () => {
            voiceSettings.selectedVoiceURI = voiceSelectDropdown.value;
        });
    }

    if (voiceRateSlider && rateValLabel) {
        voiceRateSlider.addEventListener('input', () => {
            voiceSettings.rate = parseFloat(voiceRateSlider.value);
            rateValLabel.textContent = `${voiceSettings.rate.toFixed(2)}x`;
        });
    }

    if (voicePitchSlider && pitchValLabel) {
        voicePitchSlider.addEventListener('input', () => {
            voiceSettings.pitch = parseFloat(voicePitchSlider.value);
            pitchValLabel.textContent = `${voiceSettings.pitch.toFixed(2)}x`;
        });
    }

        // LLM Model Dropdown Controller
    const llmModelDropdown = document.getElementById('llm-model-dropdown');
    async function loadLLMModel() {
        try {
            const res = await fetch('/api/model');
            if (res.ok) {
                const data = await res.json();
                if (llmModelDropdown && data.models) {
                    llmModelDropdown.innerHTML = '';
                    data.models.forEach(m => {
                        const opt = document.createElement('option');
                        opt.value = m.id;
                        opt.textContent = m.name;
                        if (m.id === data.current_model) opt.selected = true;
                        llmModelDropdown.appendChild(opt);
                    });
                    if (data.current_model) {
                        llmModelDropdown.value = data.current_model;
                    }
                }
            }
        } catch (e) {
            console.warn('Could not load LLM models:', e);
        }
    }
    loadLLMModel();

    if (llmModelDropdown) {
        llmModelDropdown.addEventListener('change', () => {
            const selectedModel = llmModelDropdown.value;
            if (selectedModel) {
                fetch('/api/model', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ model: selectedModel })
                }).then(r => r.json()).then(data => {
                    console.log('AI language model switched to:', data.current_model || selectedModel);
                }).catch(e => console.warn('Model change error:', e));
            }
        });
    }

    if (testVoiceBtn) {
        testVoiceBtn.addEventListener('click', () => {
            let testText = "";
            if (voiceSettings.lang === 'hi') {
                testText = voiceSettings.gender === 'male'
                    ? "नमस्ते सर, मैं जार्विस हूँ। हिंदी और अंग्रेज़ी वॉइस मॉडल सक्रिय है।"
                    : "नमस्ते! मैं फ्राइडे हूँ। मैं आपकी सहायता के लिए पूरी तरह तैयार हूँ।";
            } else {
                testText = voiceSettings.gender === 'male'
                    ? "Greetings, Sir. Jarvis neural voice matrix is online and fully operational."
                    : "Hello! Friday neural assistant voice is active and ready to assist you.";
            }
            speakText(testText);
        });
    }

        if (saveVoiceBtn) {
        saveVoiceBtn.addEventListener('click', () => {
            localStorage.setItem('jarvis_voice_lang', voiceSettings.lang);
            localStorage.setItem('jarvis_voice_gender', voiceSettings.gender);
            localStorage.setItem('jarvis_voice_rate', voiceSettings.rate);
            localStorage.setItem('jarvis_voice_pitch', voiceSettings.pitch);
            localStorage.setItem('jarvis_voice_uri', voiceSettings.selectedVoiceURI);

            if (llmModelDropdown && llmModelDropdown.value) {
                fetch('/api/model', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ model: llmModelDropdown.value })
                }).catch(e => console.warn('Error saving LLM model:', e));
            }

            updatePersonaLabel();
            voiceSettingsModal.classList.remove('active');

            const confirmMsg = voiceSettings.lang === 'hi'
                ? "वॉइस एवं एआई मॉडल सेटिंग्स सफलतापूर्वक सेव हो गई हैं।"
                : "Voice and AI language model settings saved successfully.";
            speakText(confirmMsg);
        });
    }

    // =========================================================
    // 3D IMMERSIVE MUSIC MODE VISUALIZER CONTROLLER
    // =========================================================
    const musicModeScreen = document.getElementById('music-mode-screen');
    const headerMusicModeBtn = document.getElementById('header-music-mode-btn');
    const exitMusicModeBtn = document.getElementById('exit-music-mode-btn');
    const mm3dCanvas = document.getElementById('music-3d-canvas');
    const mm3dCtx = mm3dCanvas ? mm3dCanvas.getContext('2d') : null;

    // 3D Screen Track Meta & Art Elements
    const mmTrackTitle = document.getElementById('mm-track-title');
    const mmTrackArtist = document.getElementById('mm-track-artist');
    const mmSourceBadge = document.getElementById('mm-source-badge');
    const mmArtDisc = document.getElementById('mm-art-disc');
    const mmCurrentTime = document.getElementById('mm-current-time');
    const mmTotalTime = document.getElementById('mm-total-time');
    const mmSeekBar = document.getElementById('mm-seek-bar');
    const mmPlayBtn = document.getElementById('mm-play-btn');
    const mmPlayIcon = document.getElementById('mm-play-icon');
    const mmPrevBtn = document.getElementById('mm-prev-btn');
    const mmNextBtn = document.getElementById('mm-next-btn');
    const mmRewindBtn = document.getElementById('mm-rewind-btn');
    const mmForwardBtn = document.getElementById('mm-forward-btn');
    const mmAutoplayBtn = document.getElementById('mm-autoplay-btn');
    const mmTasteTriggerBtn = document.getElementById('mm-taste-trigger-btn');
    const mmVolumeSlider = document.getElementById('mm-volume-slider');
    const mmMuteBtn = document.getElementById('mm-mute-btn');
    const mmVolumeIcon = document.getElementById('mm-volume-icon');
    const mmDrawer = document.getElementById('mm-drawer');
    const mmToggleDrawerBtn = document.getElementById('mm-toggle-drawer-btn');
    const mmDrawerCloseBtn = document.getElementById('mm-drawer-close-btn');
    const mmQueueList = document.getElementById('mm-queue-list');
    const mmLocalList = document.getElementById('mm-local-list');

    let isMusicModeActive = false;
    let current3DPreset = 'sphere';
    let anim3DFrameId = null;
    let autoMorphInterval = null;
    let angle3DX = 0;
    let angle3DY = 0;
    let angle3DZ = 0;

    // Fibonacci Sphere Particle Array
    const NUM_SPHERE_POINTS = 160;
    const spherePoints = [];
    for (let i = 0; i < NUM_SPHERE_POINTS; i++) {
        const phi = Math.acos(1 - (2 * (i + 0.5)) / NUM_SPHERE_POINTS);
        const theta = Math.PI * (1 + Math.sqrt(5)) * i;
        spherePoints.push({
            x: Math.sin(phi) * Math.cos(theta),
            y: Math.sin(phi) * Math.sin(theta),
            z: Math.cos(phi),
            origR: 200 + Math.random() * 20
        });
    }

    // Warp Tunnel Rings Array (Reduced to 10 spaced rings to avoid illusion/strobing)
    const NUM_TUNNEL_RINGS = 10;
    const tunnelRings = [];
    for (let i = 0; i < NUM_TUNNEL_RINGS; i++) {
        tunnelRings.push({
            z: (i / NUM_TUNNEL_RINGS) * 800,
            rotation: i * 0.12
        });
    }

    function resize3DCanvas() {
        if (!mm3dCanvas) return;
        mm3dCanvas.width = window.innerWidth;
        mm3dCanvas.height = window.innerHeight;
    }
    window.addEventListener('resize', resize3DCanvas);

    function syncMusicModeTrackInfo() {
        if (!state.currentTrackData) {
            if (mmTrackTitle) mmTrackTitle.textContent = 'NO TRACK PLAYING';
            if (mmTrackArtist) mmTrackArtist.textContent = 'Use search or voice to start music';
            if (mmSourceBadge) mmSourceBadge.style.display = 'none';
            if (currentTrackBadge) currentTrackBadge.style.display = 'none';
            if (mmArtDisc) {
                mmArtDisc.style.backgroundImage = 'none';
                mmArtDisc.innerHTML = '<i class="fa-solid fa-music"></i>';
                mmArtDisc.classList.remove('spinning');
            }
            if (mmAutoplayBtn) {
                mmAutoplayBtn.classList.toggle('active', !!state.musicAutoplay);
            }
            if (mmTasteTriggerBtn) {
                const isForYou = !!(mmDrawer && mmDrawer.classList.contains('open') && document.getElementById('mm-tab-foryou-content')?.classList.contains('active'));
                mmTasteTriggerBtn.classList.toggle('active', isForYou);
            }
            return;
        }

        const provider = getProviderBadgeInfo(state.currentTrackData.source);
        if (mmTrackTitle) mmTrackTitle.textContent = cleanMusicTitle(state.currentTrackData.title);
        if (mmTrackArtist) mmTrackArtist.textContent = `${state.currentTrackData.artist || 'Universal Audio Stream'} • ${provider.label}`;
        if (mmSourceBadge) {
            mmSourceBadge.className = `mm-source-badge ${provider.className}`;
            mmSourceBadge.innerHTML = `<i class="${provider.icon}"></i> ${provider.name}`;
            mmSourceBadge.style.display = 'inline-flex';
        }
        if (currentTrackBadge) {
            currentTrackBadge.className = `track-source-badge ${provider.className}`;
            currentTrackBadge.innerHTML = `<i class="${provider.icon}"></i> ${provider.name}`;
            currentTrackBadge.style.display = 'inline-flex';
        }

        if (mmArtDisc) {
            if (state.currentTrackData.thumbnail) {
                mmArtDisc.style.backgroundImage = `url('${state.currentTrackData.thumbnail}')`;
                mmArtDisc.innerHTML = '';
            } else {
                mmArtDisc.style.backgroundImage = 'none';
                mmArtDisc.innerHTML = '<i class="fa-solid fa-compact-disc"></i>';
            }
            if (state.isPlayingAudio) {
                mmArtDisc.classList.add('spinning');
            } else {
                mmArtDisc.classList.remove('spinning');
            }
        }

        if (mmPlayIcon) {
            mmPlayIcon.className = state.isPlayingAudio ? 'fa-solid fa-pause' : 'fa-solid fa-play';
        }
        if (mmAutoplayBtn) {
            mmAutoplayBtn.classList.toggle('active', !!state.musicAutoplay);
        }
        if (mmTasteTriggerBtn) {
            const isForYou = !!(mmDrawer && mmDrawer.classList.contains('open') && document.getElementById('mm-tab-foryou-content')?.classList.contains('active'));
            mmTasteTriggerBtn.classList.toggle('active', isForYou);
        }

        if (browserAudioPlayer) {
            const cur = browserAudioPlayer.currentTime || 0;
            const dur = browserAudioPlayer.duration || (state.currentTrackData?.duration || 0);
            if (mmCurrentTime) mmCurrentTime.textContent = formatAudioTime(cur);
            if (mmTotalTime && dur > 0) mmTotalTime.textContent = formatAudioTime(dur);
            if (mmSeekBar && dur > 0) mmSeekBar.value = (cur / dur) * 100;
        }

        if (isMusicModeActive) {
            populateDrawerQueue();
        }
    }

    // =========================================================
    // AI GENERATIVE 3D AUDIO DESIGN ENGINE & AUTO-MORPH MATRIX
    // =========================================================
    const GENERATIVE_PALETTES = [
        {
            name: 'CYBERPUNK NEON',
            primary: 'rgba(0, 240, 255, ',
            secondary: 'rgba(255, 0, 128, ',
            accent: 'rgba(168, 85, 247, ',
            glow: '#00f0ff',
            glow2: '#ff007f'
        },
        {
            name: 'SOLAR PLASMA',
            primary: 'rgba(255, 170, 0, ',
            secondary: 'rgba(255, 51, 102, ',
            accent: 'rgba(255, 230, 0, ',
            glow: '#ffaa00',
            glow2: '#ff3366'
        },
        {
            name: 'MATRIX QUANTUM',
            primary: 'rgba(0, 255, 136, ',
            secondary: 'rgba(0, 240, 255, ',
            accent: 'rgba(57, 255, 20, ',
            glow: '#00ff88',
            glow2: '#00f0ff'
        },
        {
            name: 'AURORA BOREALIS',
            primary: 'rgba(0, 255, 204, ',
            secondary: 'rgba(181, 23, 158, ',
            accent: 'rgba(67, 97, 238, ',
            glow: '#00ffcc',
            glow2: '#b5179e'
        },
        {
            name: 'ELECTRIC SUNSET',
            primary: 'rgba(255, 67, 101, ',
            secondary: 'rgba(255, 190, 11, ',
            accent: 'rgba(255, 0, 110, ',
            glow: '#ff4365',
            glow2: '#ffbe0b'
        },
        {
            name: 'DEEP SPACE PULSAR',
            primary: 'rgba(123, 44, 191, ',
            secondary: 'rgba(72, 202, 228, ',
            accent: 'rgba(247, 37, 133, ',
            glow: '#7b2cbf',
            glow2: '#48cae4'
        },
        {
            name: 'HYPER RAINBOW',
            isRainbow: true,
            primary: 'hsla(',
            glow: '#00f0ff',
            glow2: '#ff00ff'
        }
    ];

    const GENERATIVE_ARCHITECTURES = [
        { type: 'torus_knot', title: 'QUANTUM TORUS KNOT VORTEX' },
        { type: 'galaxy_spiral', title: 'COSMIC HARMONIC GALAXY' },
        { type: 'dna_helix', title: 'NEURAL DOUBLE-HELIX DNA' },
        { type: 'quantum_crystal', title: 'POLYHEDRAL FREQUENCY CRYSTAL' },
        { type: 'pulsar_rings', title: 'CONCENTRIC HYPER-PULSAR' }
    ];

    let activeGenDesign = {
        archIndex: 0,
        architecture: 'torus_knot',
        title: 'QUANTUM TORUS KNOT VORTEX',
        palette: GENERATIVE_PALETTES[0],
        points: [],
        lines: [],
        p: 3,
        q: 7,
        arms: 4,
        rotSpeedX: 0.01,
        rotSpeedY: 0.015,
        rotSpeedZ: 0.008,
        knotRadius: 155,
        tubeRadius: 55
    };

    const mmRandomDesignBtn = document.getElementById('mm-random-design-btn');
    const mmGenerativePresetBtn = document.getElementById('mm-generative-preset-btn');

    function buildGenerativeGeometry() {
        const type = activeGenDesign.architecture;
        const pts = [];
        const lines = [];

        if (type === 'torus_knot') {
            const p = activeGenDesign.p || 3;
            const q = activeGenDesign.q || 7;
            const count = 180;
            for (let i = 0; i < count; i++) {
                const u = (i / count) * Math.PI * 2 * p;
                const r = activeGenDesign.knotRadius + activeGenDesign.tubeRadius * Math.cos(q * u / p);
                const x = r * Math.cos(u);
                const y = r * Math.sin(u);
                const z = -activeGenDesign.tubeRadius * Math.sin(q * u / p) * 1.5;
                pts.push({ x, y, z, phase: i / count });
            }
        } else if (type === 'galaxy_spiral') {
            const arms = activeGenDesign.arms || 4;
            const totalParticles = 200;
            for (let i = 0; i < totalParticles; i++) {
                const arm = i % arms;
                const dist = Math.pow(Math.random(), 0.6) * 220 + 20;
                const angle = (arm * (Math.PI * 2 / arms)) + (dist * 0.035) + (Math.random() - 0.5) * 0.35;
                const x = Math.cos(angle) * dist;
                const y = (Math.random() - 0.5) * 30 * (1 - dist / 250);
                const z = Math.sin(angle) * dist;
                pts.push({ x, y, z, origDist: dist, arm, seed: Math.random() });
            }
        } else if (type === 'dna_helix') {
            const count = 46;
            for (let i = 0; i < count; i++) {
                const theta = (i / count) * Math.PI * 8;
                const y = (i - count / 2) * 8.5;
                const r = 95;
                const x1 = Math.cos(theta) * r;
                const z1 = Math.sin(theta) * r;
                const x2 = Math.cos(theta + Math.PI) * r;
                const z2 = Math.sin(theta + Math.PI) * r;
                pts.push({ x: x1, y, z: z1, strand: 1, idx: i });
                pts.push({ x: x2, y, z: z2, strand: 2, idx: i });
            }
        } else if (type === 'quantum_crystal') {
            const phi = (1 + Math.sqrt(5)) / 2;
            const r = 110;
            const baseVerts = [
                [-1, phi, 0], [1, phi, 0], [-1, -phi, 0], [1, -phi, 0],
                [0, -1, phi], [0, 1, phi], [0, -1, -phi], [0, 1, -phi],
                [phi, 0, -1], [phi, 0, 1], [-phi, 0, -1], [-phi, 0, 1]
            ];
            baseVerts.forEach((v, i) => {
                const mag = Math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]);
                pts.push({ x: (v[0] / mag) * r, y: (v[1] / mag) * r, z: (v[2] / mag) * r, idx: i, outer: false });
            });
            baseVerts.forEach((v, i) => {
                const mag = Math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]);
                pts.push({ x: (v[0] / mag) * (r * 1.75), y: (v[1] / mag) * (r * 1.75), z: (v[2] / mag) * (r * 1.75), idx: i + 12, outer: true, parentIdx: i });
            });
        } else if (type === 'pulsar_rings') {
            const numRings = 12;
            for (let r = 0; r < numRings; r++) {
                pts.push({ z: r * 65, sides: 6 + (r % 3 === 0 ? 2 : 0), radius: 180, rot: r * 0.3 });
            }
        }

        activeGenDesign.points = pts;
        activeGenDesign.lines = lines;
    }

    const mmDesignBadge = document.getElementById('mm-design-badge');
    const mmDesignName = document.getElementById('mm-design-name');

    function updateDesignBadgeUI(show = true) {
        if (mmDesignBadge) {
            if (show) {
                mmDesignBadge.style.display = 'inline-flex';
                if (mmDesignName) {
                    mmDesignName.textContent = `${activeGenDesign.title.split(' ')[0]} ${activeGenDesign.title.split(' ')[1] || ''} â€¢ ${activeGenDesign.palette.name}`;
                }
            } else {
                mmDesignBadge.style.display = 'none';
            }
        }
    }

    function generateNew3DDesign(isManual = false) {
        const nextArchIdx = (activeGenDesign.archIndex + 1 + Math.floor(Math.random() * (GENERATIVE_ARCHITECTURES.length - 1))) % GENERATIVE_ARCHITECTURES.length;
        activeGenDesign.archIndex = nextArchIdx;
        const arch = GENERATIVE_ARCHITECTURES[nextArchIdx];
        activeGenDesign.architecture = arch.type;
        activeGenDesign.title = arch.title;

        const palIdx = Math.floor(Math.random() * GENERATIVE_PALETTES.length);
        activeGenDesign.palette = GENERATIVE_PALETTES[palIdx];

        const pValues = [2, 3, 4, 5];
        const qValues = [3, 5, 7, 9];
        activeGenDesign.p = pValues[Math.floor(Math.random() * pValues.length)];
        activeGenDesign.q = qValues[Math.floor(Math.random() * qValues.length)];
        activeGenDesign.arms = 3 + Math.floor(Math.random() * 4);
        activeGenDesign.knotRadius = 140 + Math.random() * 45;
        activeGenDesign.tubeRadius = 45 + Math.random() * 25;

        buildGenerativeGeometry();
        updateDesignBadgeUI(true);

        if (isManual) {
            document.querySelectorAll('.mm-preset-btn').forEach(b => b.classList.remove('active'));
            if (mmGenerativePresetBtn) mmGenerativePresetBtn.classList.add('active');
            current3DPreset = 'generative';
            startGenerativeAutoCycle();
        }
    }

    let generativeAutoCycleTimer = null;
    function startGenerativeAutoCycle() {
        if (generativeAutoCycleTimer) clearInterval(generativeAutoCycleTimer);
        generativeAutoCycleTimer = setInterval(() => {
            if (current3DPreset === 'generative' && isMusicModeActive) {
                generateNew3DDesign(false);
            }
        }, 10000); // Plays each new design for a full 10 seconds
    }

    // Initialize base generative geometry
    buildGenerativeGeometry();

    // Active sub-preset for AUTO-MORPH mode (always has a reliable state!)
    let activeMorphSubPreset = 'sphere';
    let morphSequenceIndex = 0;
    const MORPH_SEQUENCE = ['sphere', 'tunnel', 'wave', 'generative'];

    function startAutoMorphCycle() {
        if (autoMorphInterval) clearInterval(autoMorphInterval);
        morphSequenceIndex = 0;
        activeMorphSubPreset = MORPH_SEQUENCE[0]; // Start immediately with sphere
        updateDesignBadgeUI(false);

        autoMorphInterval = setInterval(() => {
            if (current3DPreset === 'morph' && isMusicModeActive) {
                morphSequenceIndex = (morphSequenceIndex + 1) % MORPH_SEQUENCE.length;
                activeMorphSubPreset = MORPH_SEQUENCE[morphSequenceIndex];
                if (activeMorphSubPreset === 'generative') {
                    generateNew3DDesign(false);
                    updateDesignBadgeUI(true);
                } else {
                    updateDesignBadgeUI(false);
                }
            }
        }, 10000); // Smoothly plays each mode for a full 10 seconds
    }

    // 3D Rendering Engine
    function render3DVisualizer() {
        if (!mm3dCtx || !isMusicModeActive) return;
        const w = mm3dCanvas.width;
        const h = mm3dCanvas.height;

        // Perfectly lock 3D Visualizer coordinate center to the center of the Vinyl Disc
        let cx = w / 2;
        let cy = h / 2;
        if (mmArtDisc) {
            const rect = mmArtDisc.getBoundingClientRect();
            if (rect.width > 0 && rect.height > 0) {
                cx = rect.left + rect.width / 2;
                cy = rect.top + rect.height / 2;
            }
        }

        mm3dCtx.fillStyle = 'rgba(4, 8, 20, 0.28)';
        mm3dCtx.fillRect(0, 0, w, h);

        const isPlaying = state.isPlayingAudio;
        const beatPulsing = isPlaying ? Math.sin(Date.now() * 0.003) * 12 : 0;

        angle3DX += isPlaying ? 0.003 : 0.0015;
        angle3DY += isPlaying ? 0.005 : 0.0025;
        angle3DZ += isPlaying ? 0.002 : 0.001;

        const fov = 450;

        // Resolve active rendering preset (auto-morph uses activeMorphSubPreset)
        const activePreset = current3DPreset === 'morph' ? activeMorphSubPreset : current3DPreset;

        if (activePreset === 'sphere') {
            // Preset 1: Original 3D Fibonacci Quantum Hologram Sphere
            const rad = 180 + beatPulsing;
            const projected = [];

            spherePoints.forEach(pt => {
                let x1 = pt.x * rad;
                let y1 = pt.y * rad;
                let z1 = pt.z * rad;

                let y2 = y1 * Math.cos(angle3DX) - z1 * Math.sin(angle3DX);
                let z2 = y1 * Math.sin(angle3DX) + z1 * Math.cos(angle3DX);
                let x3 = x1 * Math.cos(angle3DY) + z2 * Math.sin(angle3DY);
                let z3 = -x1 * Math.sin(angle3DY) + z2 * Math.cos(angle3DY);

                const scale = fov / (fov + z3 + 260);
                const px = cx + x3 * scale;
                const py = cy + y2 * scale;
                const alpha = Math.max(0.1, Math.min(1, (z3 + rad) / (2 * rad)));

                projected.push({ px, py, z: z3, alpha, scale });

                mm3dCtx.beginPath();
                mm3dCtx.arc(px, py, Math.max(1, 3 * scale), 0, Math.PI * 2);
                mm3dCtx.fillStyle = `rgba(0, 240, 255, ${alpha * 0.9})`;
                mm3dCtx.shadowColor = 'rgba(0, 240, 255, 0.8)';
                mm3dCtx.shadowBlur = 8 * scale;
                mm3dCtx.fill();
                mm3dCtx.shadowBlur = 0;
            });

            // Holographic Nearest Neighbor Connection Beams
            for (let i = 0; i < projected.length; i += 3) {
                for (let j = i + 1; j < projected.length; j += 6) {
                    const dx = projected[i].px - projected[j].px;
                    const dy = projected[i].py - projected[j].py;
                    const dist = Math.sqrt(dx * dx + dy * dy);
                    if (dist < 70) {
                        mm3dCtx.beginPath();
                        mm3dCtx.moveTo(projected[i].px, projected[i].py);
                        mm3dCtx.lineTo(projected[j].px, projected[j].py);
                        mm3dCtx.strokeStyle = `rgba(168, 85, 247, ${(1 - dist / 70) * 0.35})`;
                        mm3dCtx.lineWidth = 1;
                        mm3dCtx.stroke();
                    }
                }
            }
        } else if (activePreset === 'tunnel') {
            // Preset 2: Clean, Smooth 3D Hyperspace Warp Tunnel (Reduced & Non-Illusion)
            const speed = isPlaying ? 2.5 : 1.0;
            tunnelRings.forEach((ring, idx) => {
                ring.z -= speed;
                ring.rotation += 0.002; // Slow, subtle rotation to prevent spinning illusion
                if (ring.z <= 0) ring.z += 800;

                const scale = fov / (ring.z + 10);
                const r = (240 + beatPulsing * 2) * scale;
                const numVerts = 8; // Octagonal cyber rings

                mm3dCtx.save();
                mm3dCtx.translate(cx, cy);
                mm3dCtx.rotate(ring.rotation);

                mm3dCtx.beginPath();
                for (let v = 0; v < numVerts; v++) {
                    const theta = (v / numVerts) * Math.PI * 2;
                    const vx = Math.cos(theta) * r;
                    const vy = Math.sin(theta) * r;
                    if (v === 0) mm3dCtx.moveTo(vx, vy);
                    else mm3dCtx.lineTo(vx, vy);
                }
                mm3dCtx.closePath();

                const alpha = Math.min(1, (800 - ring.z) / 500);
                mm3dCtx.strokeStyle = idx % 2 === 0 ? `rgba(0, 240, 255, ${alpha * 0.65})` : `rgba(255, 51, 153, ${alpha * 0.65})`;
                mm3dCtx.lineWidth = Math.max(1, 2 * scale);
                mm3dCtx.shadowColor = idx % 2 === 0 ? 'rgba(0, 240, 255, 0.5)' : 'rgba(255, 51, 153, 0.5)';
                mm3dCtx.shadowBlur = 8;
                mm3dCtx.stroke();
                mm3dCtx.shadowBlur = 0;
                mm3dCtx.restore();
            });
        } else if (activePreset === 'wave') {
            // Preset 3: Original 3D Quantum Harmonic Terrain Matrix
            const cols = 20;
            const rows = 20;
            const spacing = 45;
            const time = Date.now() * 0.003;

            for (let r = 0; r < rows; r++) {
                mm3dCtx.beginPath();
                for (let c = 0; c < cols; c++) {
                    const wx = (c - cols / 2) * spacing;
                    const wz = (r - rows / 2) * spacing + 300;
                    const wy = Math.sin(c * 0.4 + time) * 35 + Math.cos(r * 0.4 + time) * 35 + (isPlaying ? Math.sin(time * 2 + c) * 20 : 0);

                    const scale = fov / (fov + wz);
                    const px = cx + wx * scale;
                    const py = cy + (wy + 120) * scale;

                    if (c === 0) mm3dCtx.moveTo(px, py);
                    else mm3dCtx.lineTo(px, py);
                }
                const alpha = 1 - r / rows;
                mm3dCtx.strokeStyle = `rgba(0, 240, 255, ${alpha * 0.65})`;
                mm3dCtx.lineWidth = 1.5;
                mm3dCtx.stroke();
            }
        } else if (activePreset === 'generative') {
            // Preset 4: AI Generative Procedural 3D Matrix
            const pal = activeGenDesign.palette;
            const time = Date.now() * 0.0008;
            const archType = activeGenDesign.architecture;

            function getPalColor(type, alpha = 1) {
                if (pal.isRainbow) {
                    const hue = (Date.now() * 0.015 + (type === 'sec' ? 120 : 0)) % 360;
                    return `hsla(${hue}, 100%, 65%, ${alpha})`;
                }
                if (type === 'sec') return `${pal.secondary}${alpha})`;
                return `${pal.primary}${alpha})`;
            }

            if (archType === 'torus_knot') {
                const projected = [];
                const pts = activeGenDesign.points;
                const rad = 1 + (isPlaying ? Math.sin(time * 2) * 0.08 : 0);

                pts.forEach(pt => {
                    let x1 = pt.x * rad;
                    let y1 = pt.y * rad;
                    let z1 = pt.z * rad;

                    let y2 = y1 * Math.cos(angle3DX) - z1 * Math.sin(angle3DX);
                    let z2 = y1 * Math.sin(angle3DX) + z1 * Math.cos(angle3DX);
                    let x3 = x1 * Math.cos(angle3DY) + z2 * Math.sin(angle3DY);
                    let z3 = -x1 * Math.sin(angle3DY) + z2 * Math.cos(angle3DY);

                    const scale = fov / (fov + z3 + 300);
                    const px = cx + x3 * scale;
                    const py = cy + y2 * scale;
                    const alpha = Math.max(0.15, Math.min(1, (z3 + 280) / 450));
                    projected.push({ px, py, z: z3, alpha, scale });
                });

                mm3dCtx.beginPath();
                for (let i = 0; i < projected.length; i++) {
                    const p = projected[i];
                    if (i === 0) mm3dCtx.moveTo(p.px, p.py);
                    else mm3dCtx.lineTo(p.px, p.py);
                }
                mm3dCtx.closePath();
                mm3dCtx.strokeStyle = getPalColor('prim', 0.85);
                mm3dCtx.lineWidth = 2.2;
                mm3dCtx.shadowColor = pal.glow;
                mm3dCtx.shadowBlur = 12;
                mm3dCtx.stroke();
                mm3dCtx.shadowBlur = 0;

                // Vertex nodes
                for (let i = 0; i < projected.length; i += 4) {
                    const p = projected[i];
                    mm3dCtx.beginPath();
                    mm3dCtx.arc(p.px, p.py, Math.max(1, 3 * p.scale), 0, Math.PI * 2);
                    mm3dCtx.fillStyle = getPalColor('sec', p.alpha);
                    mm3dCtx.fill();
                }
            } else if (archType === 'galaxy_spiral') {
                const pts = activeGenDesign.points;
                pts.forEach(pt => {
                    const angleOffset = time * (0.4 + 20 / (pt.origDist + 10));
                    const angle = (pt.arm * (Math.PI * 2 / 4)) + (pt.origDist * 0.035) + angleOffset;
                    const rad = pt.origDist + (isPlaying ? Math.sin(time * 2 + pt.arm) * 8 : 0);

                    const x1 = Math.cos(angle) * rad;
                    const y1 = pt.y + (isPlaying ? Math.sin(time * 3 + pt.origDist) * 6 : 0);
                    const z1 = Math.sin(angle) * rad;

                    let y2 = y1 * Math.cos(angle3DX * 0.6) - z1 * Math.sin(angle3DX * 0.6);
                    let z2 = y1 * Math.sin(angle3DX * 0.6) + z1 * Math.cos(angle3DX * 0.6);
                    let x3 = x1 * Math.cos(angle3DY) + z2 * Math.sin(angle3DY);
                    let z3 = -x1 * Math.sin(angle3DY) + z2 * Math.cos(angle3DY);

                    const scale = fov / (fov + z3 + 300);
                    const px = cx + x3 * scale;
                    const py = cy + y2 * scale;
                    const alpha = Math.max(0.15, Math.min(1, (z3 + 260) / 450));

                    mm3dCtx.beginPath();
                    mm3dCtx.arc(px, py, Math.max(1, 2.8 * scale), 0, Math.PI * 2);
                    mm3dCtx.fillStyle = pt.arm % 2 === 0 ? getPalColor('prim', alpha) : getPalColor('sec', alpha);
                    mm3dCtx.fill();
                });
            } else if (archType === 'dna_helix') {
                const pts = activeGenDesign.points;
                const count = pts.length / 2;
                const proj1 = [];
                const proj2 = [];

                for (let i = 0; i < count; i++) {
                    const p1 = pts[i * 2];
                    const p2 = pts[i * 2 + 1];

                    // Project strand 1
                    let y2_1 = p1.y * Math.cos(angle3DX) - p1.z * Math.sin(angle3DX);
                    let z2_1 = p1.y * Math.sin(angle3DX) + p1.z * Math.cos(angle3DX);
                    let x3_1 = p1.x * Math.cos(angle3DY) + z2_1 * Math.sin(angle3DY);
                    let z3_1 = -p1.x * Math.sin(angle3DY) + z2_1 * Math.cos(angle3DY);

                    const scale1 = fov / (fov + z3_1 + 300);
                    proj1.push({ px: cx + x3_1 * scale1, py: cy + y2_1 * scale1, scale: scale1 });

                    // Project strand 2
                    let y2_2 = p2.y * Math.cos(angle3DX) - p2.z * Math.sin(angle3DX);
                    let z2_2 = p2.y * Math.sin(angle3DX) + p2.z * Math.cos(angle3DX);
                    let x3_2 = p2.x * Math.cos(angle3DY) + z2_2 * Math.sin(angle3DY);
                    let z3_2 = -p2.x * Math.sin(angle3DY) + z2_2 * Math.cos(angle3DY);

                    const scale2 = fov / (fov + z3_2 + 300);
                    proj2.push({ px: cx + x3_2 * scale2, py: cy + y2_2 * scale2, scale: scale2 });

                    // Connecting base rungs
                    if (i % 2 === 0) {
                        mm3dCtx.beginPath();
                        mm3dCtx.moveTo(proj1[i].px, proj1[i].py);
                        mm3dCtx.lineTo(proj2[i].px, proj2[i].py);
                        mm3dCtx.strokeStyle = getPalColor('sec', 0.5);
                        mm3dCtx.lineWidth = 1.5;
                        mm3dCtx.stroke();
                    }
                }

                // Render continuous helical strands
                mm3dCtx.beginPath();
                for (let i = 0; i < count; i++) {
                    if (i === 0) mm3dCtx.moveTo(proj1[i].px, proj1[i].py);
                    else mm3dCtx.lineTo(proj1[i].px, proj1[i].py);
                }
                mm3dCtx.strokeStyle = getPalColor('prim', 0.85);
                mm3dCtx.lineWidth = 2.5;
                mm3dCtx.stroke();

                mm3dCtx.beginPath();
                for (let i = 0; i < count; i++) {
                    if (i === 0) mm3dCtx.moveTo(proj2[i].px, proj2[i].py);
                    else mm3dCtx.lineTo(proj2[i].px, proj2[i].py);
                }
                mm3dCtx.strokeStyle = getPalColor('sec', 0.85);
                mm3dCtx.lineWidth = 2.5;
                mm3dCtx.stroke();
            } else if (archType === 'quantum_crystal') {
                const pts = activeGenDesign.points;
                const proj = [];

                pts.forEach(pt => {
                    let y2 = pt.y * Math.cos(angle3DX) - pt.z * Math.sin(angle3DX);
                    let z2 = pt.y * Math.sin(angle3DX) + pt.z * Math.cos(angle3DX);
                    let x3 = pt.x * Math.cos(angle3DY) + z2 * Math.sin(angle3DY);
                    let z3 = -pt.x * Math.sin(angle3DY) + z2 * Math.cos(angle3DY);

                    const scale = fov / (fov + z3 + 300);
                    proj.push({ px: cx + x3 * scale, py: cy + y2 * scale, scale, outer: pt.outer });
                });

                // Crystal lattice edges
                for (let i = 0; i < proj.length; i++) {
                    for (let j = i + 1; j < proj.length; j++) {
                        const dx = proj[i].px - proj[j].px;
                        const dy = proj[i].py - proj[j].py;
                        const dist = Math.sqrt(dx * dx + dy * dy);
                        if (dist < 90) {
                            mm3dCtx.beginPath();
                            mm3dCtx.moveTo(proj[i].px, proj[i].py);
                            mm3dCtx.lineTo(proj[j].px, proj[j].py);
                            mm3dCtx.strokeStyle = proj[i].outer ? getPalColor('sec', 0.4) : getPalColor('prim', 0.6);
                            mm3dCtx.lineWidth = 1.2;
                            mm3dCtx.stroke();
                        }
                    }
                }

                // Crystal Nodes
                proj.forEach(p => {
                    mm3dCtx.beginPath();
                    mm3dCtx.arc(p.px, p.py, Math.max(1, 3.5 * p.scale), 0, Math.PI * 2);
                    mm3dCtx.fillStyle = p.outer ? getPalColor('sec', 0.9) : getPalColor('prim', 0.95);
                    mm3dCtx.shadowColor = pal.glow;
                    mm3dCtx.shadowBlur = 8;
                    mm3dCtx.fill();
                    mm3dCtx.shadowBlur = 0;
                });
            } else if (archType === 'pulsar_rings') {
                const pts = activeGenDesign.points;
                pts.forEach((ring, idx) => {
                    ring.z -= (isPlaying ? 3 : 1.2);
                    ring.rot += 0.005;
                    if (ring.z <= 0) ring.z += 750;

                    const scale = fov / (ring.z + 10);
                    const r = (ring.radius + beatPulsing * 2) * scale;
                    const sides = ring.sides;

                    mm3dCtx.save();
                    mm3dCtx.translate(cx, cy);
                    mm3dCtx.rotate(ring.rot);

                    mm3dCtx.beginPath();
                    for (let v = 0; v < sides; v++) {
                        const theta = (v / sides) * Math.PI * 2;
                        const vx = Math.cos(theta) * r;
                        const vy = Math.sin(theta) * r;
                        if (v === 0) mm3dCtx.moveTo(vx, vy);
                        else mm3dCtx.lineTo(vx, vy);
                    }
                    mm3dCtx.closePath();
                    const alpha = Math.min(1, (750 - ring.z) / 450);
                    mm3dCtx.strokeStyle = idx % 2 === 0 ? getPalColor('prim', alpha * 0.8) : getPalColor('sec', alpha * 0.8);
                    mm3dCtx.lineWidth = Math.max(1, 2.2 * scale);
                    mm3dCtx.shadowColor = pal.glow;
                    mm3dCtx.shadowBlur = 8;
                    mm3dCtx.stroke();
                    mm3dCtx.shadowBlur = 0;
                    mm3dCtx.restore();
                });
            }
        }

        anim3DFrameId = requestAnimationFrame(render3DVisualizer);
    }

    function ensureGenerativeUI() {
        const switcher = document.querySelector('.mm-preset-switcher');
        if (switcher && !document.getElementById('mm-generative-preset-btn')) {
            const morphBtn = switcher.querySelector('[data-preset="morph"]');
            const genBtn = document.createElement('button');
            genBtn.className = 'mm-preset-btn';
            genBtn.setAttribute('data-preset', 'generative');
            genBtn.id = 'mm-generative-preset-btn';
            genBtn.innerHTML = '<i class="fa-solid fa-wand-magic-sparkles"></i> AI GENERATIVE';
            genBtn.addEventListener('click', () => {
                document.querySelectorAll('.mm-preset-btn').forEach(b => b.classList.remove('active'));
                genBtn.classList.add('active');
                if (autoMorphInterval) { clearInterval(autoMorphInterval); autoMorphInterval = null; }
                current3DPreset = 'generative';
                generateNew3DDesign(false);
                startGenerativeAutoCycle();
            });
            if (morphBtn) switcher.insertBefore(genBtn, morphBtn);
            else switcher.appendChild(genBtn);
        }

        const topActions = document.querySelector('.mm-top-actions');
        if (topActions && !document.getElementById('mm-random-design-btn')) {
            const diceBtn = document.createElement('button');
            diceBtn.id = 'mm-random-design-btn';
            diceBtn.className = 'mm-action-btn gen-dice-btn';
            diceBtn.title = 'Generate Brand New Procedural 3D Shape & Colors';
            diceBtn.innerHTML = '<i class="fa-solid fa-dice-d20"></i> <span>NEW DESIGN</span>';
            diceBtn.addEventListener('click', () => generateNew3DDesign(true));
            topActions.insertBefore(diceBtn, topActions.firstChild);
        }
    }
    ensureGenerativeUI();

    function openMusicMode() {
        if (!musicModeScreen) return;
        ensureGenerativeUI();
        isMusicModeActive = true;
        musicModeScreen.classList.add('active');
        resize3DCanvas();
        if (mmAutoplayBtn) {
            mmAutoplayBtn.classList.toggle('active', !!state.musicAutoplay);
        }
        if (mmTasteTriggerBtn) {
            const isForYou = !!(mmDrawer && mmDrawer.classList.contains('open') && document.getElementById('mm-tab-foryou-content')?.classList.contains('active'));
            mmTasteTriggerBtn.classList.toggle('active', isForYou);
        }
        syncMusicModeTrackInfo();
        populateDrawerQueue();
        populateDrawerLocal();
        if (anim3DFrameId) cancelAnimationFrame(anim3DFrameId);
        render3DVisualizer();
    }

    function closeMusicMode() {
        if (!musicModeScreen) return;
        isMusicModeActive = false;
        musicModeScreen.classList.remove('active');
        if (mmDrawer) mmDrawer.classList.remove('open');
        if (mmTasteTriggerBtn) mmTasteTriggerBtn.classList.remove('active');
        if (anim3DFrameId) cancelAnimationFrame(anim3DFrameId);
        if (autoMorphInterval) {
            clearInterval(autoMorphInterval);
            autoMorphInterval = null;
        }
        if (generativeAutoCycleTimer) {
            clearInterval(generativeAutoCycleTimer);
            generativeAutoCycleTimer = null;
        }
    }

    // Preset Buttons (SPHERE, TUNNEL, WAVE MATRIX, AI GENERATIVE, AUTO-MORPH)
    document.querySelectorAll('.mm-preset-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.mm-preset-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            const preset = btn.getAttribute('data-preset');

            // Reset intervals
            if (autoMorphInterval) {
                clearInterval(autoMorphInterval);
                autoMorphInterval = null;
            }
            if (generativeAutoCycleTimer) {
                clearInterval(generativeAutoCycleTimer);
                generativeAutoCycleTimer = null;
            }

            if (preset === 'morph') {
                current3DPreset = 'morph';
                startAutoMorphCycle();
            } else if (preset === 'generative') {
                current3DPreset = 'generative';
                generateNew3DDesign(false);
                startGenerativeAutoCycle();
            } else {
                current3DPreset = preset;
                updateDesignBadgeUI(false);
            }
        });
    });

    // Dedicated Trigger for AI Generative 3D Audio Design Mode
    function openGenerative3DMode() {
        openMusicMode();
        document.querySelectorAll('.mm-preset-btn').forEach(b => b.classList.remove('active'));
        if (mmGenerativePresetBtn) mmGenerativePresetBtn.classList.add('active');
        current3DPreset = 'generative';
        generateNew3DDesign(false);
        startGenerativeAutoCycle();
    }

    // Random / Generate New 3D Design Action Button Trigger
    if (mmRandomDesignBtn) {
        mmRandomDesignBtn.addEventListener('click', () => {
            generateNew3DDesign(true);
        });
    }

    // Triggers
    if (headerMusicModeBtn) headerMusicModeBtn.addEventListener('click', openMusicMode);
    const headerAi3dBtn = document.getElementById('header-ai-3d-btn');
    if (headerAi3dBtn) headerAi3dBtn.addEventListener('click', openGenerative3DMode);

    const open3dDeckBtn = document.getElementById('open-3d-deck-btn');
    if (open3dDeckBtn) open3dDeckBtn.addEventListener('click', openMusicMode);

    const quickAi3dBtn = document.getElementById('quick-ai-3d-btn');
    if (quickAi3dBtn) quickAi3dBtn.addEventListener('click', openGenerative3DMode);

    const musicAi3dBtn = document.getElementById('music-ai-3d-btn');
    if (musicAi3dBtn) musicAi3dBtn.addEventListener('click', openGenerative3DMode);

    if (exitMusicModeBtn) exitMusicModeBtn.addEventListener('click', closeMusicMode);
    if (musicDisc) {
        musicDisc.style.cursor = 'pointer';
        musicDisc.setAttribute('title', 'Click to open 3D Visualizer');
        musicDisc.addEventListener('click', openMusicMode);
    }

    // Keyboard Shortcuts (M to toggle, Esc to exit)
    window.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && isMusicModeActive) {
            closeMusicMode();
        } else if ((e.key === 'm' || e.key === 'M') && !['INPUT', 'TEXTAREA'].includes(document.activeElement?.tagName)) {
            if (isMusicModeActive) closeMusicMode();
            else openMusicMode();
        }
    });

    // Drawer Toggles
    if (mmToggleDrawerBtn && mmDrawer) {
        mmToggleDrawerBtn.addEventListener('click', () => {
            mmDrawer.classList.toggle('open');
            if (mmTasteTriggerBtn) {
                const isForYou = mmDrawer.classList.contains('open') && document.getElementById('mm-tab-foryou-content')?.classList.contains('active');
                mmTasteTriggerBtn.classList.toggle('active', !!isForYou);
            }
        });
    }
    if (mmDrawerCloseBtn && mmDrawer) {
        mmDrawerCloseBtn.addEventListener('click', () => {
            mmDrawer.classList.remove('open');
            if (mmTasteTriggerBtn) mmTasteTriggerBtn.classList.remove('active');
        });
    }

    // Drawer Tabs
    document.querySelectorAll('.mm-tab').forEach(tab => {
        tab.addEventListener('click', () => {
            document.querySelectorAll('.mm-tab').forEach(t => t.classList.remove('active'));
            document.querySelectorAll('.mm-tab-content').forEach(c => c.classList.remove('active'));
            tab.classList.add('active');
            const tabName = tab.getAttribute('data-tab');
            const targetContent = document.getElementById(`mm-tab-${tabName}-content`);
            if (targetContent) targetContent.classList.add('active');
            if (mmTasteTriggerBtn) {
                mmTasteTriggerBtn.classList.toggle('active', tabName === 'foryou' && mmDrawer && mmDrawer.classList.contains('open'));
            }
        });
    });

    // Populate Drawer Lists
    function populateDrawerQueue() {
        if (!mmQueueList) return;
        mmQueueList.innerHTML = '';
        if (state.currentTrackData) {
            const currentItem = document.createElement('div');
            currentItem.className = 'mm-list-item active';
            currentItem.innerHTML = `
                <div class="mm-item-info">
                    <span class="mm-item-title"><i class="fa-solid fa-compact-disc"></i> ${cleanMusicTitle(state.currentTrackData.title)}</span>
                    <span class="mm-item-artist">${state.currentTrackData.artist || 'Universal Stream'} â€¢ PLAYING</span>
                </div>
                <i class="fa-solid fa-volume-high mm-item-play-icon"></i>
            `;
            mmQueueList.appendChild(currentItem);
        }

        if (state.musicHistory && state.musicHistory.length > 0) {
            state.musicHistory.slice(1, 8).forEach(track => {
                const item = document.createElement('div');
                item.className = 'mm-list-item';
                item.innerHTML = `
                    <div class="mm-item-info">
                        <span class="mm-item-title">${cleanMusicTitle(track.title)}</span>
                        <span class="mm-item-artist">${track.artist || 'Universal Stream'}</span>
                    </div>
                    <i class="fa-solid fa-play mm-item-play-icon"></i>
                `;
                item.addEventListener('click', () => {
                    playDynamicStream(track, false);
                    syncMusicModeTrackInfo();
                });
                mmQueueList.appendChild(item);
            });
        }
    }

    function populateDrawerLocal() {
        if (!mmLocalList || !songsDropdown) return;
        mmLocalList.innerHTML = '';
        Array.from(songsDropdown.options).forEach(opt => {
            if (!opt.value) return;
            const item = document.createElement('div');
            item.className = 'mm-list-item';
            item.innerHTML = `
                <div class="mm-item-info">
                    <span class="mm-item-title">${opt.text}</span>
                    <span class="mm-item-artist">Local Storage Library</span>
                </div>
                <i class="fa-solid fa-play mm-item-play-icon"></i>
            `;
            item.addEventListener('click', () => {
                playLocalSong(opt.value);
                syncMusicModeTrackInfo();
            });
            mmLocalList.appendChild(item);
        });
    }

    // 3D Screen Controls Mirroring
    if (mmPlayBtn) {
        mmPlayBtn.addEventListener('click', () => {
            if (playPauseBtn) playPauseBtn.click();
            setTimeout(syncMusicModeTrackInfo, 50);
        });
    }
    if (mmPrevBtn) {
        mmPrevBtn.addEventListener('click', () => {
            if (mmTrackTitle) mmTrackTitle.textContent = 'LOADING PREVIOUS TRACK...';
            if (mmArtDisc) mmArtDisc.classList.add('spinning');
            playPrevTrack();
            syncMusicModeTrackInfo();
        });
    }
    if (mmNextBtn) {
        mmNextBtn.addEventListener('click', async () => {
            if (mmTrackTitle) mmTrackTitle.textContent = 'FETCHING NEXT TRACK...';
            if (mmTrackArtist) mmTrackArtist.textContent = 'Predicting track based on your music taste...';
            if (mmArtDisc) mmArtDisc.classList.add('spinning');
            await playNextTrack();
            syncMusicModeTrackInfo();
        });
    }
    if (mmRewindBtn) {
        mmRewindBtn.addEventListener('click', () => {
            if (rewind10Btn) rewind10Btn.click();
        });
    }
    if (mmForwardBtn) {
        mmForwardBtn.addEventListener('click', () => {
            if (forward10Btn) forward10Btn.click();
        });
    }
    if (mmAutoplayBtn) {
        mmAutoplayBtn.addEventListener('click', () => {
            state.musicAutoplay = !state.musicAutoplay;
            localStorage.setItem('jarvis_music_autoplay', state.musicAutoplay);
            if (musicAutoplayBtn) {
                musicAutoplayBtn.classList.toggle('active', state.musicAutoplay);
                musicAutoplayBtn.title = `Autoplay Next Track: ${state.musicAutoplay ? 'ON' : 'OFF'}`;
            }
            mmAutoplayBtn.classList.toggle('active', state.musicAutoplay);
            mmAutoplayBtn.title = `Continuous Autoplay: ${state.musicAutoplay ? 'ENABLED' : 'DISABLED'}`;
            const statusMsg = state.musicAutoplay ? 'Continuous Autoplay enabled.' : 'Continuous Autoplay disabled.';
            appendMessage('JARVIS', statusMsg);
            speakText(statusMsg);
        });
    }
    if (mmTasteTriggerBtn) {
        mmTasteTriggerBtn.addEventListener('click', () => {
            const isDrawerOpenWithForYou = mmDrawer && mmDrawer.classList.contains('open') && document.getElementById('mm-tab-foryou-content')?.classList.contains('active');
            if (isDrawerOpenWithForYou) {
                mmDrawer.classList.remove('open');
                mmTasteTriggerBtn.classList.remove('active');
            } else {
                if (mmDrawer) {
                    mmDrawer.classList.add('open');
                    // Activate 'foryou' tab in drawer
                    document.querySelectorAll('.mm-tab').forEach(t => {
                        t.classList.toggle('active', t.getAttribute('data-tab') === 'foryou');
                    });
                    document.querySelectorAll('.mm-tab-content').forEach(c => {
                        c.classList.toggle('active', c.id === 'mm-tab-foryou-content');
                    });
                }
                mmTasteTriggerBtn.classList.add('active');
            }
        });
    }
    if (mmSeekBar) {
        mmSeekBar.addEventListener('input', (e) => {
            const dur = browserAudioPlayer.duration || (state.currentTrackData?.duration || 0);
            if (dur > 0) {
                const targetTime = (parseFloat(e.target.value) / 100) * dur;
                browserAudioPlayer.currentTime = targetTime;
                localStorage.setItem('jarvis_music_current_time', targetTime.toFixed(1));
                if (mmCurrentTime) mmCurrentTime.textContent = formatAudioTime(targetTime);
            }
            if (musicSeekBar) {
                musicSeekBar.value = e.target.value;
            }
        });
    }
    if (mmVolumeSlider) {
        mmVolumeSlider.addEventListener('input', (e) => {
            if (musicVolumeSlider) {
                musicVolumeSlider.value = e.target.value;
                musicVolumeSlider.dispatchEvent(new Event('input'));
            }
        });
    }
    if (mmMuteBtn) {
        mmMuteBtn.addEventListener('click', () => {
            if (musicMuteBtn) musicMuteBtn.click();
        });
    }

    // Hook Into Audio Event Listeners to Sync 3D Screen
    browserAudioPlayer.addEventListener('timeupdate', () => {
        if (!isMusicModeActive) return;
        const cur = browserAudioPlayer.currentTime || 0;
        const dur = browserAudioPlayer.duration || (state.currentTrackData?.duration || 0);
        if (mmCurrentTime) mmCurrentTime.textContent = formatAudioTime(cur);
        if (mmTotalTime && dur > 0) mmTotalTime.textContent = formatAudioTime(dur);
        if (mmSeekBar && dur > 0) mmSeekBar.value = (cur / dur) * 100;
    });

    browserAudioPlayer.addEventListener('loadedmetadata', () => {
        if (!isMusicModeActive) return;
        const dur = browserAudioPlayer.duration || (state.currentTrackData?.duration || 0);
        if (mmTotalTime && dur > 0) mmTotalTime.textContent = formatAudioTime(dur);
    });

    browserAudioPlayer.addEventListener('durationchange', () => {
        if (!isMusicModeActive) return;
        const dur = browserAudioPlayer.duration || (state.currentTrackData?.duration || 0);
        if (mmTotalTime && dur > 0) mmTotalTime.textContent = formatAudioTime(dur);
    });

    browserAudioPlayer.addEventListener('play', () => {
        if (mmPlayIcon) mmPlayIcon.className = 'fa-solid fa-pause';
        if (mmArtDisc) mmArtDisc.classList.add('spinning');
        syncMusicModeTrackInfo();
    });

    browserAudioPlayer.addEventListener('pause', () => {
        if (mmPlayIcon) mmPlayIcon.className = 'fa-solid fa-play';
        if (mmArtDisc) mmArtDisc.classList.remove('spinning');
        syncMusicModeTrackInfo();
    });

    browserAudioPlayer.addEventListener('loadeddata', () => {
        syncMusicModeTrackInfo();
    });

    document.querySelectorAll('.mm-mix-card').forEach(btn => {
        btn.addEventListener('click', () => {
            const q = btn.getAttribute('data-query');
            if (q) {
                searchAndPlaySong(q);
                setTimeout(syncMusicModeTrackInfo, 600);
            }
        });
    });

    // =========================================================
    // MOBILE HUD TAB SWITCHER & RESPONSIVE LAYOUT CONTROLLER
    // =========================================================
    const hudMainGrid = document.getElementById('hud-main-grid');
    const mobileTabs = document.querySelectorAll('.hud-mobile-tab');
    const hudPanels = {
        telemetry: document.getElementById('panel-telemetry'),
        core: document.getElementById('panel-core'),
        feed: document.getElementById('panel-feed')
    };

    let activeMobileTab = 'core';

    function setMobileTab(tabKey) {
        if (!hudPanels[tabKey]) return;
        activeMobileTab = tabKey;

        mobileTabs.forEach(tab => {
            if (tab.getAttribute('data-target') === tabKey) {
                tab.classList.add('active');
            } else {
                tab.classList.remove('active');
            }
        });

        if (window.innerWidth <= 1023) {
            if (hudMainGrid) hudMainGrid.classList.add('tabbed-mode');
            Object.keys(hudPanels).forEach(key => {
                const panel = hudPanels[key];
                if (panel) {
                    if (key === tabKey) {
                        panel.classList.add('active');
                    } else {
                        panel.classList.remove('active');
                    }
                }
            });
        }
    }

    mobileTabs.forEach(tab => {
        tab.addEventListener('click', (e) => {
            e.preventDefault();
            const target = tab.getAttribute('data-target');
            if (target) setMobileTab(target);
        });
    });

    function handleResponsiveLayout() {
        if (window.innerWidth <= 1023) {
            if (hudMainGrid) hudMainGrid.classList.add('tabbed-mode');
            setMobileTab(activeMobileTab);
        } else {
            if (hudMainGrid) hudMainGrid.classList.remove('tabbed-mode');
            Object.values(hudPanels).forEach(panel => {
                if (panel) panel.classList.remove('active');
            });
        }
    }

    window.addEventListener('resize', handleResponsiveLayout);
    handleResponsiveLayout();

    syncVoiceUI();

    window.addEventListener('click', (e) => {
        if (e.target.classList.contains('modal-backdrop')) {
            emailModal.classList.remove('active');
            helpModal.classList.remove('active');
            if (voiceSettingsModal) voiceSettingsModal.classList.remove('active');
            if (musicTasteModal) musicTasteModal.classList.remove('active');
        }
    });
});


