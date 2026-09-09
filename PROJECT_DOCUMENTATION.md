# 🌌 JARVIS & FRIDAY 2.0 — DESKTOP AI ASSISTANT SYSTEM
## Comprehensive Project Architecture, Technology Stack & Command Reference Manual

---

## 📌 1. Project Overview

**JARVIS & FRIDAY 2.0** is an advanced, cyberpunk-themed desktop AI assistant designed for seamless voice and touch interaction. It features a bilingual conversational AI core (English & Hindi), ultra-low-latency neural speech synthesis (< 0.8s), factual encyclopedic knowledge retrieval, direct system telemetry monitoring, desktop automation, and a 100% free universal music & audio streaming engine with a dedicated HUD Cyber Deck.

---

## 🏗️ 2. High-Level System Architecture

```mermaid
graph TD
    User([User Voice / Text / GUI]) --> UI[Cyber HUD Web Interface]
    UI -->|Web Speech API & Fetch| Server[Flask API Gateway app.py]
    Server --> Core[Assistant Core assistant_core.py]
    
    Core --> Intent[Question Shield & Intent Classifier]
    Intent -->|Informational QA| Knowledge[Knowledge & Math Engine]
    Intent -->|Audio / Songs / Chalisa| Music[yt-dlp Stream Engine]
    Intent -->|Desktop / Apps| OS[psutil & Web Automation]
    
    Knowledge --> Wiki[Hindi & English Wikipedia API]
    Knowledge --> DDG[DuckDuckGo Instant Answers]
    Knowledge --> Math[Direct Arithmetic Parser]
    
    Music --> Proxy[Flask Audio Proxy /api/music/proxy]
    Proxy -->|HTTP 206 Range Stream| UI
    
    Core --> NeuralTTS[Edge-TTS Neural Voice Engine]
    NeuralTTS -->|Swara / Christopher MP3 Stream| UI
    
    Core --> Telemetry[psutil System Telemetry]
    Telemetry -->|CPU, RAM, Battery, Disk| UI
```

---

## 🛠️ 3. Technology Stack & Dependencies

### **Backend (Python 3.10+)**
| Library | Version / Purpose |
| :--- | :--- |
| **Flask** | Web server, REST API gateway, and audio proxy streaming. |
| **edge-tts** | Microsoft Edge Neural Speech synthesis (high-fidelity human-like voices). |
| **yt-dlp** | Universal audio extraction for online songs, bhajans, and chalisas. |
| **SpeechRecognition** | Backend audio capture and Google Speech-to-Text conversion. |
| **pyttsx3** | Local SAPI5 offline speech backup engine. |
| **psutil** | Real-time system monitoring (CPU load, RAM usage, Battery % & charging, Disk space, Uptime). |
| **requests** | Synchronous and streaming HTTP requests for Wikipedia and external APIs. |
| **wikipedia** | Encyclopedic topic extraction. |
| **webbrowser** | Launching desktop web destinations (YouTube, Google, GitHub, etc.). |

### **Frontend (Cyberpunk HUD Interface)**
| Technology | Description |
| :--- | :--- |
| **HTML5 & Semantic Elements** | Responsive tri-column cyber layout with Arc Reactor core. |
| **Vanilla CSS3** | Custom glow design system, glassmorphism (`backdrop-filter`), keyframe animations, and custom cyberpunk scrollbars. |
| **Vanilla JavaScript (ES6+)** | Dynamic state machine, Sentence-level pipelining for <0.8s speech playback, Web Speech API recognition, and interactive audio timeline scrubber. |
| **FontAwesome 6.4** | Cyberpunk icons for system telemetry, persona toggles, and audio deck controls. |
| **Google Fonts** | `Orbitron` (Cyber Headings), `Rajdhani` (UI Elements), and `Share Tech Mono` (Telemetry & Code). |

---

## 👥 4. Personas & Neural Voices

| Persona | Gender | English Voice Model | Hindi Voice Model | Characteristic / Hindi Grammar |
| :--- | :--- | :--- | :--- | :--- |
| **JARVIS** | Male 🎙️ | `en-US-ChristopherNeural` | `hi-IN-MadhurNeural` | Authoritative, witty, respectful (*"कर सकता हूँ"*, *"शुरू कर रहा हूँ"*). |
| **FRIDAY** | Female 🎙️ | `en-US-JennyNeural` | `hi-IN-SwaraNeural` | Professional, sharp, adaptive (*"कर सकती हूँ"*, *"चला रही हूँ"*). |

### **Speech Pipelining (< 0.8s Ultra-Low Latency)**
- Long responses are split into sentence chunks.
- **Sentence 1** is converted to neural audio and starts playing in `< 0.8s`.
- **Natural 1.3-Second Sentence Pause Detection**: Web Speech recognition uses continuous interim stream processing with a natural 1.3s pause timer. This gives you plenty of time to speak complex sentences without being cut off midway, while still responding snappily when you finish.
- **ChatGPT-Style Streaming Typewriter**: Assistant responses stream token-by-token with a glowing cyber cursor `▌` in real time alongside voice narration instead of dumping static walls of text.
- Users can interrupt/stop playback at any moment using the microphone button or the **Stop Speech** button.

---

## 🎵 5. Universal Music & Devotional Audio Engine

### **Features**
1. **100% Free Streaming**: Plays any song, singer, album, bhajan, chalisa, aarti, or mantra by name.
2. **Concise Natural Confirmation**: Acknowledges playback with natural conversational phrases (*"Right away, Sir. Playing music for you."* / *"ज़रूर सर! आपके लिए म्यूजिक शुरू कर रही हूँ।"*) without reciting long titles out loud.
3. **Audio Proxy Engine (`/api/music/proxy`)**: Forwards requests with YouTube Android client headers to bypass 403 Forbidden and browser CORS restrictions.
3. **HTTP 206 Partial Content (Range Requests)**: Enables smooth seeking and scrubbing on the timeline slider.
4. **Clean Title Extraction**: Automatically strips video metadata noise (e.g., `"Full Video:"`, `"(Official Music Video)"`, `"[4K]"`, cast lists, and channel tags).
5. **HUD Cyber Deck Controls**:
   - ⏯️ **Play / Pause**
   - ⏪ **10s Rewind** & ⏩ **10s Skip**
   - 🎚️ **Timeline Scrubber** with current / total duration
   - 🔊 **Volume Slider & Mute Toggle**
   - 🔍 **Direct Search Input Box**

---

## 🛡️ 6. Question Shield & Intent Separation

The assistant features an intelligent intent classifier:
- **Question Shield**: Questions starting with or containing query words (*"what is"*, *"who is"*, *"tell me about"*, *"explain"*, *"क्या है"*, *"कौन है"*, *"रायपुर कहाँ है"*, *"के बारे में बताओ"*) are routed to the **Knowledge QA Engine**.
- **Explicit Music Intent**: Audio is only streamed when the user explicitly uses playback verbs (*"play"*, *"बजाओ"*, *"चलाओ"*, *"लगाओ"*, *"सुनाओ"*, *"play kro"*).

---

## 🎯 6.5. Google-Style Direct Knowledge Graph & Semantic Entity Resolver

Rather than blindly returning Wikipedia article overviews (which often returned irrelevant disambiguation pages or history essays), the AI now operates an **Intent-Aware Direct Knowledge Graph**:

1. **Direct World Knowledge Graph**:
   - **Capitals**: Instant resolution for all world countries and Indian states (*"what is the capital of france"* -> *"The capital of France is Paris"* / *"फ्रांस की राजधानी क्या है"* -> *"फ्रांस की राजधानी पेरिस है।"*).
   - **World Leaders & Tech CEOs**: Accurate, direct answers (*"who is the prime minister of india"* -> *"Narendra Modi is the Prime Minister of India"*, *"who is the ceo of google"* -> *"Sundar Pichai is the CEO of Google"*).
   - **Inventions & Discoveries**: (*"who invented the telephone"* -> *"Alexander Graham Bell..."*, *"who discovered gravity"* -> *"Sir Isaac Newton..."*).
   - **Science Phenomena**: (*"why is the sky blue"* -> *"The sky appears blue due to Rayleigh scattering..."*).
   - **Superlatives & World Records**: (*"highest mountain in the world"* -> *"Mount Everest"*, *"fastest land animal"* -> *"Cheetah"*).
2. **Semantic Candidate Ranking (`srsearch`)**:
   - Uses full-text semantic searching with automated noise filtering (purging lists, timelines, and disambiguation stubs).
3. **Multi-Tier Fallback to Autonomous Web Learning**:
   - Obscure or new questions are dynamically crawled, summarized into 2 sentences, and auto-saved to `brain_memory.json`.

---

## 🧠 7. Self-Learning Neural Memory & Autonomous Optimizer

The assistant features an autonomous multi-tier self-learning intelligence system:

### **Key Capabilities**
1. **Interactive Teaching & Long-Term Memory (`brain_memory.json`)**:
   - Teach user profile info (*"Remember that my name is Harsh"* / *"मेरा नाम हर्ष है याद रखो"*).
   - Teach custom facts (*"Learn this: Quantum computing is..."* / *"याद रखो कि [topic] [fact] है"*).
   - Answers profile and learned questions in `< 1ms` with 100% precision.
2. **Autonomous Web Scraping & Self-Learning on Unknown Queries**:
   - If an encyclopedic entry does not exist on Wikipedia, the system automatically falls back to an **Autonomous Multi-Source Web Intelligence Scraper** (DuckDuckGo Instant API & Web Engine).
   - **Autonomous Neural Optimizer**: Cleans and distills raw web text into punchy, conversational 2-sentence voice-ready summaries.
   - Automatically stores the verified knowledge in `brain_memory.json` so future queries for that topic are served instantly from memory!
3. **Neural Memory Inspection & Purging**:
   - *"What have you learned?"* / *"Show memory"* / *"तुम्हारी मेमोरी में क्या है"* -> Real-time status report of learned concepts, user facts, and cache hits.
   - *"Forget my name"* / *"Forget [topic]"* -> Purges specific memory entries on command.
4. **Live HUD Memory Telemetry**:
   - Live cyber monitor on the left HUD panel tracking **Total Topics**, **User Taught**, **Auto Learned**, and **Instant Hits** in real-time!

---

## 🗣️ 8. Comprehensive Command Reference

### **A. Neural Memory & Learning Commands**
| Query | Response / Action |
| :--- | :--- |
| *"Remember that my name is Harsh"* / *"मेरा नाम हर्ष है"* | Saves user name into persistent Neural Memory. |
| *"Who am I?"* / *"What is my name?"* / *"मेरा नाम क्या है"* | Retrieves user name instantly (*"Your name is Harsh, Sir."*). |
| *"Learn this: [Topic] is [Fact]"* / *"याद रखो कि [X] [Y] है"* | Teaches any custom fact into persistent memory. |
| *"What did you learn?"* / *"Show memory"* / *"तुम्हारी मेमोरी में क्या है"* | Reports memory statistics and learned topics. |
| *"Forget my name"* / *"Forget [topic]"* | Purges taught memory entry. |

### **B. General Knowledge & Information (Hindi / English / Hinglish)**
| Query | Response / Action |
| :--- | :--- |
| *"who is shah rukh khan"* | Encyclopedic summary of Shah Rukh Khan. |
| *"मुझे शाहरुख खान के बारे में बताओ"* | Detailed biography in fluent Hindi. |
| *"what is google"* | Information on Google LLC, founders, and services. |
| *"रायपुर कहां पर स्थित है"* | Geographical and administrative details of Raipur, Chhattisgarh. |
| *"what is an atom"* / *"परमाणु क्या होता है"* | Scientific definition and structure of atoms. |
| *"calculate 450 multiplied by 12"* / *"25 + 75"* | Instant calculation answer from Math Engine. |

### **C. Music & Devotional Audio Streaming**
| Query | Response / Action |
| :--- | :--- |
| *"play faded by alan walker"* | Streams Alan Walker's *Faded* on Cyber Deck. |
| *"hanuman chalisa play kro"* / *"हनुमान चालीसा बजाओ"* | Streams *Shree Hanuman Chalisa* with disc animation. |
| *"शिव तांडव सुनाओ"* / *"shiv tandav stotram lagao"* | Streams *Shiv Tandav Stotram*. |
| *"गायत्री मंत्र लगाओ"* | Streams *Gayatri Mantra 108 Times*. |
| *"arijit singh ke gaane chalao"* | Streams top hits by Arijit Singh. |
| *"hookah bar bajao"* | Streams *Hookah Bar* track. |

### **D. Desktop & Web Automation**
| Query | Response / Action |
| :--- | :--- |
| *"open youtube"* | Opens `https://www.youtube.com` in default browser. |
| *"open google"* | Opens `https://www.google.com`. |
| *"open github"* | Opens `https://github.com`. |
| *"open stack overflow"* | Opens `https://stackoverflow.com`. |
| *"time"* / *"समय क्या हुआ है"* | Reports current system time in 12-hour format. |
| *"time in 24 hours"* | Reports current system time in 24-hour format. |

---

## 🌐 8. REST API Endpoints

| Endpoint | Method | Payload / Params | Description |
| :--- | :--- | :--- | :--- |
| `/` | `GET` | — | Serves the main HUD single-page application. |
| `/api/command` | `POST` | `{"query": str, "persona": "male"\|"female", "lang": "en"\|"hi"}` | Processes text/voice query and returns intent, response text, and metadata. |
| `/api/tts/neural` | `GET` | `?text=...&voice=...&rate=...&pitch=...` | Streams edge-tts neural MP3 audio on demand. |
| `/api/voices` | `GET` | — | Returns available neural voice options for male/female and languages. |
| `/api/music/search-and-play` | `POST` | `{"query": str}` | Searches yt-dlp audio stream, extracts artwork, clean title, and returns proxy URL. |
| `/api/music/proxy` | `GET` | `?url=<googlevideo_url>` | Proxies audio bytes with HTTP 206 Partial Content support for seeking. |
| `/api/music/list` | `GET` | — | Lists offline MP3s stored in `songs/` folder. |
| `/api/system-stats` | `GET` | — | Returns live CPU %, RAM %, Battery %, Disk space, and Uptime. |

---

## 🚀 9. Installation & Startup Guide

### **1. Prerequisites**
- Python 3.10 or higher
- Modern Web Browser (Chrome / Edge recommended for Web Speech API support)

### **2. Running the Server**
Open PowerShell / Command Prompt in `c:\AI Project`:
```powershell
python app.py
```
Or double-click `start_jarvis_ui.bat`.

### **3. Accessing the HUD Interface**
Navigate to: **[http://localhost:5000](http://localhost:5000)**

---

## 🔮 10. Maintenance & Future Roadmap Guidelines

When adding new features in the future, follow these maintenance rules:
1. **Updating Commands**: Add new regex patterns in `AssistantCore.execute_command()` in [assistant_core.py](file:///c:/AI%20Project/assistant_core.py). Ensure the **Question Shield** `_is_music_command()` remains intact to prevent false triggers.
2. **Adding Persona Styles**: Maintain both male and female grammatical variations in Hindi (*"रहा हूँ"* vs *"रही हूँ"*).
3. **Updating this Documentation**: Always update this file ([PROJECT_DOCUMENTATION.md](file:///c:/AI%20Project/PROJECT_DOCUMENTATION.md)) when adding new APIs, voice models, or automation capabilities.
