"""
Voice Handler Module
Handles speech-to-text and text-to-speech functionality for the Savi Support Portal.
"""

import re
import os
import tempfile
import streamlit as st

# ────────────────────────────────────────────────
# Voice Processing Imports
# ────────────────────────────────────────────────
try:
    import speech_recognition as sr
    SPEECH_RECOGNITION_AVAILABLE = True
except ImportError:
    SPEECH_RECOGNITION_AVAILABLE = False

# Try to import TTS engines
TTS_ENGINE = None
try:
    import pyttsx3
    TTS_ENGINE = "pyttsx3"
except ImportError:
    try:
        from gtts import gTTS
        TTS_ENGINE = "gtts"
    except ImportError:
        TTS_ENGINE = None


class VoiceHandler:
    """Handle speech-to-text and text-to-speech functionality."""
    
    def __init__(self):
        self.recognizer = None
        self.mic_available = False
        self.tts_engine = None
        
        if SPEECH_RECOGNITION_AVAILABLE:
            try:
                self.recognizer = sr.Recognizer()
                # Test microphone availability
                try:
                    sr.Microphone.list_microphone_names()
                    self.mic_available = True
                except:
                    self.mic_available = False
                    st.warning("⚠️ No microphone detected. Voice input disabled.")
            except Exception as e:
                st.error(f"Speech recognition initialization error: {str(e)}")
        
        # Initialize TTS if available
        if TTS_ENGINE == "pyttsx3":
            try:
                self.tts_engine = pyttsx3.init()
                self.tts_engine.setProperty('rate', 150)
                self.tts_engine.setProperty('volume', 0.9)
            except:
                self.tts_engine = None
    
    def clean_text_for_display(self, text):
        """Clean text for display by removing corrupted emoji characters."""
        if not text:
            return ""
        
        # Remove corrupted emoji characters - these are typically non-ASCII characters
        # that appear when UTF-8 emojis are incorrectly decoded as Latin-1
        # Keep only ASCII printable characters and common punctuation/emojis that render correctly
        
        # First, remove specific corrupted patterns
        corrupted_patterns = [
            r'[ðŸ]+',  # Common corrupted emoji prefix
            r'[âœ]+',  # Corrupted checkmark patterns
            r'[˜""''‚„]+',  # Smart quotes and similar
            r'[†‡ˆ‰]+',  # Daggers and other symbols
            r'[…]+',  # Ellipsis corruption
            r'[ŠŒŽ]+',  # Corrupted capital letters
            r'[š›œžŸ]+',  # Corrupted lowercase letters
            r'[¡¢£¤¥¦§¨©ª«¬­®¯°±²³´µ¶·¸¹º»¼½¾¿]+',  # Latin-1 symbols
            r'[ÀÁÂÃÄÅÆÇÈÉÊËÌÍÎÏÐÑÒÓÔÕÖ×ØÙÚÛÜÝÞß]+',  # Accented capitals
            r'[àáâãäåæçèéêëìíîïðñòóôõö÷øùúûüýþÿ]+',  # Accented lowercase
            r'[\x80-\x9f]+',  # Control characters range
            r'[€‚ƒ„…†‡ˆ‰Š‹ŒŽ''""•–—˜™š›œžŸ]+',  # Extended Latin corruption
        ]
        
        for pattern in corrupted_patterns:
            text = re.sub(pattern, '', text)

        # Remove markdown artifacts with duplicate phrases (e.g., "** They'll get back to you soon!")
        text = re.sub(r'\*+\s*They\'ll get back to you soon!', '', text, flags=re.IGNORECASE)
        text = re.sub(r'\*+\s*They\'ll get back to you', '', text, flags=re.IGNORECASE)
        
        # Clean up multiple spaces
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        
        # Remove duplicate consecutive sentences (e.g., "They'll get back to you soon! ** They'll get back to you soon!")
        # First, split by sentence endings
        sentences = re.split(r'([.!?]+\s*)', text)
        cleaned_sentences = []
        prev_sentence = None
        
        for i in range(0, len(sentences), 2):
            if i < len(sentences):
                sentence = sentences[i].strip()
                punctuation = sentences[i + 1] if i + 1 < len(sentences) else ''
                
                # Clean the sentence for comparison (remove markdown and special chars)
                sentence_clean = re.sub(r'\*+', '', sentence).strip()
                
                # Only add if it's not a duplicate of the previous sentence
                if sentence_clean and sentence_clean != prev_sentence:
                    cleaned_sentences.append(sentence + punctuation)
                    prev_sentence = sentence_clean
        
        text = ''.join(cleaned_sentences).strip()
        
        # Remove markdown formatting that might interfere with duplicate detection
        text_for_detection = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
        text_for_detection = re.sub(r'\*([^*]+)\*', r'\1', text_for_detection)
        
        # Find all issue IDs mentioned in the text
        issue_ids = re.findall(r'Issue: (I\d{3})', text_for_detection)
        
        if len(issue_ids) > 1:
            # Multiple issue IDs found - this is a duplicate issue
            # Keep only the LAST mention of any issue notification
            # Find the last issue ID
            last_issue_id = issue_ids[-1]
            
            # Split text by issue mentions and keep only content related to the last issue
            # Remove all issue notification sentences except the last one
            parts = re.split(r'(I\'ve (?:notified|forwarded).*?Issue: I\d{3}[^.]*\.)', text)
            
            # Find the last notification sentence
            last_notification = None
            for part in reversed(parts):
                if 'Issue:' in part and last_issue_id in part:
                    last_notification = part
                    break
            
            if last_notification:
                # Remove all notification sentences
                for part in parts:
                    if 'Issue:' in part and part != last_notification:
                        text = text.replace(part, '')
                
                # Clean up extra spaces
                text = re.sub(r'\s+', ' ', text).strip()
        
        # Format the message with proper line breaks and bold for better readability
        # Look for notification patterns and format them
        if "I've notified" in text or "I've forwarded" in text:
            # Split into sections for better formatting
            lines = []
            
            # Find ALL notification sentences (both complete and incomplete)
            # This includes patterns like:
            # - "✅ I've notified ... Issue: I003."
            # - "✅ **I've notified ... - **" (incomplete)
            # - "I've notified ... (#channel)"
            notification_patterns = [
                r"✅\s*\*{0,2}\s*I've (?:notified|forwarded).*?(?:Issue: I\d{3}[^.]*\.|[\-\*]{1,2}\s*(?:\n|$))",
                r"I've (?:notified|forwarded).*?Issue: I\d{3}[^.]*\."
            ]
            
            all_notifications = []
            for pattern in notification_patterns:
                matches = list(re.finditer(pattern, text, re.DOTALL | re.MULTILINE))
                all_notifications.extend(matches)
            
            if all_notifications:
                # Sort by position to get the last one
                all_notifications.sort(key=lambda m: m.start())
                last_notification = all_notifications[-1]
                
                # Use the last (most complete) notification
                notification = last_notification.group(0).strip()
                # Remove any existing markdown/bold
                notification = re.sub(r'\*\*([^*]+)\*\*', r'\1', notification)
                notification = re.sub(r'\*([^*]+)\*', r'\1', notification)
                # Remove trailing dashes or asterisks
                notification = re.sub(r'[\-\*]+\s*$', '', notification).strip()
                lines.append(f"<br><strong>{notification}</strong><br>")
                
                # Remove ALL notification occurrences from text
                for match in all_notifications:
                    text = text.replace(match.group(0), '', 1)
                text = text.strip()
            
            # Find ALL instances of the interactive buttons sentence and keep only one
            buttons_matches = list(re.finditer(r"(They'll respond using.*?Cannot Solve\.)", text))
            if buttons_matches:
                # Use the last match (usually the cleanest one)
                buttons_text = buttons_matches[-1].group(1)
                lines.append(f"<br>{buttons_text}<br>")
                # Remove ALL instances of this sentence
                for match in buttons_matches:
                    text = text.replace(match.group(1), '', 1)
                text = text.strip()
            
            # Find ALL instances of "Want real-time updates" sentence and keep only one
            updates_matches = list(re.finditer(r"(💬.*?responds!)", text))
            if not updates_matches:
                updates_matches = list(re.finditer(r"(📧.*?address\?)", text))
            if updates_matches:
                # Use the last match
                updates_text = updates_matches[-1].group(1)
                # Remove any markdown formatting
                updates_text = re.sub(r'\*([^*]+)\*', r'\1', updates_text)
                lines.append(f"<br>{updates_text}")
                # Remove ALL instances
                for match in updates_matches:
                    text = text.replace(match.group(1), '', 1)
                text = text.strip()
            
            # Add any remaining text at the beginning
            remaining = text.strip()
            if remaining:
                # Remove any leftover issue mentions that aren't part of the main notification
                remaining = re.sub(r'Issue: I\d{3}[^.]*\.?\s*', '', remaining)
                # Remove any stray emojis without context
                remaining = re.sub(r'^\s*[✅📊❌💬📧]+\s*\*\*?\s*', '', remaining)
                remaining = remaining.strip()
                if remaining:
                    lines.insert(0, remaining)
            
            # Join and clean up
            if lines:
                result = "".join(lines)
                # Clean up multiple line breaks
                result = re.sub(r'<br>(\s*<br>)+', '<br><br>', result)
                return result.strip()
        
        return text
    
    def clean_text_for_speech(self, text):
        """Clean text for natural-sounding speech output."""
        if not text:
            return ""
        
        # First, remove HTML tags (like <br>, <strong>)
        text = re.sub(r'<[^>]+>', '', text)
        
        # Remove issue notification sentences (both complete and incomplete)
        text = re.sub(r'✅\s*\*{0,2}\s*I\'ve (?:notified|forwarded).*?(?:Issue: I\d{3}[^.]*\.|[\-\*]{1,2}\s*(?:\n|$))', '', text, flags=re.DOTALL | re.MULTILINE)
        text = re.sub(r'I\'ve (?:notified|forwarded).*?Issue: I\d{3}[^.]*\.', '', text)
        text = re.sub(r'I\'ve (?:notified|forwarded).*?(?:team|support).*?(?:Slack|email).*?[\-\.]', '', text, flags=re.IGNORECASE)
        
        # Remove interactive buttons sentences
        text = re.sub(r'They\'ll respond using interactive buttons:.*?(?:Cannot Solve|solve)\.', '', text, flags=re.IGNORECASE)
        text = re.sub(r'They\'ll respond.*?(?:buttons|button).*?\.', '', text, flags=re.IGNORECASE)
        
        # Remove "Want real-time updates" sentences
        text = re.sub(r'💬\s*Want real-time updates\?.*?(?:responds!|responds\.)', '', text, flags=re.IGNORECASE)
        text = re.sub(r'📧\s*To keep you updated.*?(?:address\?|email\.)', '', text, flags=re.IGNORECASE)
        text = re.sub(r'Want real-time updates\?.*?(?:responds!|responds\.)', '', text, flags=re.IGNORECASE)
        text = re.sub(r'Provide your (?:Slack ID|email).*?(?:responds!|updated!|team responds!)', '', text, flags=re.IGNORECASE)
        
        # Remove ALL standalone asterisks and markdown symbols
        text = re.sub(r'\*+', '', text)
        text = re.sub(r'_+', '', text)
        text = re.sub(r'`+', '', text)
        
        # Remove emojis and special unicode characters
        emoji_pattern = re.compile("["
            u"\U0001F600-\U0001F64F"  # emoticons
            u"\U0001F300-\U0001F5FF"  # symbols & pictographs
            u"\U0001F680-\U0001F6FF"  # transport & map symbols
            u"\U0001F1E0-\U0001F1FF"  # flags (iOS)
            u"\U00002702-\U000027B0"
            u"\U000024C2-\U0001F251"
            u"\U0001F900-\U0001F9FF"  # Supplemental Symbols and Pictographs
            u"\U0001FA70-\U0001FAFF"  # Symbols and Pictographs Extended-A
            "]+", flags=re.UNICODE)
        text = emoji_pattern.sub('', text)
        
        # Remove corrupted emoji characters (like ðŸš€, âœ…, etc.)
        # Match common corrupted UTF-8 sequences that appear when emojis are misencoded
        text = re.sub(r'[ðŸâœ\x80-\xff]+', '', text)
        
        # Remove common visual symbols that shouldn't be spoken
        text = re.sub(r'[✅❌📊💬📧🔄⚠️📋🚨]+', '', text)
        
        # Remove content in parentheses (like "(Issue: I001)", "(#tech-support)")
        text = re.sub(r'\([^)]*\)', '', text)
        
        # Remove hashtags and channel references
        text = re.sub(r'#[\w-]+', '', text)
        text = re.sub(r'@[\w-]+', '', text)
        
        # Remove URLs
        text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', text)
        
        # Replace common abbreviations with full words for better pronunciation
        replacements = {
            'e.g.': 'for example',
            'i.e.': 'that is',
            'etc.': 'et cetera',
            'vs.': 'versus',
            'U.S.': 'United States',
            'ID': 'I D',
        }
        for abbr, full in replacements.items():
            text = text.replace(abbr, full)
        
        # Clean up multiple spaces and newlines
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        
        # Remove leading/trailing punctuation clusters
        text = re.sub(r'^[^\w\s]+|[^\w\s]+$', '', text)
        
        return text
    
    def listen(self, timeout=30, phrase_time_limit=20):
        """Listen for speech and convert to text."""
        if not self.recognizer or not self.mic_available:
            st.warning("🎤 Microphone not available")
            return None
        
        try:
            with sr.Microphone() as source:
                st.info("🎤 Listening... Speak now!")
                
                # Adjust for ambient noise
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                
                # Increase pause threshold to allow longer pauses (default is 0.8)
                self.recognizer.pause_threshold = 1.5
                
                # Listen for audio
                audio = self.recognizer.listen(
                    source, 
                    timeout=timeout,
                    phrase_time_limit=phrase_time_limit
                )
                
                st.success("🎤 Processing speech...")
                
                # Convert speech to text using Google Speech Recognition
                text = self.recognizer.recognize_google(audio)
                
                return text.strip()
                
        except sr.WaitTimeoutError:
            st.info("⏱️ No speech detected (timeout)")
            return None
        except sr.UnknownValueError:
            st.warning("❌ Could not understand audio. Please try again.")
            return None
        except sr.RequestError as e:
            st.error(f"❌ Speech recognition service error: {str(e)}")
            return None
        except Exception as e:
            st.error(f"❌ Listening error: {str(e)}")
            return None
    
    def speak(self, text):
        """Convert text to speech (optional feature)."""
        if not text:
            return None
        
        try:
            # Clean text for natural speech (remove emojis, special chars, etc.)
            clean_text = self.clean_text_for_speech(text)
            
            if not clean_text:
                return None
            
            # Prefer gtts since it returns a file that can be played by Streamlit
            # pyttsx3 tries to play directly but doesn't work well in Streamlit environment
            if TTS_ENGINE == "gtts":
                try:
                    # Use Google TTS (requires internet) - return file path for st.audio()
                    from gtts import gTTS
                    
                    tts = gTTS(text=clean_text, lang='en', slow=False)
                    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
                    tts.save(temp_file.name)
                    
                    # Verify file was created and has content
                    if os.path.exists(temp_file.name) and os.path.getsize(temp_file.name) > 0:
                        return temp_file.name  # Return file path for playback
                    else:
                        return None
                except Exception as e:
                    st.warning(f"⚠️ Google TTS failed: {str(e)}")
                    return None
                    
            elif TTS_ENGINE == "pyttsx3" and self.tts_engine:
                # Use pyttsx3 for offline TTS, but save to file for Streamlit compatibility
                try:
                    # Try to save to file using pyttsx3
                    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
                    temp_path = temp_file.name
                    temp_file.close()
                    
                    self.tts_engine.save_to_file(clean_text, temp_path)
                    self.tts_engine.runAndWait()
                    
                    # Verify file was created
                    if os.path.exists(temp_path) and os.path.getsize(temp_path) > 0:
                        return temp_path
                    else:
                        # File not created or empty, return None
                        return None
                except Exception as e:
                    # If pyttsx3 file saving fails, try fallback to gtts
                    try:
                        from gtts import gTTS
                        tts = gTTS(text=clean_text, lang='en', slow=False)
                        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
                        tts.save(temp_file.name)
                        
                        if os.path.exists(temp_file.name) and os.path.getsize(temp_file.name) > 0:
                            return temp_file.name
                        else:
                            return None
                    except Exception as fallback_e:
                        st.warning(f"⚠️ Text-to-speech failed: {str(e)}")
                        return None
            else:
                return None
        except Exception as e:
            st.warning(f"⚠️ Text-to-speech failed: {str(e)}")
            return None
    
    def transcribe_audio_file(self, audio_file):
        """Transcribe an uploaded audio file to text."""
        if not self.recognizer:
            st.error("Speech recognition not available")
            return None
        
        try:
            # Save uploaded file temporarily
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp_file:
                tmp_file.write(audio_file.read())
                tmp_path = tmp_file.name
            
            # Transcribe
            with sr.AudioFile(tmp_path) as source:
                audio = self.recognizer.record(source)
                text = self.recognizer.recognize_google(audio)
            
            # Clean up
            os.unlink(tmp_path)
            
            return text.strip()
            
        except Exception as e:
            st.error(f"Audio file transcription error: {str(e)}")
            return None
