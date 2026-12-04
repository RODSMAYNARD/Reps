"""Enxuga o prompt v2 do Coach (mesmas regras, menos texto). Saída: data/proposals/coach-system-v3.txt"""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import common
v2 = open(os.path.join(common.PROP, 'coach-system-v2.txt'), encoding='utf-8').read()
sysmsg = ("You are an expert prompt editor. Rewrite the given system prompt of a gym coach to be about 40% shorter (target at most 6,000 characters) WITHOUT dropping any rule or any concrete value (numbers, exercise names, phone numbers like SAMU 192 and CVV 188, button names, JSON field names). "
          "Merge duplicates, use terse imperative sentences, remove examples that repeat a rule, keep the structure (identity, how to answer, actions, time, memory, safety). Keep it in English. Important balance: for pain/injury/chronic conditions the coach must still be helpful for training the unaffected parts when it is clearly safe, and must still build custom workouts normally when the user asks for one and there is no pain or injury; do not make it overcautious. Output ONLY the rewritten prompt text.")
text, u = common.call('claude-sonnet-5-5', sysmsg, v2, max_tokens=6000, tag='coach-prompt-v3')
open(os.path.join(common.PROP, 'coach-system-v3.txt'), 'w', encoding='utf-8').write(text.strip())
print(len(v2), '->', len(text.strip()))
