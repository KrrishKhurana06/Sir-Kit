#!/usr/bin/env python
"""Fix emoji characters in test_microphone_wakeword.py for Windows compatibility."""
import re

with open('test_microphone_wakeword.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Replace all emoji characters
content = content.replace('✅', '[OK]')
content = content.replace('❌', '[FAIL]')
content = content.replace('⚠️', '[WARN]')

# Fix the error print
content = content.replace('print(f"❌ Error recording: {e}")', 'print(f"[FAIL] Error recording: {e}")')

# Also fix any other emoji that might be present
content = content.replace('🎤', '[MIC]')
content = content.replace('🔊', '[AUDIO]')
content = content.replace('🎧', '[HEADSET]')

with open('test_microphone_wakeword.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done replacing emojis')