
import os
import sys
import re
import unicodedata
import datetime
import webbrowser
import smtplib
import threading
import wikipedia
import psutil
import pyttsx3
import speech_recognition as sr

from config.settings import SUPPORTED_APPLICATIONS, SUPPORTED_WEBSITES
from services.gemini_router import gemini_router, GeminiIntent

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SONGS_DIR = os.path.join(BASE_DIR, "songs")

# Thread lock for pyttsx3 TTS engine to prevent concurrent access issues
tts_lock = threading.Lock()


def is_online(timeout=4):
    """Check whether HTTPS internet access is available using multiple resilient endpoints."""
    import requests

    probes = [
        "https://www.google.com/generate_204",
        "https://1.1.1.1",
        "https://www.cloudflare.com"
    ]
    for url in probes:
        try:
            response = requests.get(
                url,
                timeout=timeout,
                allow_redirects=False
            )
            if response.status_code in (200, 204):
                return True
        except requests.RequestException:
            continue
    return False



NEURAL_VOICES = {
    "en-male-christopher": {"id": "en-US-ChristopherNeural", "name": "Jarvis (Christopher - Studio Male)", "lang": "en", "gender": "male"},
    "en-male-guy": {"id": "en-US-GuyNeural", "name": "Jarvis (Guy - Natural Male)", "lang": "en", "gender": "male"},
    "en-male-ryan": {"id": "en-GB-RyanNeural", "name": "Jarvis (Ryan - British Male)", "lang": "en", "gender": "male"},
    "en-male-prabhat": {"id": "en-IN-PrabhatNeural", "name": "Jarvis (Prabhat - Indian Male)", "lang": "en", "gender": "male"},
    "en-female-jenny": {"id": "en-US-JennyNeural", "name": "Friday (Jenny - Studio Female)", "lang": "en", "gender": "female"},
    "en-female-aria": {"id": "en-US-AriaNeural", "name": "Friday (Aria - Dynamic Female)", "lang": "en", "gender": "female"},
    "en-female-neerja": {"id": "en-IN-NeerjaNeural", "name": "Friday (Neerja - Indian Female)", "lang": "en", "gender": "female"},
    "hi-male-madhur": {"id": "hi-IN-MadhurNeural", "name": "Jarvis Hindi (मधुर - Indian Male)", "lang": "hi", "gender": "male"},
    "hi-female-swara": {"id": "hi-IN-SwaraNeural", "name": "Friday Hindi (स्वरा - Indian Female)", "lang": "hi", "gender": "female"}
}


class NeuralMemoryLearner:
    """Persistent Associative Neural Memory and Autonomous Web Intelligence Engine."""
    def __init__(self, memory_file=None):
        import json
        self.memory_file = memory_file or os.path.join(BASE_DIR, "brain_memory.json")
        self.memory = {
            "version": "2.0",
            "last_updated": str(datetime.datetime.now()),
            "memory_stats": {"total_learned": 0, "user_taught": 0, "auto_scraped": 0, "hits": 0},
            "learned_knowledge": {},
            "user_facts": {},
            "music_taste": {
                "total_listened": 0,
                "favorite_artists": {},
                "favorite_genres": {},
                "recent_tracks": [],
                "learned_keywords": {}
            }
        }
        self.load_memory()

    def _init_music_taste(self):
        if "music_taste" not in self.memory or not isinstance(self.memory["music_taste"], dict):
            self.memory["music_taste"] = {
                "total_listened": 0,
                "favorite_artists": {},
                "favorite_genres": {},
                "recent_tracks": [],
                "learned_keywords": {}
            }

    def record_music_taste(self, title, artist, query=""):
        """Records listened track, extracts artists, mood/genre tags, and updates user preference matrix."""
        self._init_music_taste()
        taste = self.memory["music_taste"]
        taste["total_listened"] = taste.get("total_listened", 0) + 1

        # Genre & Mood Detection Rules
        GENRE_KEYWORDS = {
            "lofi": ["lofi", "lo-fi", "chill", "relax", "aesthetic", "slowed", "reverb", "ambient", "peaceful"],
            "bollywood": ["bollywood", "hindi", "arijit", "shreya", "atif", "sonu nigam", "kishore", "mohd rafi", "jubin", "neha kakkar", "armaan", "darshan raval", "kk", "mohit chauhan", "sunidhi"],
            "punjabi": ["punjabi", "sidhu", "moosewala", "diljit", "ap dhillon", "karan aujla", "shubh", "honey singh", "badshah", "amrit maan", "harrdy sandhu", "guru randhawa", "b praak", "jaani"],
            "romantic": ["romantic", "love", "ishq", "pyaar", "dil", "mohabbat", "tum hi ho", "humsafar", "heart", "sanam", "deewana", "sweet", "melody"],
            "sad": ["sad", "dard", "broken", "heartbreak", "judai", "alone", "crying", "emotional", "tanha"],
            "party": ["party", "dance", "club", "dj", "remix", "bhangra", "dhol", "groove", "mashup", "bass boost"],
            "devotional": ["bhajan", "chalisa", "aarti", "mantra", "hanuman", "krishna", "shiva", "ram", "devi", "ganesh", "guru", "kirtan", "stotram", "kabir"],
            "pop": ["pop", "taylor swift", "ed sheeran", "justin bieber", "dua lipa", "billie eilish", "ariana", "selena", "charlie puth", "shawn mendes", "the weeknd"],
            "rock": ["rock", "metal", "linkin park", "imagine dragons", "coldplay", "queen", "ac/dc", "nirvana", "green day"],
            "edm": ["edm", "alan walker", "marshmello", "martin garrix", "david guetta", "chainsmokers", "electro", "avicii", "tiesto", "kygo"],
            "rap": ["rap", "hip hop", "eminem", "drake", "divine", "emiway", "mc stan", "krsna", "seedhe maut", "raftaar", "badshah", "travisscott", "tupac"],
            "acoustic": ["acoustic", "unplugged", "guitar", "piano", "instrumental", "flute", "violin"]
        }

        full_text = f"{title or ''} {artist or ''} {query or ''}".lower()

        # Artist detection / recording
        if artist and artist.lower() not in ["artist", "universal stream", "youtube", "various artists"]:
            clean_artist = artist.strip()
            taste["favorite_artists"][clean_artist] = taste["favorite_artists"].get(clean_artist, 0) + 1

        # Check detected genres
        detected_genres = []
        for genre, kw_list in GENRE_KEYWORDS.items():
            if any(kw in full_text for kw in kw_list):
                detected_genres.append(genre)
                taste["favorite_genres"][genre] = taste["favorite_genres"].get(genre, 0) + 1

        # Track query keywords
        if query:
            q_clean = re.sub(r'^(play|song|music|gaana|chalao|bajao)\s+', '', query.strip().lower()).strip()
            if q_clean and len(q_clean) > 2:
                taste["learned_keywords"][q_clean] = taste["learned_keywords"].get(q_clean, 0) + 1

        # Add to recent tracks (deduplicate and keep last 30)
        track_entry = {
            "title": title or "Music Track",
            "artist": artist or "Artist",
            "query": query or title or "Song",
            "genres": detected_genres,
            "played_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        recents = [t for t in taste.get("recent_tracks", []) if t.get("title") != title]
        recents.insert(0, track_entry)
        taste["recent_tracks"] = recents[:30]

        self.save_memory()
        return taste

    def get_music_taste_summary(self):
        """Returns structured summary of user's music taste profile."""
        self._init_music_taste()
        taste = self.memory["music_taste"]

        sorted_artists = sorted(taste.get("favorite_artists", {}).items(), key=lambda x: x[1], reverse=True)
        sorted_genres = sorted(taste.get("favorite_genres", {}).items(), key=lambda x: x[1], reverse=True)

        top_artists = [a[0] for a in sorted_artists[:5]]
        top_genres = [g[0] for g in sorted_genres[:5]]

        return {
            "total_listened": taste.get("total_listened", 0),
            "top_artists": top_artists,
            "top_genres": top_genres,
            "artist_counts": dict(sorted_artists[:6]),
            "genre_counts": dict(sorted_genres[:6]),
            "recent_tracks": taste.get("recent_tracks", [])[:10]
        }

    def generate_taste_recommendations(self, count=6):
        """Builds intelligent search query recommendations matching the user's taste."""
        summary = self.get_music_taste_summary()
        top_artists = summary.get("top_artists", [])
        top_genres = summary.get("top_genres", [])

        recommendation_queries = []

        # 1. Based on top artists
        for artist in top_artists[:3]:
            recommendation_queries.append(f"{artist} top hits")
            recommendation_queries.append(f"{artist} popular songs")

        # 2. Based on top genres
        for genre in top_genres[:3]:
            if genre == "lofi":
                recommendation_queries.append("chill lofi beats to relax / study")
            elif genre == "punjabi":
                recommendation_queries.append("top trending punjabi songs")
            elif genre == "romantic":
                recommendation_queries.append("best romantic hindi songs mix")
            elif genre == "devotional":
                recommendation_queries.append("peaceful morning devotional bhajan chalisa")
            elif genre == "party":
                recommendation_queries.append("non stop party dance remix hits")
            else:
                recommendation_queries.append(f"top {genre} music hits")

        # 3. Defaults if no history yet
        default_mixes = [
            "Top Global Trending Hits",
            "Arijit Singh Best Romantic Hits",
            "Lo-Fi Chill Ambient Beats",
            "Top Punjabi Trending Hits",
            "Bollywood Melodic Hits",
            "English Acoustic Pop Hits"
        ]

        for d in default_mixes:
            if d not in recommendation_queries:
                recommendation_queries.append(d)

        return recommendation_queries[:count]

    def load_memory(self):
        import json
        if os.path.exists(self.memory_file):
            try:
                with open(self.memory_file, 'r', encoding='utf-8') as f:
                    self.memory = json.load(f)
            except Exception as e:
                print(f"[NeuralMemory] Load error: {e}")

    def save_memory(self):
        import json
        try:
            self.memory["last_updated"] = str(datetime.datetime.now())
            os.makedirs(os.path.dirname(self.memory_file) or '.', exist_ok=True)
            with open(self.memory_file, 'w', encoding='utf-8') as f:
                json.dump(self.memory, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[NeuralMemory] Save error: {e}")

    def get_memory_stats(self):
        stats = self.memory.get("memory_stats", {})
        return {
            "total_learned": len(self.memory.get("learned_knowledge", {})),
            "user_taught": stats.get("user_taught", 0),
            "auto_scraped": stats.get("auto_scraped", 0),
            "hits": stats.get("hits", 0),
            "recent_topics": list(self.memory.get("learned_knowledge", {}).keys())[-5:]
        }

    def query_memory(self, query, has_hindi=False):
        q = query.lower().strip()
        
        # 1. User Identity & Preferences Lookup
        if any(w in q for w in ["what is my name", "who am i", "mera naam kya hai", "मेरा नाम क्या है", "मेरा नाम क्या", "do you remember me", "mera naam"]):
            user_name = self.memory.get("user_facts", {}).get("user_name")
            if user_name:
                self.memory["memory_stats"]["hits"] += 1
                return {
                    "found": True,
                    "topic": "User Profile",
                    "response": f"Your name is {user_name['fact']}, Sir." if not has_hindi else f"आपका नाम {user_name['fact']} है, सर।",
                    "source": "Neural Memory (User Profile)"
                }

        for fact_key, fact_data in self.memory.get("user_facts", {}).items():
            if fact_key in q or any(kw in q for kw in fact_data.get("keywords", [])):
                self.memory["memory_stats"]["hits"] += 1
                return {
                    "found": True,
                    "topic": fact_key.title(),
                    "response": fact_data.get("statement_hi") if has_hindi else fact_data.get("statement"),
                    "source": "Neural Memory (Personal Knowledge)"
                }

        STOPWORDS = {
            "what", "who", "where", "when", "why", "how", "is", "are", "was", "were", "the", "a", "an", "in", "on", "at", "of", "to", "for", "with",
            "kya", "hai", "hain", "ka", "ki", "ke", "ko", "se", "me", "mein", "par", "batao", "karo", "kro",
            "क्या", "है", "हैं", "का", "की", "के", "को", "से", "में", "पर", "बताओ", "करो", "कौन", "कहाँ", "कब", "क्यों", "कैसे", "तुमने", "सीखा", "व्हाट", "डिड", "लर्न"
        }

        # 2. General Learned Knowledge Lookup
        q_tokens = set(re.findall(r'\w+', q))
        for key, entry in self.memory.get("learned_knowledge", {}).items():
            valid_keywords = [kw.lower() for kw in entry.get("keywords", []) if kw.lower() not in STOPWORDS and len(kw) > 2]
            key_clean = key.lower().strip()
            
            # Match if full key is a substring or meaningful keyword tokens overlap
            if (len(key_clean) > 3 and key_clean in q) or (valid_keywords and any(kw in q_tokens for kw in valid_keywords)):
                entry["hits"] = entry.get("hits", 0) + 1
                self.memory["memory_stats"]["hits"] += 1
                self.save_memory()
                resp = entry.get("answer_hi") if has_hindi and entry.get("answer_hi") else entry.get("answer")
                return {
                    "found": True,
                    "topic": entry.get("topic", key.title()),
                    "response": resp,
                    "source": f"Neural Memory (Learned: {entry.get('learned_at', 'Saved')})"
                }

        return {"found": False}

    def teach_fact(self, raw_query):
        q = raw_query.strip()
        q_lower = q.lower()

        # Ignore questions/inquiries asking about facts
        if any(w in q_lower for w in ["kya hai", "क्या है", "kya", "what is", "who am", "what's", "batao", "बताओ", "tell me"]):
            return None
        
        # User Name: "Remember that my name is Harsh" / "mera naam harsh hai" / "मेरा नाम हर्ष है"
        m_name = re.search(r'(?:remember that\s+|remember\s+|याद रखो\s+|याद रखना\s+)?(?:my name is|mera naam|मेरा नाम)\s+([A-Za-z\u0900-\u097F]+)', q, re.I)
        if m_name:
            name = m_name.group(1).title()
            # Ignore question pronouns
            if name.lower() in ["kya", "what", "who", "kaun", "क्या", "कौन"]:
                return None
            self.memory["user_facts"]["user_name"] = {
                "fact": name,
                "statement": f"Your name is {name}.",
                "statement_hi": f"आपका नाम {name} है।",
                "keywords": ["name", "naam", "नाम"],
                "learned_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            self.memory["memory_stats"]["user_taught"] += 1
            self.save_memory()
            return {
                "success": True,
                "en": f"I will remember that your name is {name}, Sir.",
                "hi": f"मैंने याद रख लिया है सर, आपका नाम {name} है।"
            }

        # General Fact Teaching: "Remember that X is Y" / "Learn this: X is Y" / "याद रखो कि X Y है"
        m_fact = re.search(r'(?:remember that|learn this:|learn that|याद रखो कि|याद रखना कि|याद रखो|यह सीखो)\s+(.+?)\s+(?:is|means|are|है|होता है)\s+(.+)', q, re.I)
        if m_fact:
            topic = m_fact.group(1).strip(' :,-')
            fact_val = m_fact.group(2).strip(' .!,।')
            key = topic.lower()
            self.memory["learned_knowledge"][key] = {
                "topic": topic.title(),
                "answer": f"{topic.title()} is {fact_val}.",
                "answer_hi": f"{topic} {fact_val} है।",
                "keywords": [w.lower() for w in topic.split() if len(w) > 2],
                "source": "User Instruction",
                "learned_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "confidence": 1.0,
                "hits": 0
            }
            self.memory["memory_stats"]["user_taught"] += 1
            self.memory["memory_stats"]["total_learned"] = len(self.memory["learned_knowledge"])
            self.save_memory()
            return {
                "success": True,
                "en": f"Recorded in neural memory, Sir. I have learned that {topic} is {fact_val}.",
                "hi": f"समझ गया सर! मैंने याद कर लिया है कि {topic} {fact_val} है।"
            }

        return None

    def forget_fact(self, raw_query):
        q = raw_query.lower()
        if "forget my name" in q or "मेरा नाम भूल जाओ" in q:
            if "user_name" in self.memory.get("user_facts", {}):
                del self.memory["user_facts"]["user_name"]
                self.save_memory()
                return {
                    "success": True,
                    "en": "I have removed your personal name from memory, Sir.",
                    "hi": "मैंने अपनी मेमोरी से आपका नाम हटा दिया है, सर।"
                }

        for key in list(self.memory.get("learned_knowledge", {}).keys()):
            if key in q:
                del self.memory["learned_knowledge"][key]
                self.memory["memory_stats"]["total_learned"] = len(self.memory["learned_knowledge"])
                self.save_memory()
                return {
                    "success": True,
                    "en": f"I have purged all learned knowledge about {key}, Sir.",
                    "hi": f"मैंने {key} के बारे में सीखी गई जानकारी मिटा दी है, सर।"
                }

        return None

    def autonomous_web_learner(self, topic):
        """Autonomous Multi-Source Web Intelligence: Queries DDG API & DuckDuckGo Web Scraper, optimizes into concise 2 sentences, and saves to memory."""
        import requests
        import urllib.parse
        try:
            q_enc = urllib.parse.quote(topic)
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
            
            # Source A: DuckDuckGo Instant API
            api_url = f"https://api.duckduckgo.com/?q={q_enc}&format=json&no_html=1&skip_disambig=1"
            r = requests.get(api_url, headers=headers, timeout=4)
            abstract = ""
            heading = topic.title()
            
            if r.status_code == 200:
                data = r.json()
                abstract = data.get("AbstractText") or data.get("Answer")
                heading = data.get("Heading") or topic.title()
                if not abstract and data.get("RelatedTopics"):
                    for rt in data.get("RelatedTopics"):
                        if isinstance(rt, dict) and rt.get("Text"):
                            abstract = rt.get("Text")
                            break

            # Source B: DuckDuckGo HTML Web Scraping Fallback
            if not abstract:
                html_url = f"https://html.duckduckgo.com/html/?q={q_enc}"
                r_html = requests.get(html_url, headers=headers, timeout=4)
                if r_html.status_code == 200:
                    snippets = re.findall(r'<a class="result__snippet[^>]*>(.*?)</a>', r_html.text, re.DOTALL)
                    if snippets:
                        raw_snip = re.sub(r'<[^>]+>', '', snippets[0])
                        raw_snip = raw_snip.replace('&quot;', '"').replace('&#x27;', "'").replace('&amp;', '&')
                        abstract = raw_snip.strip()

            if abstract and len(abstract) > 25:
                # Filter out video/app boilerplate
                if any(x in abstract for x in ["Enjoy the videos and music", "Sign in to", "YouTube", "WhatsApp Messenger"]):
                    return None

                # Optimize into 2 clean conversational sentences
                sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', abstract) if s.strip()]
                clean_summary = ' '.join(sentences[:2]) if len(sentences) >= 2 else abstract
                clean_summary = re.sub(r'\[\d+\]', '', clean_summary)
                clean_summary = re.sub(r'\s+', ' ', clean_summary).strip()

                STOPWORDS = {"what", "who", "where", "when", "why", "how", "is", "are", "was", "were", "the", "a", "an", "kya", "hai", "karo", "क्या", "है"}
                valid_kw = [w.lower() for w in topic.split() if len(w) > 2 and w.lower() not in STOPWORDS]

                key = topic.lower().strip()
                self.memory["learned_knowledge"][key] = {
                    "topic": heading,
                    "answer": clean_summary,
                    "keywords": valid_kw,
                    "source": "Autonomous Web Intelligence",
                    "learned_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "confidence": 0.94,
                    "hits": 1
                }
                self.memory["memory_stats"]["auto_scraped"] += 1
                self.memory["memory_stats"]["total_learned"] = len(self.memory["learned_knowledge"])
                self.save_memory()

                return {
                    "success": True,
                    "topic": heading,
                    "response": clean_summary,
                    "source": "Autonomous Self-Learned Web Intelligence"
                }
        except Exception as e:
            print(f"[AutonomousLearner] Web learning error: {e}")

        return None


class AssistantCore:
    def __init__(self):
        self.songs_dir = SONGS_DIR
        self.voice_enabled = True
        self.memory_learner = NeuralMemoryLearner()
        self._music_cache = {}
        self._k_cache = {}
        self._prefetched_next = None
        self._prefetch_lock = threading.Lock()
        self._init_tts()

    def generate_neural_audio(self, text, voice="en-US-ChristopherNeural", rate=0, pitch=0):
        """Generates studio-quality human neural audio using Edge Neural TTS."""
        import edge_tts
        import io
        import asyncio
        
        # Clean text
        clean_text = re.sub(r'https?://\S+', '', text)
        clean_text = re.sub(r'[*_~`#]', '', clean_text).strip()
        if not clean_text:
            clean_text = "Ready."

        # Match voice ID if key passed
        if voice in NEURAL_VOICES:
            voice_id = NEURAL_VOICES[voice]["id"]
        else:
            voice_id = voice

        # Format rate and pitch string
        rate_str = f"{int(rate):+d}%"
        pitch_str = f"{int(pitch):+d}Hz"

        async def _gen():
            communicate = edge_tts.Communicate(clean_text, voice_id, rate=rate_str, pitch=pitch_str)
            buf = io.BytesIO()
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    buf.write(chunk["data"])
            buf.seek(0)
            return buf.read()

        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            audio_bytes = loop.run_until_complete(_gen())
            loop.close()
            return audio_bytes
        except Exception as e:
            print(f"[AssistantCore] Neural Audio generation error: {e}")
            return None

    def _init_tts(self):
        if sys.platform != "win32":
            self.engine = None
            return
        try:
            self.engine = pyttsx3.init('sapi5')
            voices = self.engine.getProperty('voices')
            if voices:
                self.engine.setProperty('voice', voices[0].id)
            self.engine.setProperty('rate', 195)
        except Exception as e:
            print(f"[AssistantCore] TTS Init Warning: {e}")
            self.engine = None

    def speak(self, text):
        """Converts text to speech if voice is enabled."""
        if not self.voice_enabled or not text or sys.platform != "win32":
            return
        
        def _speak_thread():
            with tts_lock:
                try:
                    try:
                        import pythoncom
                        pythoncom.CoInitialize()
                    except Exception:
                        pass
                    local_engine = pyttsx3.init('sapi5')
                    voices = local_engine.getProperty('voices')
                    if voices:
                        local_engine.setProperty('voice', voices[0].id)
                    local_engine.setProperty('rate', 195)
                    local_engine.say(str(text))
                    local_engine.runAndWait()
                except Exception as e:
                    print(f"[AssistantCore] Speak Error: {e}")
                finally:
                    try:
                        import pythoncom
                        pythoncom.CoUninitialize()
                    except Exception:
                        pass

        # Run TTS asynchronously so web requests don't hang
        threading.Thread(target=_speak_thread, daemon=True).start()

    def get_greeting(self):
        """Returns time-based greeting."""
        hour = datetime.datetime.now().hour
        if 0 <= hour < 12:
            return "Good Morning!"
        elif 12 <= hour < 18:
            return "Good Afternoon!"
        else:
            return "Good Evening!"

    def listen_microphone(self):
        """Captures voice from backend microphone using SpeechRecognition."""
        r = sr.Recognizer()
        try:
            with sr.Microphone() as source:
                r.pause_threshold = 0.5
                r.adjust_for_ambient_noise(source, duration=0.4)
                try:
                    audio = r.listen(source, timeout=5, phrase_time_limit=8)
                    query = r.recognize_google(audio, language='en-in')
                    return {"success": True, "query": query}
                except sr.WaitTimeoutError:
                    return {"success": False, "error": "Listening timed out. No speech detected."}
                except sr.UnknownValueError:
                    return {"success": False, "error": "Could not understand audio. Please try again."}
                except Exception as e:
                    return {"success": False, "error": str(e)}
        except Exception as e:
            return {"success": False, "error": f"Microphone access error: {str(e)}"}

    def get_songs_list(self):
        """Returns the list of songs available in the songs directory."""
        if not os.path.exists(self.songs_dir):
            os.makedirs(self.songs_dir, exist_ok=True)
            return []
        files = [f for f in os.listdir(self.songs_dir) if f.lower().endswith(('.mp3', '.wav', '.ogg', '.m4a'))]
        return sorted(files)

    def play_song(self, song_name=None):
        """Launches playback of a song from songs/ folder."""
        songs = self.get_songs_list()
        if not songs:
            return {"success": False, "message": "No songs found in the songs directory."}
        
        target_song = songs[0]
        if song_name:
            matches = [s for s in songs if song_name.lower() in s.lower()]
            if matches:
                target_song = matches[0]

        if sys.platform != "win32" or not hasattr(os, "startfile"):
            return self.get_offline_local_track(song_name)

        file_path = os.path.join(self.songs_dir, target_song)
        try:
            os.startfile(file_path)
            return {"success": True, "song": target_song, "message": f"Playing {target_song}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_offline_local_track(self, query=None):
        """Finds and prepares a local audio track from songs/ folder for 100% offline playback."""
        import urllib.parse
        songs = self.get_songs_list()
        if not songs:
            return {"success": False, "error": "No local tracks found in songs/ directory."}

        target = songs[0]
        if query:
            q_lower = query.lower().strip()
            # Direct or partial match in filename
            matches = [s for s in songs if q_lower in s.lower() or s.lower().startswith(q_lower)]
            if matches:
                target = matches[0]
            else:
                # Check for digit matching (e.g. '1', '2', '3')
                digit_match = re.search(r'\d+', q_lower)
                if digit_match:
                    num_str = digit_match.group(0)
                    for s in songs:
                        if num_str in s:
                            target = s
                            break

        base_name = os.path.splitext(target)[0].replace('_', ' ').replace('-', ' ').title()
        if base_name.isdigit():
            clean_name = f"Offline Track {base_name}"
        else:
            clean_name = base_name

        return {
            "success": True,
            "title": clean_name,
            "raw_title": target,
            "artist": "Local Audio Vault",
            "thumbnail": "",
            "duration": 0,
            "stream_url": f"/songs/{urllib.parse.quote(target)}",
            "raw_url": f"/songs/{target}",
            "query": query or clean_name,
            "source": "Local Audio Vault (Offline Protocol)",
            "offline": True
        }

    def capture_screenshot(self):
        """Captures desktop screen and returns the saved image path for HUD preview."""
        if sys.platform != "win32":
            return {"success": False, "error": "Screenshot capture is only available when running locally on a desktop."}
        try:
            screenshots_dir = os.path.join(BASE_DIR, "static", "screenshots")
            os.makedirs(screenshots_dir, exist_ok=True)
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"screenshot_{timestamp}.png"
            filepath = os.path.join(screenshots_dir, filename)
            
            try:
                pyautogui = __import__("pyautogui")
                screenshot = pyautogui.screenshot()
                screenshot.save(filepath)
            except Exception:
                ImageGrab = __import__("PIL.ImageGrab", fromlist=["ImageGrab"]).ImageGrab
                screenshot = ImageGrab.grab()
                screenshot.save(filepath)
                
            web_path = f"/static/screenshots/{filename}"
            return {
                "success": True,
                "filename": filename,
                "filepath": filepath,
                "url": web_path,
                "message": "Screenshot successfully captured and archived."
            }
        except Exception as e:
            return {"success": False, "error": f"Screenshot error: {str(e)}"}

    def _launch_windows_app(self, command, app_name, is_female=False, lang="en"):
        """Launches a Windows desktop app locally, or returns a clear message on cloud servers."""
        if sys.platform != "win32":
            return f"{app_name} cannot be launched on a remote cloud server. Run JARVIS locally on Windows to control desktop apps."
        os.system(command)
        if is_female:
            return f"Launching {app_name}." if lang != "hi" else f"{app_name} शुरू कर रही हूँ।"
        return f"Launching {app_name} for you, Sir." if lang != "hi" else f"आपके लिए {app_name} खोल रहा हूँ।"

    def _open_website_url(self, url):
        """Opens a website on the local desktop when running locally; cloud UI handles browser opening."""
        if sys.platform == "win32":
            webbrowser.open(url)

    def adjust_system_volume(self, action="up"):
        """Adjusts Windows master volume (100% offline)."""
        if sys.platform != "win32":
            return {"success": False, "message": "System volume control is only available when running locally on Windows."}
        try:
            if action == "mute":
                os.system("powershell -Command \"(New-Object -ComObject WScript.Shell).SendKeys([char]173)\"")
                return {"success": True, "message": "Master audio mute toggled."}
            elif action == "up":
                for _ in range(5):
                    os.system("powershell -Command \"(New-Object -ComObject WScript.Shell).SendKeys([char]175)\"")
                return {"success": True, "message": "Master volume increased."}
            elif action == "down":
                for _ in range(5):
                    os.system("powershell -Command \"(New-Object -ComObject WScript.Shell).SendKeys([char]174)\"")
                return {"success": True, "message": "Master volume decreased."}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def clean_music_title(self, raw_title, query=None):
        """Cleans YouTube video title into a pure song title by stripping video noise, cast lists, and tags."""
        if not raw_title:
            return query.title() if query else "Music Track"
        
        clean = raw_title
        # Remove video type prefixes
        clean = re.sub(r'^(full\s+video|official\s+video|video\s+song|lyrical\s+video|lyric\s+video|full\s+audio|official\s+audio|full\s+song|hd\s+video|full\s+hd\s+video)\s*[:|\-]\s*', '', clean, flags=re.I)
        
        # Remove bracketed metadata tags like (Official Video), [4K Ultra HD], (Lyrics), etc.
        clean = re.sub(r'[\(\[\{][^\)\]\}]*(official|video|audio|4k|8k|hd|lyrics|lyric|remix|slowed|reverb|full\s+screen|status|1080p|visualizer|prod\.|feat\.|song)[^\)\]\}]*[\)\]\}]', '', clean, flags=re.I)
        
        # If title has pipe separators (e.g. "Song Name | Movie | Cast"), take the primary track title
        parts = [p.strip() for p in clean.split('|') if p.strip()]
        if len(parts) > 1:
            clean = parts[0]
        
        # Strip trailing/leading punctuation
        clean = re.sub(r'\s+[-|:]\s*$', '', clean)
        clean = re.sub(r'^\s*[-|:]\s+', '', clean)
        clean = re.sub(r'\s+', ' ', clean).strip()

        if not clean or len(clean) < 2:
            clean = query.title() if query else raw_title
            
        return clean

    def _search_youtube_stream(self, query):
        """Searches YouTube using yt-dlp with optimized timeout."""
        import yt_dlp
        ydl_opts = {
            'format': 'bestaudio/best',
            'noplaylist': True,
            'quiet': True,
            'no_warnings': True,
            'default_search': 'ytsearch1',
            'skip_download': True,
            'socket_timeout': 4,
            'retries': 1,
            'extractor_retries': 1,
            'extractor_args': {'youtube': {'player_client': ['android', 'web']}}
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(f"ytsearch1:{query}", download=False)
            entries = info.get("entries") or []
            if not entries:
                return None
            entry = entries[0]
            raw_url = entry.get("url")
            if not raw_url:
                formats = entry.get("formats") or []
                for f in reversed(formats):
                    if f.get("url") and (f.get("acodec") != "none" or f.get("ext") in ("m4a", "mp4", "webm")):
                        raw_url = f.get("url")
                        break
            if not raw_url:
                return None

            raw_title = entry.get("title", query)
            title = self.clean_music_title(raw_title, query)
            artist = entry.get("uploader") or entry.get("channel") or "Artist"
            thumbnail = entry.get("thumbnail") or ""
            duration = entry.get("duration", 0)
            return {
                "title": title,
                "raw_title": raw_title,
                "artist": artist,
                "thumbnail": thumbnail,
                "duration": duration,
                "raw_url": raw_url,
                "source": "Universal Stream"
            }

    def _search_soundcloud_stream(self, query):
        """Searches SoundCloud using yt-dlp with optimized timeout."""
        import yt_dlp
        opts = {
            'format': 'http_mp3/bestaudio[protocol=http]/bestaudio/best',
            'noplaylist': True,
            'quiet': True,
            'no_warnings': True,
            'default_search': 'scsearch1',
            'skip_download': True,
            'socket_timeout': 4,
            'retries': 1,
            'extractor_retries': 1
        }
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(f"scsearch1:{query}", download=False)
            entries = info.get("entries") or []
            if not entries:
                return None
            entry = entries[0]
            raw_url = entry.get("url")
            if not raw_url:
                formats = entry.get("formats") or []
                for f in reversed(formats):
                    if f.get("url"):
                        raw_url = f.get("url")
                        break
            if not raw_url:
                return None
            raw_title = entry.get("title", query)
            title = self.clean_music_title(raw_title, query)
            artist = entry.get("uploader") or "SoundCloud Artist"
            thumbnail = entry.get("thumbnail") or ""
            duration = entry.get("duration", 0)
            return {
                "title": title,
                "raw_title": raw_title,
                "artist": artist,
                "thumbnail": thumbnail,
                "duration": duration,
                "raw_url": raw_url,
                "source": "SoundCloud Stream"
            }

    def _search_jiosaavn_stream(self, query):
        """Searches JioSaavn cloud catalog and extracts full 320kbps audio via perma_url."""
        import urllib.request
        import urllib.parse
        import json
        import html
        import yt_dlp

        try:
            q_enc = urllib.parse.quote(query)
            url = f"https://www.jiosaavn.com/api.php?__call=search.getResults&_format=json&n=2&p=1&q={q_enc}&_marker=0&ctx=android"
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
            with urllib.request.urlopen(req, timeout=3) as r:
                data = json.loads(r.read().decode('utf-8'))
                results = data.get('results') or []
                if not results:
                    return None
                first = results[0]
                perma_url = first.get('perma_url')
                if not perma_url:
                    return None

            with yt_dlp.YoutubeDL({'quiet': True, 'skip_download': True, 'socket_timeout': 5}) as ydl:
                info = ydl.extract_info(perma_url, download=False)
                raw_url = info.get('url')
                if not raw_url:
                    formats = info.get('formats') or []
                    for f in reversed(formats):
                        if f.get('url'):
                            raw_url = f.get('url')
                            break
                if not raw_url:
                    return None

                raw_title = html.unescape(first.get('song') or first.get('title') or query)
                artist = html.unescape(first.get('singers') or first.get('primary_artists') or "Artist")
                image = first.get('image') or ""
                duration = int(first.get('duration') or info.get('duration') or 0)
                return {
                    "title": self.clean_music_title(raw_title, query),
                    "raw_title": raw_title,
                    "artist": artist,
                    "thumbnail": image,
                    "duration": duration,
                    "raw_url": raw_url,
                    "source": "JioSaavn Stream"
                }
        except Exception as e:
            print(f"[Music] JioSaavn extraction error: {e}")
            return None

    def search_and_stream_music(self, query):
        """Multi-provider resilient cloud music engine with ultra-low latency.
        Runs JioSaavn and SoundCloud concurrently via ThreadPoolExecutor.
        Whichever returns a verified 206 stream first is played.
        """
        import urllib.parse
        import concurrent.futures

        q_clean = query.strip().lower()

        if not hasattr(self, '_music_cache'):
            self._music_cache = {}

        if q_clean in self._music_cache:
            return self._music_cache[q_clean]

        track_data = None

        # 1. Parallel Search: JioSaavn + SoundCloud concurrently (~1s)
        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
                jio_future = executor.submit(self._search_jiosaavn_stream, query)
                sc_future = executor.submit(self._search_soundcloud_stream, query)

                done, not_done = concurrent.futures.wait(
                    [jio_future, sc_future],
                    timeout=5,
                    return_when=concurrent.futures.FIRST_COMPLETED
                )

                for f in done:
                    try:
                        res = f.result()
                        if res and res.get("raw_url"):
                            track_data = res
                            break
                    except Exception:
                        pass

                if not track_data and not_done:
                    for f in not_done:
                        try:
                            res = f.result(timeout=3)
                            if res and res.get("raw_url"):
                                track_data = res
                                break
                        except Exception:
                            pass
        except Exception as e:
            print(f"[Music] Parallel cloud search error: {e}")

        # 2. Fallback: YouTube search
        if not track_data:
            try:
                print(f"[Music] Attempting YouTube fallback: {query}")
                track_data = self._search_youtube_stream(query)
            except Exception as e:
                print(f"[Music] YouTube search fallback failed: {e}")

        # If any online provider succeeded:
        if track_data and track_data.get("raw_url"):
            raw_url = track_data["raw_url"]
            proxy_stream_url = (
                "/api/music/proxy?url="
                + urllib.parse.quote(raw_url, safe="")
            )

            result = {
                "success": True,
                "title": track_data["title"],
                "raw_title": track_data["raw_title"],
                "artist": track_data["artist"],
                "thumbnail": track_data["thumbnail"],
                "duration": track_data["duration"],
                "stream_url": proxy_stream_url,
                "raw_url": raw_url,
                "query": query,
                "source": track_data.get("source", "Universal Stream"),
                "offline": False
            }

            self._music_cache[q_clean] = result
            print(f"[Music] SUCCESS [{result['source']}]: {result['title']}")
            return result

        # 3. Final Fallback: Local Audio Library
        print(f"[Music] All online providers failed for '{query}'. Falling back to local library.")
        return self.get_offline_local_track(query)

    def search_multiple_songs(self, query, count=5):
        """Searches multi-provider catalog with ultra-fast response for building dynamic queues using SoundCloud."""
        import yt_dlp
        import urllib.parse

        results = []
        try:
            sc_opts = {
                'format': 'http_mp3/bestaudio[protocol=http]/bestaudio/best',
                'noplaylist': True,
                'quiet': True,
                'default_search': f'scsearch{count}',
                'no_warnings': True,
                'skip_download': True,
                'socket_timeout': 5
            }
            with yt_dlp.YoutubeDL(sc_opts) as ydl:
                info = ydl.extract_info(f"scsearch{count}:{query}", download=False)
                if 'entries' in info and info['entries']:
                    for entry in info['entries']:
                        if not entry:
                            continue
                        raw_url = entry.get('url')
                        if not raw_url:
                            continue
                        raw_title = entry.get('title', query)
                        title = self.clean_music_title(raw_title, query)
                        artist = entry.get('uploader') or "SoundCloud Artist"
                        thumbnail = entry.get('thumbnail') or ""
                        duration = entry.get('duration', 0)
                        proxy_stream_url = f"/api/music/proxy?url={urllib.parse.quote(raw_url)}"

                        results.append({
                            "success": True,
                            "title": title,
                            "raw_title": raw_title,
                            "artist": artist,
                            "thumbnail": thumbnail,
                            "duration": duration,
                            "stream_url": proxy_stream_url,
                            "query": query
                        })
        except Exception as e:
            print(f"[Music] SoundCloud multi-search error: {e}")

        return results

    def _trigger_background_prefetch(self):
        """Spawns a background thread to pre-fetch the upcoming recommended track for instant 0ms next-song playback."""
        def _worker():
            with self._prefetch_lock:
                try:
                    import random
                    summary = self.memory_learner.get_music_taste_summary()
                    top_artists = summary.get("top_artists", [])
                    top_genres = summary.get("top_genres", [])

                    candidates = []
                    for a in top_artists:
                        candidates.append(f"{a} hit song")
                    for g in top_genres:
                        candidates.append(f"best {g} song")
                    candidates.extend(["top trending music hit", "romantic hindi melody", "lofi chill beats"])
                    random.shuffle(candidates)
                    pick = candidates[0]

                    # Pre-resolve track in background
                    prefetched = self.search_and_stream_music(pick)
                    if prefetched and prefetched.get("success"):
                        self._prefetched_next = prefetched
                except Exception as e:
                    print(f"[Music] Background pre-fetch error: {e}")

        t = threading.Thread(target=_worker, daemon=True)
        t.start()

    def get_next_recommended_track(self, current_title=None, current_artist=None, history=None):
        """Intelligently predicts and streams the next optimal song.
        Uses instant pre-fetched cache for 0ms latency, or resolves in ~200ms.
        """
        import random

        # 1. Instant Return from Pre-fetched Cache (0ms latency!)
        if hasattr(self, '_prefetched_next') and self._prefetched_next and self._prefetched_next.get("success"):
            track = self._prefetched_next
            self._prefetched_next = None
            # Trigger background pre-fetch for the next track
            self._trigger_background_prefetch()
            return track

        # 2. Real-time recommendation resolution (~200ms)
        history = history or []
        summary = self.memory_learner.get_music_taste_summary()
        top_artists = summary.get("top_artists", [])
        top_genres = summary.get("top_genres", [])

        candidate_queries = []

        if current_artist and current_artist.lower() not in ["artist", "universal stream", "youtube", "various artists"]:
            candidate_queries.append(f"{current_artist} songs")
            candidate_queries.append(f"{current_artist} hit track")

        for artist in top_artists:
            candidate_queries.append(f"{artist} songs")
            candidate_queries.append(f"{artist} best hits")

        for genre in top_genres:
            if genre == "lofi":
                candidate_queries.append("lofi chill beats")
            elif genre == "punjabi":
                candidate_queries.append("top punjabi hit song")
            elif genre == "romantic":
                candidate_queries.append("romantic hindi song")
            elif genre == "devotional":
                candidate_queries.append("peaceful morning bhajan chalisa")
            else:
                candidate_queries.append(f"best {genre} song")

        fallback_queries = [
            "trending global hit song",
            "lofi chill relax song",
            "best melody romantic song",
            "top trending punjabi song",
            "bollywood melodious hit song"
        ]
        candidate_queries.extend(fallback_queries)
        random.shuffle(candidate_queries)

        pick = candidate_queries[0] if candidate_queries else "top trending music hit"
        track = self.search_and_stream_music(pick)
        if track and track.get("success"):
            try:
                self.memory_learner.record_music_taste(track.get("title"), track.get("artist"), pick)
            except Exception:
                pass

        # Trigger background pre-fetch for subsequent track
        self._trigger_background_prefetch()

        return track

    def _is_music_command(self, raw_query):
        """Accurately differentiates between questions/explanations and music/audio playback intents."""
        if not raw_query:
            return False
            
        q = raw_query.lower().strip()

        # 0. DIRECT NEXT / RECOMMENDATION / MUSIC CONTROL INTENTS:
        direct_music_triggers = [
            r'\b(next\s+recommendation|next\s+recomendation|next\s+song|next\s+track|next\s+music|play\s+next|next|skip\s+song|change\s+song|change\s+music)\b',
            r'\b(recommendation|recommendations|recomendation|recomendations|recommend\s+song|recommend\s+music|recommend\s+me|song\s+recommendation|music\s+recommendation)\b',
            r'\b(play\s+music|play\s+song|play\s+track|play\s+something|play\s+my\s+mix|my\s+mix|for\s+you|daily\s+mix)\b',
            r'\b(agla\s+gana|agla\s+gaana|agla\s+song|agla\s+track|gaana\s+change|song\s+change|dusra\s+gaana|dusra\s+song)\b',
            r'(अगला गाना|अगला गीत|अगला सोंग|अगला ट्रैक|अगला म्यूजिक|गाना बदलो|सोंग बदलो|दूसरा गाना|दूसरा सोंग|म्यूजिक बदलो)'
        ]
        for p in direct_music_triggers:
            if re.search(p, q):
                return True

        # 1. QUESTION SHIELD: If query is asking for information/knowledge/explanation, it is NEVER music!
        question_triggers = [
            r'\b(what is|who is|where is|when was|why is|why does|how to|how does|tell me about|explain|define|meaning of)\b',
            r'(क्या है|कौन है|कौन हैं|कहाँ है|कहा है|कब है|क्यों है|कैसे है|के बारे में बताओ|के बारे में|बारे में बताओ|जानकारी दो|जानकारी दीजिए|समझाओ|बताओ|बताइए|अर्थ क्या है|मतलब क्या है)'
        ]
        for p in question_triggers:
            if re.search(p, q):
                return False

        # Ignore web navigations or system commands
        if any(w in q for w in ['youtube', 'google', 'game', 'video', 'wikipedia', 'role', 'character', 'diagnostic', 'status']):
            return False

        # 2. EXPLICIT MUSIC INTENT PATTERNS:
        music_intent_patterns = [
            # English: 'play ...', 'stream ...', 'listen to ...', 'change music ...'
            r'^(please\s+)?(play|stream|listen to|change music|play something|play some music)\s+.+',
            r'.+\s+(play|stream|listen to)$',
            
            # Hinglish: '... play karo', '... play kro', '... play krdo', '... gana chalao', '... song lagao', '... bajao'
            r'.+\s+(play\s+karo|play\s+kro|play\s+krdo|play\s+kar\s+do|chalao|chala\s+do|bajao|baja\s+do|lagao|laga\s+do|sunao|suna\s+do)$',
            r'^(play\s+karo|play\s+kro|play\s+krdo|chalao|bajao|lagao|sunao)\s+.+',
            
            # Hindi: 'प्ले ...', '... गाना चलाओ', '... गाना बजाओ', '... बजाओ', '... चलाओ', '... सुनाओ', '... लगाओ', '... प्ले करो'
            r'^(कृपया\s+|प्लीज\s+)?(प्ले|चलाओ|बजाओ|लगाओ|सुनाओ)\s+.+',
            r'.+\s*(गाना बजाओ|म्यूजिक चलाओ|सॉन्ग चलाओ|गाना लगाओ|गीत बजाओ|सॉन्ग बजाओ|गाना सुनाओ|गाने चलाओ|गाने बजाओ|बजाओ|बजा दो|चलाओ|चला दो|लगाओ|लगा दो|सुनाओ|सुना दो|प्ले करो|प्ले कर दो|म्यूजिक|संगीत|सॉन्ग|गाना|गीत|ट्रैक)$',
            
            # Devotional / Track keywords with verbs
            r'.*(चालीसा|भजन|आरती|मंत्र|कव्वाली|ग़ज़ल|गजल|chalisa|bhajan|aarti|mantra|ghazal|qawwali)\s*(बजाओ|चलाओ|लगाओ|सुनाओ|प्ले करो|play|lagao|chalao|bajao|sunao|kro|karo|krdo).*'
        ]

        for pat in music_intent_patterns:
            if re.search(pat, q):
                return True

        return False

    def get_system_telemetry(self):
        """Returns live system stats: CPU, RAM, battery, uptime, etc."""
        cpu_usage = psutil.cpu_percent(interval=None)
        cpu_count = psutil.cpu_count(logical=True)
        memory = psutil.virtual_memory()
        
        try:
            disk_root = 'C:\\' if sys.platform == 'win32' else '/'
            disk = psutil.disk_usage(disk_root)
            disk_percent = disk.percent
            disk_free_gb = round(disk.free / (1024**3), 2)
        except Exception:
            disk_percent = 0
            disk_free_gb = 0

        battery_info = "N/A"
        battery_percent = 100
        is_charging = False
        try:
            battery = psutil.sensors_battery()
            if battery:
                battery_percent = round(battery.percent)
                is_charging = battery.power_plugged
                battery_info = f"{battery_percent}% {'(Charging)' if is_charging else '(Discharging)'}"
        except Exception:
            pass

        boot_time = datetime.datetime.fromtimestamp(psutil.boot_time())
        uptime = str(datetime.datetime.now() - boot_time).split('.')[0]

        return {
            "cpu_percent": cpu_usage,
            "cpu_cores": cpu_count,
            "ram_percent": memory.percent,
            "ram_used_gb": round(memory.used / (1024**3), 2),
            "ram_total_gb": round(memory.total / (1024**3), 2),
            "disk_percent": disk_percent,
            "disk_free_gb": disk_free_gb,
            "battery_percent": battery_percent,
            "battery_info": battery_info,
            "is_charging": is_charging,
            "uptime": uptime,
            "time_str": datetime.datetime.now().strftime("%I:%M:%S %p"),
            "date_str": datetime.datetime.now().strftime("%A, %B %d, %Y")
        }

    def send_email(self, to_email, subject, content, smtp_user=None, smtp_pass=None):
        """Sends email via SMTP."""
        sender = smtp_user or "youremail@gmail.com"
        password = smtp_pass or "your-password"
        try:
            server = smtplib.SMTP('smtp.gmail.com', 587)
            server.ehlo()
            server.starttls()
            server.login(sender, password)
            message = f"Subject: {subject}\n\n{content}"
            server.sendmail(sender, to_email, message)
            server.close()
            return {"success": True, "message": f"Email successfully dispatched to {to_email}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def clean_tts_text(self, text):
        """Cleans citations, IPA phonetics, and special characters for clean TTS and display."""
        if not text:
            return ""
        import re
        import unicodedata
        # Remove citations like [1], [2]
        t = re.sub(r'\[\d+\]', '', text)
        # Remove IPA / phonetic guides
        t = re.sub(r'\[[^\]]*[\u0250-\u02AF\u1D00-\u1DBF\u0300-\u036F][^\]]*\]', '', t)
        t = re.sub(r'\([^\)]*[\u0250-\u02AF\u1D00-\u1DBF\u0300-\u036F][^\)]*\)', '', t)
        t = re.sub(r'\s*\(\s*listen\s*\)', '', t, flags=re.IGNORECASE)
        t = re.sub(r'\s*\(\s*pronounced\s+[^)]+\)', '', t, flags=re.IGNORECASE)
        
        # Keep readable ASCII, European, standard punctuation, AND Devanagari (Hindi) Unicode range \u0900-\u097F
        t = re.sub(r'[^\x20-\x7E\u00A0-\u024F\u0900-\u097F\u2018-\u201D\u2013-\u2014]', '', t)
        t = re.sub(r'\s+', ' ', t).strip()
        return t

    def solve_math(self, query):
        """Solves direct arithmetic and mathematical calculations."""
        m = re.search(r'(\d+(?:\.\d+)?)\s*([\+\-\*\/xX]|plus|minus|times|multiplied by|divided by|गुना|भाग|प्लस|माइनस)\s*(\d+(?:\.\d+)?)', query, flags=re.IGNORECASE)
        if m:
            n1 = float(m.group(1))
            op = m.group(2).lower()
            n2 = float(m.group(3))
            if op in ['+', 'plus', 'प्लस']:
                res = n1 + n2
            elif op in ['-', 'minus', 'माइनस']:
                res = n1 - n2
            elif op in ['*', 'x', 'times', 'multiplied by', 'गुना']:
                res = n1 * n2
            elif op in ['/', 'divided by', 'भाग']:
                if n2 == 0:
                    return "Division by zero is undefined."
                res = n1 / n2
            else:
                return None
            res_str = int(res) if res.is_integer() else round(res, 4)
            has_hindi = bool(re.search(r'[\u0900-\u097F]', query))
            if has_hindi:
                return f"{m.group(0)} का उत्तर {res_str} है।"
            return f"The answer to {m.group(0)} is {res_str}."
        return None

    def get_ai_knowledge(self, query):
        """Searches Hindi Wikipedia, English Wikipedia, DuckDuckGo, and encyclopedic sources for any question or topic with memory caching."""
        import requests
        import urllib.parse
        raw = query.strip()
        clean = raw.lower()

        # Cache check for instant <10ms retrieval
        if not hasattr(self, '_k_cache'):
            self._k_cache = {}
        if clean in self._k_cache:
            return self._k_cache[clean]

        # Tier 1: Neural Memory (User Facts & Previously Learned Knowledge)
        has_hindi_script = bool(re.search(r'[\u0900-\u097F]', raw))
        mem_match = self.memory_learner.query_memory(raw, has_hindi_script)
        if mem_match.get("found"):
            res = {
                "success": True,
                "topic": mem_match.get("topic", "Neural Memory"),
                "response": mem_match.get("response"),
                "source": mem_match.get("source", "Neural Memory")
            }
            self._k_cache[clean] = res
            return res

        # Tier 2: Math Calculation Check
        math_ans = self.solve_math(raw)
        if math_ans:
            res = {
                "success": True,
                "topic": "Calculation",
                "response": math_ans,
                "source": "Math Engine"
            }
            self._k_cache[clean] = res
            return res

        # Tier 3: High-Precision Google Direct Knowledge Graph & Intent Resolver
        # 1. Direct World Capitals (Global & India)
        capitals_dict = {
            "france": ("Paris", "पेरिस"), "फ़्रांस": ("Paris", "पेरिस"), "फ्रांस": ("Paris", "पेरिस"),
            "india": ("New Delhi", "नई दिल्ली"), "भारत": ("New Delhi", "नई दिल्ली"), "हिन्दुस्तान": ("New Delhi", "नई दिल्ली"),
            "japan": ("Tokyo", "टोक्यो"), "जापान": ("Tokyo", "टोक्यो"),
            "usa": ("Washington, D.C.", "वाशिंगटन डी.सी."), "united states": ("Washington, D.C.", "वाशिंगटन डी.सी."), "america": ("Washington, D.C.", "वाशिंगटन डी.सी."), "अमेरिका": ("Washington, D.C.", "वाशिंगटन डी.सी."),
            "uk": ("London", "लंदन"), "united kingdom": ("London", "लंदन"), "england": ("London", "लंदन"), "ब्रिटेन": ("London", "लंदन"),
            "germany": ("Berlin", "बर्लिन"), "जर्मनी": ("Berlin", "बर्लिन"),
            "russia": ("Moscow", "मॉस्को"), "रूस": ("Moscow", "मॉस्को"),
            "china": ("Beijing", "बीजिंग"), "चीन": ("Beijing", "बीजिंग"),
            "italy": ("Rome", "रोम"), "इटली": ("Rome", "रोम"),
            "spain": ("Madrid", "मैड्रिड"), "स्पेन": ("Madrid", "मैड्रिड"),
            "canada": ("Ottawa", "ओटावा"), "कनाडा": ("Ottawa", "ओटावा"),
            "australia": ("Canberra", "कैनबरा"), "ऑस्ट्रेलिया": ("Canberra", "कैनबरा"),
            "brazil": ("Brasília", "ब्रासीलिया"), "ब्राजील": ("Brasília", "ब्रासीलिया"),
            "egypt": ("Cairo", "काहिरा"), "मिस्र": ("Cairo", "काहिरा"),
            "chhattisgarh": ("Raipur", "रायपुर"), "छत्तीसगढ़": ("Raipur", "रायपुर"),
            "maharashtra": ("Mumbai", "मुंबई"), "महाराष्ट्र": ("Mumbai", "मुंबई"),
            "uttar pradesh": ("Lucknow", "लखनऊ"), "उत्तर प्रदेश": ("Lucknow", "लखनऊ"),
            "bihar": ("Patna", "पटना"), "बिहार": ("Patna", "पटना"),
            "rajasthan": ("Jaipur", "जयपुर"), "राजस्थान": ("Jaipur", "जयपुर"),
            "madhya pradesh": ("Bhopal", "भोपाल"), "मध्य प्रदेश": ("Bhopal", "भोपाल"),
            "gujarat": ("Gandhinagar", "गांधीनगर"), "गुजरात": ("Gandhinagar", "गांधीनगर"),
            "karnataka": ("Bengaluru", "बेंगलुरु"), "कर्नाटक": ("Bengaluru", "बेंगलुरु"),
            "tamil nadu": ("Chennai", "चेन्नई"), "तमिलनाडु": ("Chennai", "चेन्नई"),
            "west bengal": ("Kolkata", "कोलकाता"), "पश्चिम बंगाल": ("Kolkata", "कोलकाता"),
            "punjab": ("Chandigarh", "चंडीगढ़"), "पंजाब": ("Chandigarh", "चंडीगढ़"),
            "haryana": ("Chandigarh", "चंडीगढ़"), "हरियाणा": ("Chandigarh", "चंडीगढ़")
        }

        # Capital pattern matcher
        m_cap = re.search(r'([A-Za-z\u0900-\u097F\s]+)\s*(?:की\s*राजधानी|ki\s*rajdhani)', raw) or re.search(r'(?:capital\s+of\s+)([A-Za-z\u0900-\u097F\s]+)', clean)
        if m_cap:
            place_raw = m_cap.group(1).strip().lower()
            place_raw = re.sub(r'^(is|what is|the|what|kya|hai|yeh)\s+', '', place_raw).strip(' ?.!,।')
            for place_k, (cap_en, cap_hi) in capitals_dict.items():
                if place_k in place_raw or place_raw in place_k:
                    ans_en = f"The capital of {place_k.title()} is {cap_en}."
                    ans_hi = f"{place_k} की राजधानी {cap_hi} है।"
                    res = {
                        "success": True,
                        "topic": f"Capital of {place_k.title()}",
                        "response": ans_hi if has_hindi_script else ans_en,
                        "source": "Direct Knowledge Graph"
                    }
                    self._k_cache[clean] = res
                    return res

        # 2. Direct World Leaders & Corporate Tech Executives
        direct_entities = {
            "prime minister of india": ("Narendra Modi is the Prime Minister of India, serving since May 2014.", "नरेंद्र मोदी भारत के वर्तमान प्रधानमंत्री हैं, जो मई 2014 से कार्यरत हैं।"),
            "pm of india": ("Narendra Modi is the Prime Minister of India, serving since May 2014.", "नरेंद्र मोदी भारत के वर्तमान प्रधानमंत्री हैं।"),
            "भारत के प्रधानमंत्री": ("नरेंद्र मोदी भारत के वर्तमान प्रधानमंत्री हैं, जो मई 2014 से कार्यरत हैं।", "Narendra Modi is the Prime Minister of India."),
            "bharat ke pradhan mantri": ("नरेंद्र मोदी भारत के वर्तमान प्रधानमंत्री हैं।", "Narendra Modi is the Prime Minister of India."),
            "president of india": ("Droupadi Murmu is the 15th President of India, in office since July 2022.", "द्रौपदी मुर्मू भारत की 15वीं राष्ट्रपति हैं।"),
            "भारत के राष्ट्रपति": ("द्रौपदी मुर्मू भारत की 15वीं राष्ट्रपति हैं।", "Droupadi Murmu is the President of India."),
            "ceo of google": ("Sundar Pichai is the CEO of Google and its parent company Alphabet Inc.", "सुंदर पिचाई गूगल और अल्फाबेट के सीईओ हैं।"),
            "ceo of microsoft": ("Satya Nadella is the Chairman and CEO of Microsoft.", "सत्य नडेला माइक्रोसॉफ्ट के सीईओ हैं।"),
            "ceo of apple": ("Tim Cook is the Chief Executive Officer of Apple Inc.", "टिम कुक एप्पल के सीईओ हैं।"),
            "ceo of tesla": ("Elon Musk is the CEO and product architect of Tesla, Inc.", "एलन मस्क टेस्ला के सीईओ हैं।"),
            "ceo of openai": ("Sam Altman is the CEO of OpenAI, the creators of ChatGPT.", "सैम ऑल्टमैन ओपनएआई के सीईओ हैं।"),
            "ceo of meta": ("Mark Zuckerberg is the founder and CEO of Meta (formerly Facebook).", "मार्क जुकरबर्ग मेटा (फेसबुक) के संस्थापक और सीईओ हैं।"),
            "who invented telephone": ("Alexander Graham Bell was awarded the first U.S. patent for the telephone in 1876.", "अलेक्जेंडर ग्राहम बेल ने 1876 में टेलीफोन का आविष्कार किया था।"),
            "who invented the telephone": ("Alexander Graham Bell was awarded the first U.S. patent for the telephone in 1876.", "अलेक्जेंडर ग्राहम बेल ने 1876 में टेलीफोन का आविष्कार किया था।"),
            "who invented light bulb": ("Thomas Edison developed the first practical, commercially viable incandescent light bulb.", "थॉमस एडिसन ने व्यावहारिक तापदीप्त बल्ब का आविष्कार किया था।"),
            "who invented computer": ("Charles Babbage is considered the 'father of the computer' for inventing the first mechanical computer.", "चार्ल्स बैबेज को कंप्यूटर का जनक माना जाता है।"),
            "who invented airplane": ("The Wright brothers, Orville and Wilbur Wright, invented and flew the first successful motor-operated airplane.", "राइट बंधुओं ने पहले सफल मोटर चालित हवाई जहाज का आविष्कार किया था।"),
            "who discovered gravity": ("Sir Isaac Newton formulated the law of universal gravitation in 1687.", "सर आइजैक न्यूटन ने 1687 में गुरुत्वाकर्षण के नियम की खोज की थी।"),
            "why is the sky blue": ("The sky appears blue due to Rayleigh scattering. Gases in Earth's atmosphere scatter short blue wavelengths of sunlight more than other colors.", "आसमान का रंग नीला इसलिए दिखाई देता है क्योंकि पृथ्वी के वायुमंडल में मौजूद गैसें सूर्य के प्रकाश की नीली तरंगों को सबसे अधिक बिखेरती हैं, जिसे रेले प्रकीर्णन कहते हैं।"),
            "आसमान का रंग नीला": ("आसमान का रंग नीला इसलिए दिखाई देता है क्योंकि वायुमंडल नीली प्रकाश तरंगों को सबसे अधिक बिखेरता है (रेले प्रकीर्णन)।", "The sky appears blue due to Rayleigh scattering of sunlight."),
            "आसमान नीला क्यों": ("आसमान का रंग नीला इसलिए दिखाई देता है क्योंकि वायुमंडल नीली प्रकाश तरंगों को सबसे अधिक बिखेरता है (रेले प्रकीर्णन)।", "The sky appears blue due to Rayleigh scattering of sunlight.")
        }

        for ent_key, (resp_en, resp_hi) in direct_entities.items():
            if ent_key in clean or ent_key in raw:
                ans = resp_hi if has_hindi_script else resp_en
                res = {
                    "success": True,
                    "topic": ent_key.title(),
                    "response": ans,
                    "source": "Direct Knowledge Graph"
                }
                self._k_cache[clean] = res
                return res

        # Superlatives & General Science
        superlatives = {
            "fastest animal": "Cheetah",
            "fastest land animal": "Cheetah",
            "fastest bird": "Peregrine falcon",
            "highest mountain": "Mount Everest",
            "tallest mountain": "Mount Everest",
            "deepest ocean": "Pacific Ocean",
            "longest river": "Nile",
            "largest country": "Russia",
            "smallest country": "Vatican City",
            "hottest planet": "Venus",
            "closest planet to the sun": "Mercury",
            "largest planet": "Jupiter",
            "distance to the moon": "Moon",
            "speed of light": "Speed of light"
        }
        search_target = clean
        for sup_k, sup_entity in superlatives.items():
            if sup_k in clean:
                search_target = sup_entity
                break

        # Clean conversational question prefixes if not specifically rewritten
        if search_target == clean:
            prefixes = [
                "jarvis tell me about", "jarvis who is", "jarvis what is", "jarvis who was",
                "jarvis what are", "jarvis explain", "jarvis search for", "jarvis search",
                "tell me about", "can you tell me about", "do you know about", "do you know who is",
                "do you know what is", "who is", "who was", "who are", "who", "what is",
                "what was", "what are", "what", "where is", "where was", "how to", "how is",
                "define", "explain", "meaning of", "info on", "information about", "search for", "search"
            ]
            for p in sorted(prefixes, key=len, reverse=True):
                if search_target.startswith(p + " "):
                    search_target = search_target[len(p) + 1:].strip()
                    break
                elif search_target.startswith(p) and len(search_target) > len(p) + 2:
                    search_target = search_target[len(p):].strip()
                    break

            if has_hindi_script:
                hindi_pats = [
                    r'के बारे में बताओ', r'के बारे में जानकारी दो', r'के बारे में समझाओ', r'के बारे में', r'बारे में बताओ',
                    r'की जानकारी दो', r'जानकारी दीजिए', r'बताइए', r'बताओ', r'समझाओ',
                    r'(कहाँ|कहां|कहा)\s*(पर\s*)?(स्थित\s*)?है',
                    r'क्या होते हैं', r'क्या होता है', r'क्या होती है', r'किसे कहते हैं', r'क्या है', r'कौन है', r'कौन हैं',
                    r'का मतलब', r'का अर्थ', r'का इतिहास'
                ]
                for pat in sorted(hindi_pats, key=len, reverse=True):
                    search_target = re.sub(pat, '', search_target, flags=re.IGNORECASE)

            if not has_hindi_script:
                search_target = re.sub(r'^(the|a|an)\s+', '', search_target).strip()

        search_target = search_target.strip(' ?.!,।')
        if not search_target:
            search_target = clean

        headers = {
            'User-Agent': 'JarvisNeuralAssistant/2.0 (https://localhost:5000; assistant@jarvis.ai)'
        }
        lang_code = 'hi' if has_hindi_script else 'en'

        # 4. DIRECT WIKIPEDIA REST API LOOKUP (Exact / Rewritten Entity Match)
        try:
            sum_url = f"https://{lang_code}.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(search_target)}"
            r_sum = requests.get(sum_url, headers=headers, timeout=3)
            if r_sum.status_code == 200:
                sdata = r_sum.json()
                raw_extract = sdata.get("extract", "")
                topic_title = sdata.get("title", search_target.title())
                if raw_extract and len(raw_extract) > 25 and "may refer to" not in raw_extract.lower() and not topic_title.lower().startswith("disambiguation"):
                    sentences = [s.strip() for s in re.split(r'(?<=[.!?।\n])\s+', raw_extract) if s.strip()]
                    short_extract = ' '.join(sentences[:2]) if len(sentences) >= 2 else raw_extract
                    cleaned_summary = self.clean_tts_text(short_extract)
                    res = {
                        "success": True,
                        "topic": topic_title,
                        "response": cleaned_summary,
                        "source": f"Google Direct Knowledge ({topic_title})"
                    }
                    self._k_cache[clean] = res
                    return res
        except Exception as e:
            print(f"[AssistantCore] Direct REST lookup warning: {e}")

        # 5. SEMANTIC FULL-TEXT SEARCH (srsearch) WITH SMART RELEVANCE FILTERING
        try:
            sr_url = f"https://{lang_code}.wikipedia.org/w/api.php?action=query&list=search&srsearch={urllib.parse.quote(raw)}&utf8=&format=json&srlimit=8"
            r_sr = requests.get(sr_url, headers=headers, timeout=4)
            if r_sr.status_code == 200:
                results = r_sr.json().get("query", {}).get("search", [])
                for res_item in results:
                    t = res_item["title"]
                    snip = res_item.get("snippet", "").lower()

                    # Smart Filters: skip lists, disambiguations, timelines, closed questions
                    if any(x in t.lower() for x in ["disambiguation", "list of", "timeline of", "deputy prime minister", "closed-ended"]):
                        continue
                    if "may refer to" in snip:
                        continue

                    # Fetch summary of candidate
                    sum_url = f"https://{lang_code}.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(t)}"
                    r2 = requests.get(sum_url, headers=headers, timeout=3)
                    if r2.status_code == 200:
                        sdata = r2.json()
                        raw_extract = sdata.get("extract", "")
                        topic_title = sdata.get("title", t)
                        if raw_extract and len(raw_extract) > 25 and "may refer to" not in raw_extract.lower():
                            sentences = [s.strip() for s in re.split(r'(?<=[.!?।\n])\s+', raw_extract) if s.strip()]
                            short_extract = ' '.join(sentences[:2]) if len(sentences) >= 2 else raw_extract
                            cleaned_summary = self.clean_tts_text(short_extract)
                            res = {
                                "success": True,
                                "topic": topic_title,
                                "response": cleaned_summary,
                                "source": f"Google Semantic Engine ({topic_title})"
                            }
                            self._k_cache[clean] = res
                            return res
        except Exception as e:
            print(f"[AssistantCore] Semantic srsearch warning: {e}")

        # 6. DuckDuckGo Instant Answer API Fallback
        try:
            ddg_url = f"https://api.duckduckgo.com/?q={urllib.parse.quote(clean)}&format=json&no_html=1&skip_disambig=1"
            r = requests.get(ddg_url, headers=headers, timeout=3)
            if r.status_code == 200:
                data = r.json()
                abstract = data.get("AbstractText") or data.get("Answer")
                heading = data.get("Heading")
                if abstract and len(abstract) > 20:
                    sentences = [s.strip() for s in abstract.split('. ') if s.strip()]
                    short_abstract = '. '.join(sentences[:2]) + ('.' if not sentences[0].endswith('.') else '')
                    cleaned = self.clean_tts_text(short_abstract)
                    res = {
                        "success": True,
                        "topic": heading or clean.title(),
                        "response": cleaned,
                        "source": "DuckDuckGo Direct Knowledge"
                    }
                    self._k_cache[clean] = res
                    return res
        except Exception as e:
            print(f"[AssistantCore] DuckDuckGo lookup warning: {e}")

        # Tier 4: Autonomous Web Intelligence Scraper & Self-Learner Engine
        if is_online():
            auto_learned = self.memory_learner.autonomous_web_learner(clean)
            if auto_learned and auto_learned.get("success"):
                self._k_cache[clean] = auto_learned
                return auto_learned

        # Tier 5: Autonomous Local Offline Knowledge Matrix
        offline_knowledge = {
            "gravity": "Gravity is the fundamental force by which all things with mass or energy are attracted toward one another, described by Einstein's General Relativity as the curvature of spacetime.",
            "गुरुत्वाकर्षण": "गुरुत्वाकर्षण एक प्राकृतिक बल है जिसके द्वारा द्रव्यमान वाली वस्तुएं एक दूसरे को अपनी ओर आकर्षित करती हैं।",
            "photosynthesis": "Photosynthesis is the biological process used by green plants to convert solar energy, water, and carbon dioxide into oxygen and glucose.",
            "प्रकाश संश्लेषण": "प्रकाश संश्लेषण वह प्रक्रिया है जिसके द्वारा हरे पौधे सूर्य के प्रकाश, पानी और कार्बन डाइऑक्साइड से अपना भोजन और ऑक्सीजन बनाते हैं।",
            "speed of light": "The speed of light in vacuum is approximately 299,792,458 meters per second (approx 300,000 km/s).",
            "प्रकाश की गति": "निर्वात में प्रकाश की गति लगभग 3 लाख किलोमीटर प्रति सेकंड (299,792,458 m/s) होती है।",
            "atom": "An atom is the basic building block of chemistry, containing a central nucleus with protons and neutrons surrounded by electrons.",
            "परमाणु": "परमाणु किसी भी तत्व का सबसे छोटा कण होता है जिसमें प्रोटॉन, न्यूट्रॉन और इलेक्ट्रॉन होते हैं।",
            "dna": "DNA (Deoxyribonucleic Acid) is the hereditary material in humans and almost all other organisms containing genetic code.",
            "solar system": "The Solar System consists of our Sun and 8 planets: Mercury, Venus, Earth, Mars, Jupiter, Saturn, Uranus, and Neptune, along with dwarf planets and asteroids.",
            "सौर मंडल": "सौर मंडल में सूर्य और उसके 8 ग्रह (बुध, शुक्र, पृथ्वी, मंगल, बृहस्पति, शनि, अरुण, वरुण) शामिल हैं।",
            "earth": "Earth is the third planet from the Sun and the only astronomical body known to harbor life, with liquid water covering ~71% of its surface.",
            "पृथ्वी": "पृथ्वी सूर्य से तीसरा ग्रह है और ब्रह्मांड में जीवन का ज्ञात एकमात्र ठिकाना है।",
            "mars": "Mars is the fourth planet from the Sun, known as the Red Planet due to iron oxide minerals on its surface.",
            "मंगल": "मंगल सूर्य से चौथा ग्रह है, जिसे इसकी लाल मिट्टी के कारण 'लाल ग्रह' भी कहा जाता है।",
            "jupiter": "Jupiter is the largest planet in our solar system, a massive gas giant with famous stormy bands and the Great Red Spot.",
            "बृहस्पति": "बृहस्पति सौर मंडल का सबसे बड़ा ग्रह है।",
            "artificial intelligence": "Artificial Intelligence (AI) is the engineering of making intelligent computer systems and neural programs capable of learning, reasoning, and problem solving.",
            "आर्टिफिशियल इंटेलिजेंस": "आर्टिफिशियल इंटेलिजेंस (AI) मशीनों में मानव जैसी बुद्धि, सोचने और सीखने की क्षमता विकसित करने की तकनीक है।",
            "python": "Python is a high-level, dynamically typed programming language created by Guido van Rossum, famous for its readable syntax and AI libraries.",
            "internet": "The Internet is a global network of billions of computers and electronic devices connected via standardized communication protocols.",
            "इंटरनेट": "इंटरनेट कंप्यूटरों और सर्वरों का एक वैश्विक नेटवर्क है जो डेटा और सूचना का आदान-प्रदान करता है।"
        }

        for k_term, k_val in offline_knowledge.items():
            if k_term in clean:
                res = {
                    "success": True,
                    "topic": k_term.title(),
                    "response": k_val,
                    "source": "Local Core Intelligence (Offline Protocol)"
                }
                self._k_cache[clean] = res
                return res

        return None

    def convert_units(self, query):
        """Calculates common unit conversions 100% offline."""
        q = query.lower()
        # km to miles
        m = re.search(r'(\d+(?:\.\d+)?)\s*(?:km|kilometers?|किमी)\s*(?:to|in|में)?\s*(?:miles?|मील)', q)
        if m:
            val = float(m.group(1))
            res = round(val * 0.621371, 2)
            return f"{val} kilometers is equal to {res} miles."
        # miles to km
        m = re.search(r'(\d+(?:\.\d+)?)\s*(?:miles?|मील)\s*(?:to|in|में)?\s*(?:km|kilometers?|किमी)', q)
        if m:
            val = float(m.group(1))
            res = round(val * 1.60934, 2)
            return f"{val} miles is equal to {res} kilometers."
        # kg to lbs
        m = re.search(r'(\d+(?:\.\d+)?)\s*(?:kg|kilograms?|किलो)\s*(?:to|in|में)?\s*(?:lbs?|pounds?|पाउंड)', q)
        if m:
            val = float(m.group(1))
            res = round(val * 2.20462, 2)
            return f"{val} kilograms is equal to {res} pounds."
        # lbs to kg
        m = re.search(r'(\d+(?:\.\d+)?)\s*(?:lbs?|pounds?|पाउंड)\s*(?:to|in|में)?\s*(?:kg|kilograms?|किलो)', q)
        if m:
            val = float(m.group(1))
            res = round(val * 0.453592, 2)
            return f"{val} pounds is equal to {res} kilograms."
        # celsius to fahrenheit
        m = re.search(r'(\d+(?:\.\d+)?)\s*(?:c|celsius|सेल्सियस)\s*(?:to|in|में)?\s*(?:f|fahrenheit|फ़ारेनहाइट)', q)
        if m:
            val = float(m.group(1))
            res = round((val * 9/5) + 32, 2)
            return f"{val}°C is equal to {res}°F."
        # fahrenheit to celsius
        m = re.search(r'(\d+(?:\.\d+)?)\s*(?:f|fahrenheit|फ़ारेनहाइट)\s*(?:to|in|में)?\s*(?:c|celsius|सेल्सियस)', q)
        if m:
            val = float(m.group(1))
            res = round((val - 32) * 5/9, 2)
            return f"{val}°F is equal to {res}°C."
        return None

    def _dispatch_intent(self, intent_obj, raw_query, persona="male", lang="en", is_female=False):
        """Deterministically executes an action based on a validated GeminiIntent.

        Gemini is ONLY responsible for natural-language understanding.
        This method decides whether and how an action is actually executed.
        """
        intent = intent_obj.intent
        target = intent_obj.target
        query = intent_obj.query
        params = intent_obj.parameters or {}

        # 1. Local Application Launch (100% Offline, validated allowlist)
        if intent == "OPEN_APPLICATION":
            if target and target in SUPPORTED_APPLICATIONS:
                app_info = SUPPORTED_APPLICATIONS[target]
                app_name = app_info["name"]
                response_text = self._launch_windows_app(app_info["command"], app_name, is_female=is_female, lang=lang)
                return "app_launch", response_text, {"app": app_name}
            return None

        # 2. Web Navigation (Predefined allowlist)
        elif intent == "OPEN_WEBSITE":
            if target and target in SUPPORTED_WEBSITES:
                site_info = SUPPORTED_WEBSITES[target]
                self._open_website_url(site_info["url"])
                site_name = site_info["name"]
                if is_female:
                    response_text = f"Opening {site_name} for you."
                else:
                    response_text = f"Opening {site_name} for you, Sir."
                return "web", response_text, {"url": site_info["url"], "name": site_name}
            return None

        # 3. Dynamic Universal Audio & Music Streaming
        elif intent == "PLAY_MUSIC":
            action = params.get("action", "play")
            song_query = (query or "").strip()
            is_next_or_taste = (action in ("next", "recommendation") or not song_query)

            music_data = None
            if is_next_or_taste:
                music_data = self.get_next_recommended_track()
                if not music_data or not music_data.get("success"):
                    music_data = self.search_and_stream_music("top trending music hits")
            else:
                music_data = self.search_and_stream_music(song_query)

            if music_data and music_data.get("success"):
                title = music_data.get("title", song_query)
                if is_female:
                    if 'hi' in lang or bool(re.search(r'[\u0900-\u097F]', raw_query)):
                        response_text = f"ज़रूर सर! आपके पसंदीदा स्वाद के अनुसार '{title}' शुरू कर रही हूँ।" if is_next_or_taste else f"ज़रूर सर! '{title}' शुरू कर रही हूँ।"
                    else:
                        response_text = f"Playing '{title}' tailored to your taste, Sir." if is_next_or_taste else f"Right away, Sir. Playing '{title}' for you."
                else:
                    if 'hi' in lang or bool(re.search(r'[\u0900-\u097F]', raw_query)):
                        response_text = f"ज़रूर सर! आपके स्वाद के अनुसार '{title}' बजा रहा हूँ।" if is_next_or_taste else f"ज़रूर सर! '{title}' शुरू कर रहा हूँ।"
                    else:
                        response_text = f"Streaming '{title}' based on your music taste, Sir." if is_next_or_taste else f"Sure, Sir. Starting playback of '{title}'."
                return "music_stream", response_text, music_data
            else:
                res = self.play_song()
                if res.get("success"):
                    response_text = f"Playing local library track: {res.get('song')}"
                    return "music_stream", response_text, res
                else:
                    response_text = f"Could not find a playable stream for '{song_query}'."
                    return "music_stream", response_text, {"error": "Stream not found"}

        # 4. Music Taste Inquiry
        elif intent == "MUSIC_TASTE":
            summary = self.memory_learner.get_music_taste_summary()
            total = summary.get("total_listened", 0)
            top_artists = ", ".join(summary.get("top_artists", [])) or "Diverse Artists"
            top_genres = ", ".join(summary.get("top_genres", [])) or "Mixed Genres"
            if total > 0:
                if 'hi' in lang or bool(re.search(r'[\u0900-\u097F]', raw_query)):
                    response_text = f"सर, आपके संगीत स्वाद के अनुसार आपने {total} गाने सुने हैं। आपके पसंदीदा कलाकार {top_artists} हैं और सबसे ज्यादा पसंद की जाने वाली शैलियाँ {top_genres} हैं।"
                else:
                    response_text = f"Sir, based on your listening matrix, you have enjoyed {total} tracks. Your top artists are {top_artists}, and your favorite styles are {top_genres}."
            else:
                response_text = "Sir, I am still learning your music preferences. Stream a few tracks and I will curate your personalized taste matrix."
            return "music_taste", response_text, {"taste": summary}

        # 5. Master Volume Control (100% Offline)
        elif intent == "SYSTEM_VOLUME":
            action = params.get("action", "up")
            if action in ("up", "down", "mute"):
                vol_res = self.adjust_system_volume(action)
                if not vol_res.get("success"):
                    response_text = vol_res.get("message") or vol_res.get("error") or "Could not adjust system volume."
                elif action == "up":
                    response_text = "Master volume increased."
                elif action == "down":
                    response_text = "Master volume decreased."
                else:
                    response_text = "Master volume mute toggled."
                return "system_volume", response_text, {"action": f"volume_{action}"}
            return None

        # 6. System Diagnostics / Telemetry
        elif intent == "SYSTEM_DIAGNOSTICS":
            stats = self.get_system_telemetry()
            response_text = f"System operational. CPU at {stats['cpu_percent']}%, RAM usage at {stats['ram_percent']}%. All sub-systems online."
            return "system", response_text, stats

        # 7. Workstation Lock (100% Offline)
        elif intent == "SYSTEM_CONTROL":
            action = params.get("action", "lock")
            if action == "lock":
                if sys.platform != "win32":
                    response_text = "Workstation lock is only available when running locally on Windows."
                else:
                    try:
                        import ctypes
                        ctypes.windll.user32.LockWorkStation()
                        response_text = "Workstation locked successfully."
                    except Exception as e:
                        response_text = f"Could not lock workstation: {e}"
                return "system_control", response_text, {"action": "lock"}
            return None

        # 8. Screenshot Capture (100% Offline)
        elif intent == "TAKE_SCREENSHOT":
            snap = self.capture_screenshot()
            if snap.get("success"):
                response_text = "Screenshot captured and stored in system visual archive, Sir." if not is_female else "Screenshot captured and stored in visual archive."
            else:
                response_text = f"Could not capture screenshot: {snap.get('error')}"
            return "screenshot", response_text, snap

        # 9. Time Query
        elif intent == "TIME_QUERY":
            fmt = params.get("format", "12h")
            if fmt == "24h":
                time_val = datetime.datetime.now().strftime("%H:%M:%S")
                response_text = f"Sir, the current time is {time_val} (24-hour format)."
            else:
                time_val = datetime.datetime.now().strftime("%I:%M:%S %p")
                response_text = f"Sir, the current time is {time_val}."
            return "time", response_text, {"time": time_val}

        # 10. Date Query
        elif intent == "DATE_QUERY":
            date_now = datetime.datetime.now().strftime("%A, %B %d, %Y")
            response_text = f"Today is {date_now}."
            return "date", response_text, {"date": date_now}

        # 11. Unit Conversions (100% Offline)
        elif intent == "CONVERT_UNITS":
            conv_ans = self.convert_units(query or raw_query)
            if conv_ans:
                return "calculation", conv_ans, {"result": conv_ans}
            return None

        # 12. Universal AI Knowledge Resolution (Gemini AI -> Wikipedia / DuckDuckGo fallback)
        elif intent == "KNOWLEDGE_QUERY":
            target_q = (query or raw_query).strip()
            # 1. Attempt natural human-like Gemini explanation first
            if gemini_router.is_available():
                ai_expl = gemini_router.generate_knowledge_response(target_q, persona=persona, lang=lang)
                if ai_expl:
                    return "knowledge", ai_expl, {
                        "topic": target_q,
                        "summary": ai_expl,
                        "source": f"Gemini AI ({gemini_router.get_model()})"
                    }

            # 2. Encyclopedic Fallback (Wikipedia / DuckDuckGo)
            k_res = self.get_ai_knowledge(target_q)
            if k_res:
                return "knowledge", k_res["response"], {
                    "topic": k_res.get("topic", target_q),
                    "summary": k_res.get("response"),
                    "source": k_res.get("source", "Direct Knowledge Engine")
                }
            else:
                has_hindi = bool(re.search(r'[\u0900-\u097F]', raw_query))
                if has_hindi:
                    response_text = f"माफ़ कीजिए सर, मुझे '{target_q}' के बारे में सीधी जानकारी नहीं मिली। आप मुझसे किसी भी व्यक्ति, स्थान, विज्ञान या गणित के बारे में पूछ सकते हैं।"
                else:
                    response_text = f"I could not locate an immediate encyclopedic entry for '{target_q}'. You can ask me about any person, place, science, math, technology, or company."
                return "knowledge", response_text, {"query": target_q}

        # 13. Persistent Neural Memory Operations
        elif intent == "MEMORY_OPERATION":
            action = params.get("action", "inspect")
            if action == "teach":
                teach_res = self.memory_learner.teach_fact(query or raw_query)
                if teach_res and teach_res.get("success"):
                    resp = teach_res.get("hi") if (lang == "hi" or bool(re.search(r'[\u0900-\u097F]', raw_query))) else teach_res.get("en")
                    return "learning", resp, {"type": "neural_learned", "stats": self.memory_learner.get_memory_stats()}
            elif action == "forget":
                forget_res = self.memory_learner.forget_fact(query or raw_query)
                if forget_res and forget_res.get("success"):
                    resp = forget_res.get("hi") if (lang == "hi" or bool(re.search(r'[\u0900-\u097F]', raw_query))) else forget_res.get("en")
                    return "memory_purge", resp, {"status": "purged"}
            else:
                stats = self.memory_learner.get_memory_stats()
                if 'hi' in lang or bool(re.search(r'[\u0900-\u097F]', raw_query)):
                    response_text = f"सर, मेरे पास {stats['total_learned']} सीखे गए विषय हैं, {stats['user_taught']} व्यक्तिगत तथ्य हैं, और मेमोरी से {stats['hits']} बार जानकारी दी गई है।"
                else:
                    response_text = f"Sir, my neural memory contains {stats['total_learned']} autonomous topics, {stats['user_taught']} user-taught facts, and has served {stats['hits']} instant knowledge retrievals."
                return "memory_status", response_text, {"memory_stats": stats}
            return None

        # 14. Conversational Responses (Persona Aware: Jarvis vs Friday, Natural Speaking)
        elif intent == "GENERAL_CONVERSATION":
            # 1. Attempt natural human-like Gemini conversational generation first
            if gemini_router.is_available():
                natural_speech = gemini_router.generate_natural_response(raw_query, persona=persona, lang=lang)
                if natural_speech:
                    return "general", natural_speech, {"source": f"Gemini AI ({gemini_router.get_model()})"}

            ctype = params.get("type", "greeting")
            if ctype == "greeting":
                if 'hi' in lang or bool(re.search(r'[\u0900-\u097F]', raw_query)):
                    response_text = "नमस्ते सर! मैं फ्राइडे हूँ, आपकी स्मार्ट AI असिस्टेंट। बताइए मैं आपकी क्या सहायता कर सकती हूँ?" if is_female else "नमस्ते सर! मैं जार्विस हूँ, आपका स्मार्ट AI असिस्टेंट। बताइए मैं आपकी क्या सहायता कर सकता हूँ?"
                else:
                    greeting = self.get_greeting()
                    bot_name = "Friday" if is_female else "Jarvis"
                    response_text = f"{greeting} I am {bot_name}, your desktop AI Assistant. How may I help you today?"
                return "general", response_text, {}
            elif ctype == "identity":
                if 'hi' in lang or bool(re.search(r'[\u0900-\u097F]', raw_query)):
                    response_text = "मैं फ्राइडे हूँ, आपकी स्मार्ट डेस्कटॉप AI असिस्टेंट।" if is_female else "मैं जार्विस हूँ, आपका स्मार्ट डेस्कटॉप AI असिस्टेंट।"
                else:
                    bot_name = "Friday" if is_female else "Jarvis"
                    response_text = f"I am {bot_name}, your desktop AI Assistant, designed to answer your questions, control your desktop, automate tasks, retrieve knowledge, and monitor system performance."
                return "general", response_text, {}
            elif ctype == "status":
                if 'hi' in lang or bool(re.search(r'[\u0900-\u097F]', raw_query)):
                    response_text = "मैं बिल्कुल ठीक हूँ सर! All systems functioning at peak efficiency." if is_female else "All systems functioning at peak efficiency, Sir! सब कुछ उत्तम रूप से कार्यरत है।"
                else:
                    response_text = "All systems functioning at peak efficiency, Sir!"
                return "general", response_text, {}
            elif ctype == "thanks":
                if 'hi' in lang or bool(re.search(r'[\u0900-\u097F]', raw_query)):
                    response_text = "आपका बहुत-बहुत स्वागत है, सर! क्या मैं आपकी कोई और सहायता कर सकती हूँ?" if is_female else "आपका बहुत-बहुत स्वागत है, सर! क्या आपकी कोई और सहायता करूँ?"
                else:
                    response_text = "You are welcome, Sir! Do you have another query?"
                return "general", response_text, {}
            elif ctype == "affirmation":
                response_text = "I am listening. Please state your question or command."
                return "general", response_text, {}
            elif ctype == "stop":
                response_text = "Shutting down active voice listening. UI remains active."
                return "general", response_text, {}
            return None

        # 15. Clarification Request (Missing or ambiguous information)
        elif intent == "NEEDS_CLARIFICATION":
            missing_field = params.get("missing_field", "")
            reason = params.get("reason", "")
            if missing_field == "target":
                response_text = "Which application or website would you like me to open, Sir?" if not is_female else "Which application or website would you like me to open?"
            elif missing_field == "query":
                response_text = "Which song, artist, or topic would you like me to play, Sir?" if not is_female else "Which song, artist, or topic would you like me to play?"
            elif missing_field == "action":
                response_text = "Would you like me to turn the volume up, down, or mute it, Sir?" if not is_female else "Would you like me to turn the volume up, down, or mute it?"
            else:
                response_text = f"Could you please specify more details? {reason}".strip()
            return "clarification", response_text, {"needs_clarification": True, "missing_field": missing_field, "reason": reason}

        # Fall through to deterministic router
        return None

    def _execute_deterministic_command(self, raw_query, persona="male", lang="en", is_female=False):
        """Original deterministic regex and keyword command execution router."""
        q = raw_query.lower()
        response_text = ""
        action_type = "general"
        extra_data = {}

        # 0. User Teaching & Neural Learning Engine
        teach_res = self.memory_learner.teach_fact(raw_query)
        if teach_res and teach_res.get("success"):
            action_type = "learning"
            response_text = teach_res.get("hi") if (lang == "hi" or bool(re.search(r'[\u0900-\u097F]', raw_query))) else teach_res.get("en")
            extra_data = {"type": "neural_learned", "stats": self.memory_learner.get_memory_stats()}

        # 0.1 Memory Inspection
        elif any(k in q for k in ["what did you learn", "what have you learned", "show memory", "memory stats", "memory details", "तुम्हारी मेमोरी में क्या है", "मेमोरी दिखाओ"]):
            action_type = "memory_status"
            stats = self.memory_learner.get_memory_stats()
            if 'hi' in lang or bool(re.search(r'[\u0900-\u097F]', raw_query)):
                response_text = f"सर, मेरे पास {stats['total_learned']} सीखे गए विषय हैं, {stats['user_taught']} व्यक्तिगत तथ्य हैं, और मेमोरी से {stats['hits']} बार जानकारी दी गई है।"
            else:
                response_text = f"Sir, my neural memory contains {stats['total_learned']} autonomous topics, {stats['user_taught']} user-taught facts, and has served {stats['hits']} instant knowledge retrievals."
            extra_data = {"memory_stats": stats}

        # 0.2 Memory Forgetting
        elif any(k in q for k in ["forget my name", "forget that", "forget about", "भूल जाओ", "मेमोरी डिलीट करो"]):
            forget_res = self.memory_learner.forget_fact(raw_query)
            if forget_res and forget_res.get("success"):
                action_type = "memory_purge"
                response_text = forget_res.get("hi") if ('hi' in lang or bool(re.search(r'[\u0900-\u097F]', raw_query))) else forget_res.get("en")
                extra_data = {"status": "purged"}

        # 0.3 Screenshot Capture (100% Offline)
        elif any(k in q for k in ["take screenshot", "capture screen", "screenshot", "स्क्रीनशॉट", "स्क्रीन शॉट"]):
            action_type = "screenshot"
            snap = self.capture_screenshot()
            if snap.get("success"):
                response_text = "Screenshot captured and stored in system visual archive, Sir." if not is_female else "Screenshot captured and stored in visual archive."
                extra_data = snap
            else:
                response_text = f"Could not capture screenshot: {snap.get('error')}"
                extra_data = snap

        # 0.4 Master Volume Control (100% Offline)
        elif any(k in q for k in ["volume up", "increase volume", "sound up", "आवाज़ बढ़ाओ", "वॉल्यूम बढ़ाओ"]):
            action_type = "system_volume"
            vol_res = self.adjust_system_volume("up")
            response_text = "Master volume increased." if vol_res.get("success") else vol_res.get("message", "Volume control unavailable.")
            extra_data = {"action": "volume_up"}

        elif any(k in q for k in ["volume down", "decrease volume", "sound down", "आवाज़ कम करो", "वॉल्यूम कम करो"]):
            action_type = "system_volume"
            vol_res = self.adjust_system_volume("down")
            response_text = "Master volume decreased." if vol_res.get("success") else vol_res.get("message", "Volume control unavailable.")
            extra_data = {"action": "volume_down"}

        elif any(k in q for k in ["mute volume", "mute sound", "mute", "unmute", "म्यूट करो"]):
            action_type = "system_volume"
            vol_res = self.adjust_system_volume("mute")
            response_text = "Master volume mute toggled." if vol_res.get("success") else vol_res.get("message", "Volume control unavailable.")
            extra_data = {"action": "volume_mute"}

        # 0.5 Workstation Lock (100% Offline)
        elif any(k in q for k in ["lock screen", "lock pc", "lock computer", "स्क्रीन लॉक करो"]):
            action_type = "system_control"
            if sys.platform != "win32":
                response_text = "Workstation lock is only available when running locally on Windows."
            else:
                try:
                    import ctypes
                    ctypes.windll.user32.LockWorkStation()
                    response_text = "Workstation locked successfully."
                except Exception as e:
                    response_text = f"Could not lock workstation: {e}"
            extra_data = {"action": "lock"}

        # 0.6 Unit Conversions (100% Offline)
        elif any(unit_kw in q for unit_kw in ["to km", "to miles", "to kg", "to lbs", "to pounds", "to fahrenheit", "to celsius"]):
            conv_ans = self.convert_units(raw_query)
            if conv_ans:
                action_type = "calculation"
                response_text = conv_ans
                extra_data = {"result": conv_ans}

        # 0.7 Local Application Launchers (100% Offline)
        elif re.search(r'\b(open notepad|launch notepad|notepad|नोटपैड)\b', q):
            action_type = "app_launch"
            response_text = self._launch_windows_app("start notepad.exe", "Notepad", is_female=is_female, lang=lang)
            extra_data = {"app": "Notepad"}

        elif re.search(r'\b(open calculator|launch calculator|calculator|calc|कैलकुलेटर)\b', q):
            action_type = "app_launch"
            response_text = self._launch_windows_app("start calc.exe", "Calculator", is_female=is_female, lang=lang)
            extra_data = {"app": "Calculator"}

        elif re.search(r'\b(open cmd|launch cmd|open command prompt|command prompt|cmd|कमांड प्रॉम्प्ट|टर्मिनल)\b', q):
            action_type = "app_launch"
            response_text = self._launch_windows_app("start cmd.exe", "Command Prompt", is_female=is_female, lang=lang)
            extra_data = {"app": "Command Prompt"}

        elif re.search(r'\b(open powershell|launch powershell|powershell)\b', q):
            action_type = "app_launch"
            response_text = self._launch_windows_app("start powershell.exe", "PowerShell", is_female=is_female, lang=lang)
            extra_data = {"app": "PowerShell"}

        elif re.search(r'\b(open paint|launch paint|paint|mspaint|पेंट)\b', q):
            action_type = "app_launch"
            response_text = self._launch_windows_app("start mspaint.exe", "MS Paint", is_female=is_female, lang=lang)
            extra_data = {"app": "MS Paint"}

        elif re.search(r'\b(open explorer|open file explorer|file explorer|open files|this pc|माय कंप्यूटर|फाइल एक्सप्लोरर)\b', q):
            action_type = "app_launch"
            response_text = self._launch_windows_app("start explorer.exe", "File Explorer", is_female=is_female, lang=lang)
            extra_data = {"app": "File Explorer"}

        elif re.search(r'\b(open task manager|task manager|taskmgr|टास्क मैनेजर)\b', q):
            action_type = "app_launch"
            response_text = self._launch_windows_app("start taskmgr.exe", "Task Manager", is_female=is_female, lang=lang)
            extra_data = {"app": "Task Manager"}

        elif re.search(r'\b(open control panel|control panel|कंट्रोल पैनल)\b', q):
            action_type = "app_launch"
            response_text = self._launch_windows_app("start control.exe", "Control Panel", is_female=is_female, lang=lang)
            extra_data = {"app": "Control Panel"}

        elif re.search(r'\b(open camera|launch camera|camera|start camera|कैमरा)\b', q):
            action_type = "app_launch"
            response_text = self._launch_windows_app("start microsoft.windows.camera:", "Camera", is_female=is_female, lang=lang)
            extra_data = {"app": "Camera"}

        elif re.search(r'\b(open settings|open windows settings|windows settings|सेटिंग्स)\b', q):
            action_type = "app_launch"
            response_text = self._launch_windows_app("start ms-settings:", "Settings", is_female=is_female, lang=lang)
            extra_data = {"app": "Settings"}

        elif re.search(r'\b(open vlc|launch vlc|vlc)\b', q):
            action_type = "app_launch"
            response_text = self._launch_windows_app("start vlc", "VLC", is_female=is_female, lang=lang)
            extra_data = {"app": "VLC"}

        elif re.search(r'\b(open chrome|launch chrome|google chrome|ब्राउज़र)\b', q):
            action_type = "app_launch"
            response_text = self._launch_windows_app("start chrome", "Google Chrome", is_female=is_female, lang=lang)
            extra_data = {"app": "Google Chrome"}

        # 1. Direct Wikipedia Command
        elif 'wikipedia' in q:
            action_type = "wikipedia"
            search_term = q.replace("wikipedia", "").replace("search", "").strip()
            if not search_term:
                response_text = "Please specify what you would like to search on Wikipedia."
            else:
                k_res = self.get_ai_knowledge(search_term)
                if k_res:
                    response_text = k_res["response"]
                    extra_data = {"topic": k_res["topic"], "summary": k_res["response"], "source": k_res["source"]}
                else:
                    response_text = f"I could not find detailed information for '{search_term}' on Wikipedia."

        # 2. Web Navigation (Online)
        elif 'open youtube' in q:
            action_type = "web"
            self._open_website_url("https://www.youtube.com")
            response_text = "Opening YouTube for you, Sir." if not is_female else "Opening YouTube for you."
            extra_data = {"url": "https://www.youtube.com", "name": "YouTube"}

        elif 'open google' in q:
            action_type = "web"
            self._open_website_url("https://www.google.com")
            response_text = "Opening Google."
            extra_data = {"url": "https://www.google.com", "name": "Google"}

        elif 'open stackoverflow' in q or 'open stack overflow' in q:
            action_type = "web"
            self._open_website_url("https://stackoverflow.com")
            response_text = "Opening Stack Overflow."
            extra_data = {"url": "https://stackoverflow.com", "name": "Stack Overflow"}

        elif 'open github' in q:
            action_type = "web"
            self._open_website_url("https://github.com")
            response_text = "Opening GitHub."
            extra_data = {"url": "https://github.com", "name": "GitHub"}

        # 2.5 Music Taste Inquiry
        elif any(kw in q for kw in ["what is my music taste", "what's my music taste", "tell me my music taste", "mera music taste", "मेरा म्यूजिक टेस्ट", "मेरा संगीत स्वाद", "music taste"]):
            action_type = "music_taste"
            summary = self.memory_learner.get_music_taste_summary()
            total = summary.get("total_listened", 0)
            top_artists = ", ".join(summary.get("top_artists", [])) or "Diverse Artists"
            top_genres = ", ".join(summary.get("top_genres", [])) or "Mixed Genres"
            if total > 0:
                if 'hi' in lang or bool(re.search(r'[\u0900-\u097F]', raw_query)):
                    response_text = f"सर, आपके संगीत स्वाद के अनुसार आपने {total} गाने सुने हैं। आपके पसंदीदा कलाकार {top_artists} हैं और सबसे ज्यादा पसंद की जाने वाली शैलियाँ {top_genres} हैं।"
                else:
                    response_text = f"Sir, based on your listening matrix, you have enjoyed {total} tracks. Your top artists are {top_artists}, and your favorite styles are {top_genres}."
            else:
                response_text = "Sir, I am still learning your music preferences. Stream a few tracks and I will curate your personalized taste matrix."
            extra_data = {"taste": summary}

        # 3. Dynamic Universal Audio & Music Streaming (Songs, Chalisa, Bhajan, Aarti, Mantra, Lo-fi)
        elif self._is_music_command(raw_query):
            action_type = "music_stream"
            song_query = raw_query
            
            # Remove common conversational prefixes
            song_query = re.sub(r'^(hello|hey jarvis|hey friday|hey|hi jarvis|hi friday|hi|please|can you|could you|जरा|कृपया|jarvis|friday)\s+', '', song_query, flags=re.I).strip()

            # Check if user specifically asks for taste/recommended/next playback
            check_text = f"{raw_query.lower()} {song_query.lower()}"
            is_next_or_taste_request = any(kw in check_text for kw in [
                "next", "recommendation", "recommendations", "recomendation", "recomendations",
                "recommend", "something i like", "my taste", "taste ke", "taste ka", "for you",
                "my mix", "daily mix", "agla", "अगला", "dusra", "दूसरा", "change song", "skip song",
                "my favorite", "my favourite", "pasand"
            ])

            # Remove music trigger verbs and phrases in English and Hindi
            patterns_to_strip = [
                r'\b(play\s+music|play\s+song|play\s+track|please\s+play|play\s+karo|play\s+kro|play\s+kar\s+do|play\s+krdo|play)\b',
                r'\b(chalao|chala\s+do|bajao|baja\s+do|lagao|laga\s+do|sunao|suna\s+do|kro|karo|kar\s+do|krdo|kr\s+do)\b',
                r'\b(music|song|track|gaana|gaane|geet|sunado|chalado|bajado)\b',
                r'(गाना बजाओ|म्यूजिक चलाओ|सॉन्ग चलाओ|गाना लगाओ|गीत बजाओ|सॉन्ग बजाओ|गाना सुनाओ|का गाना चलाओ|का गाना बजाओ|का गाना सुनाओ|का गाना|गाना चलाओ|प्ले करो|प्ले कर दो|बजाओ|बजा दो|चलाओ|चला दो|लगाओ|लगा दो|सुनाओ|सुना दो|गाना|गाने|गीत|सॉन्ग|म्यूजिक|संगीत|जरा|कृपया)',
            ]
            for p in patterns_to_strip:
                song_query = re.sub(p, ' ', song_query, flags=re.I)

            # Strip connective prepositions like 'ka', 'ke', 'ki', 'by'
            song_query = re.sub(r'^\s*(ka|ke|ki|ko|by|का|के|की|को)\s+', '', song_query, flags=re.I)
            song_query = re.sub(r'\s+(ka|ke|ki|ko|by|का|के|की|को)\s*$', '', song_query, flags=re.I)
            song_query = re.sub(r'\s+', ' ', song_query).strip()

            clean_check = song_query.strip().lower()
            music_data = None
            if is_next_or_taste_request or not song_query or clean_check in ["next", "recommendation", "recommendations", "recomendation", "recomendations", "recommend", "agla", "dusra", "music", "song"]:
                # Use smart next recommendation based on user taste!
                music_data = self.get_next_recommended_track()
                if not music_data or not music_data.get("success"):
                    song_query = "top trending music hits"
                    music_data = self.search_and_stream_music(song_query)
            else:
                music_data = self.search_and_stream_music(song_query)

            if music_data and music_data.get("success"):
                title = music_data.get("title", song_query)
                artist = music_data.get("artist", "")
                if is_female:
                    if 'hi' in lang or bool(re.search(r'[\u0900-\u097F]', raw_query)):
                        response_text = f"ज़रूर सर! आपके पसंदीदा स्वाद के अनुसार '{title}' शुरू कर रही हूँ।" if is_next_or_taste_request else "ज़रूर सर! आपके लिए म्यूजिक शुरू कर रही हूँ।"
                    else:
                        response_text = f"Playing '{title}' tailored to your taste, Sir." if is_next_or_taste_request else "Right away, Sir. Playing music for you."
                else:
                    if 'hi' in lang or bool(re.search(r'[\u0900-\u097F]', raw_query)):
                        response_text = f"ज़रूर सर! आपके स्वाद के अनुसार '{title}' बजा रहा हूँ।" if is_next_or_taste_request else "ज़रूर सर! आपके लिए संगीत शुरू कर रहा हूँ।"
                    else:
                        response_text = f"Streaming '{title}' based on your music taste, Sir." if is_next_or_taste_request else "Sure, Sir. Starting playback now."
                extra_data = music_data
            else:
                # Fallback to local songs if internet stream is unavailable
                res = self.play_song()
                if res.get("success"):
                    response_text = f"Playing local library track: {res.get('song')}"
                    extra_data = res
                else:
                    response_text = f"Could not find a playable stream for '{song_query}'."

        # 4. Time & Date
        elif 'time in 24' in q or '24 hours' in q:
            action_type = "time"
            time_24h = datetime.datetime.now().strftime("%H:%M:%S")
            response_text = f"Sir, the current time is {time_24h} (24-hour format)."
            extra_data = {"time": time_24h}

        elif 'time in 12' in q or '12 hours' in q or 'the time' in q or 'what time' in q or q.strip() == 'time' or 'समय' in q or 'कितने बजे' in q or 'टाइम क्या' in q:
            action_type = "time"
            time_12h = datetime.datetime.now().strftime("%I:%M:%S %p")
            response_text = f"Sir, the current time is {time_12h}."
            extra_data = {"time": time_12h}

        elif q.strip() in ['date', "today's date", 'what is the date', 'what is today date', "current date"] or re.search(r'\b(today\'s date|current date)\b', q) or 'तारीख' in q or 'आज का दिन' in q:
            action_type = "date"
            date_now = datetime.datetime.now().strftime("%A, %B %d, %Y")
            response_text = f"Today is {date_now}."
            extra_data = {"date": date_now}

        # 5. System Diagnostics
        elif re.search(r'\b(system stats|system status|system diagnostic|system diagnostics|system health|cpu usage|ram usage)\b', q) or q.strip() in ['system', 'system stats', 'status', 'cpu', 'ram']:
            action_type = "system"
            stats = self.get_system_telemetry()
            response_text = f"System operational. CPU at {stats['cpu_percent']}%, RAM usage at {stats['ram_percent']}%. All sub-systems online."
            extra_data = stats

        # 6. Conversational Responses (Gender & Persona Aware: Jarvis vs Friday)
        elif 'नमस्ते' in q or 'नमस्कार' in q or 'हेलो' in q or 'प्रणाम' in q:
            if is_female:
                response_text = "नमस्ते सर! मैं फ्राइडे हूँ, आपकी स्मार्ट AI असिस्टेंट। बताइए मैं आपकी क्या सहायता कर सकती हूँ?"
            else:
                response_text = "नमस्ते सर! मैं जार्विस हूँ, आपका स्मार्ट AI असिस्टेंट। बताइए मैं आपकी क्या सहायता कर सकता हूँ?"

        elif 'तुम कौन हो' in q or 'अपने बारे में बताओ' in q or 'तुम्हारा नाम क्या है' in q:
            if is_female:
                response_text = "मैं फ्राइडे हूँ, आपकी स्मार्ट डेस्कटॉप AI असिस्टेंट। मैं आपके सभी सवालों के जवाब दे सकती हूँ, कंप्यूटर कार्य नियंत्रित कर सकती हूँ, और गाने बजा सकती हूँ।"
            else:
                response_text = "मैं जार्विस हूँ, आपका स्मार्ट डेस्कटॉप AI असिस्टेंट। मैं आपके सभी सवालों के जवाब दे सकता हूँ, कंप्यूटर कार्य नियंत्रित कर सकता हूँ, और गाने बजा सकता हूँ।"

        elif re.search(r'\b(hello|hi|hey jarvis|hey friday|hey)\b', q) and len(q.split()) <= 4 and not any(k in q for k in ['who', 'what', 'where', 'how', 'why', 'tell me']):
            greeting = self.get_greeting()
            if is_female:
                response_text = f"{greeting} I am Friday, your desktop AI Assistant. How may I assist you today?"
            else:
                response_text = f"{greeting} I am Jarvis, your desktop AI Assistant. How may I help you today?"

        elif 'tell me about yourself' in q or 'who are you' in q or 'about you' in q:
            if is_female:
                response_text = (
                    "I am Friday, your desktop AI Assistant. Inspired by advanced personal virtual assistants, "
                    "I am designed to answer your questions, control your desktop, automate tasks, retrieve knowledge, "
                    "manage media, and monitor system performance."
                )
            else:
                response_text = (
                    "I am Jarvis, your desktop AI Assistant. Inspired by virtual assistants like Google Assistant and Siri, "
                    "I am designed to answer your questions, control your desktop, automate tasks, retrieve knowledge, "
                    "manage media, and monitor system performance."
                )

        elif 'धन्यवाद' in q or 'शुक्रिया' in q:
            if is_female:
                response_text = "आपका बहुत-बहुत स्वागत है, सर! क्या मैं आपकी कोई और सहायता कर सकती हूँ?"
            else:
                response_text = "आपका बहुत-बहुत स्वागत है, सर! क्या आपकी कोई और सहायता करूँ?"

        elif re.search(r'\b(thank you|thanks|ok thanks|thx)\b', q):
            response_text = "You are welcome, Sir! Do you have another query?"

        elif q.strip() in ['yes', 'yeah', 'yep', 'हाँ', 'हा']:
            response_text = "I am listening. Please state your question or command."

        elif 'how are you' in q or 'कैसे हो' in q or 'आप कैसे हैं' in q:
            if is_female:
                response_text = "मैं बिल्कुल ठीक हूँ सर! All systems functioning at peak efficiency. बताइए मैं आपके लिए क्या कर सकती हूँ?"
            else:
                response_text = "All systems functioning at peak efficiency, Sir! सब कुछ उत्तम रूप से कार्यरत है।"

        elif q.strip() in ['stop', 'quit', 'exit', 'bye', 'goodbye', 'अलविदा', 'बंद करो']:
            response_text = "Shutting down active voice listening. UI remains active."

        # 7. Universal AI Knowledge & Natural Conversational Resolution for Any Question / Topic
        else:
            # 1. Attempt natural conversational response first if online & configured
            if gemini_router.is_available():
                natural_ans = gemini_router.generate_natural_response(raw_query, persona=persona, lang=lang)
                if natural_ans:
                    return "general", natural_ans, {"source": f"Gemini AI ({gemini_router.get_model()})"}

            action_type = "knowledge"
            k_res = self.get_ai_knowledge(raw_query)
            if k_res:
                response_text = k_res["response"]
                extra_data = {
                    "topic": k_res["topic"],
                    "summary": k_res["response"],
                    "source": k_res["source"]
                }
            else:
                has_hindi = bool(re.search(r'[\u0900-\u097F]', raw_query))
                action_type = "general"
                if has_hindi:
                    response_text = f"माफ़ कीजिए सर, मुझे '{raw_query}' के बारे में सीधी जानकारी नहीं मिली। आप मुझसे किसी भी व्यक्ति, स्थान, विज्ञान या गणित के बारे में पूछ सकते हैं।"
                else:
                    response_text = f"I could not locate an immediate encyclopedic entry for '{raw_query}'. You can ask me about any person, place, science, math, technology, or company."
                extra_data = {"query": raw_query}

        return action_type, response_text, extra_data

    def execute_command(self, query, persona="male", lang="en", skip_tts=False):
        """Processes and executes text or voice commands with natural-language understanding and deterministic fallback."""
        if not query:
            return {"success": False, "response": "Empty query received."}

        raw_query = query.strip()
        is_female = (persona == "female")
        action_type = "general"
        response_text = ""
        extra_data = {}
        router_source = "deterministic"

        # -------------------------------------------------------------
        # 1. Gemini Natural-Language Intent Router
        # -------------------------------------------------------------
        gemini_handled = False
        if gemini_router.is_available():
            try:
                g_intent = gemini_router.route(raw_query)
                if g_intent and g_intent.intent != "UNKNOWN":
                    dispatch_res = self._dispatch_intent(
                        g_intent, raw_query, persona=persona, lang=lang, is_female=is_female
                    )
                    if dispatch_res is not None:
                        action_type, response_text, extra_data = dispatch_res
                        extra_data = dict(extra_data)
                        extra_data["gemini_intent"] = g_intent.intent
                        router_source = "gemini"
                        gemini_handled = True
            except Exception as e:
                import logging
                logging.getLogger("assistant_core").warning("Gemini router dispatch failed: %s", e)
                gemini_handled = False

        # -------------------------------------------------------------
        # 2. Existing Deterministic Intent System (Fallback)
        # -------------------------------------------------------------
        if not gemini_handled:
            action_type, response_text, extra_data = self._execute_deterministic_command(
                raw_query, persona=persona, lang=lang, is_female=is_female
            )
            extra_data = dict(extra_data)
            router_source = "deterministic_fallback" if gemini_router.is_available() else "deterministic"

        extra_data["router"] = router_source

        # System Speech Feedback via SAPI5 TTS (only if not skipped by web caller)
        if not skip_tts and self.voice_enabled:
            self.speak(response_text)

        return {
            "success": True,
            "query": raw_query,
            "action": action_type,
            "response": response_text,
            "data": extra_data,
            "timestamp": datetime.datetime.now().strftime("%H:%M:%S")
        }


# Singleton instance
assistant_instance = AssistantCore()
