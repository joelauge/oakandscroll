import os, sys, json, base64, subprocess, urllib.request
KEY = [l.split('=',1)[1].strip() for l in open('/root/.secrets/oakandscroll.env') if l.startswith('GEMINI_API_KEY=')][0]
def tts(text, out, model='gemini-3.8-flash-tts', voice='Kore', style='Read this as a calm, warm product walkthrough narrator: clear, unhurried, friendly and confident, like a premium software tutorial.'):
    body = {"contents":[{"parts":[{"text": f"{style}\n\n{text}"}]}],
            "generationConfig":{"responseModalities":["AUDIO"],"speechConfig":{"voiceConfig":{"prebuiltVoiceConfig":{"voiceName":voice}}}}}
    req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent", data=json.dumps(body).encode(), headers={"Content-Type":"application/json","x-goog-api-key":KEY})
    d = json.load(urllib.request.urlopen(req, timeout=180))
    part = d['candidates'][0]['content']['parts'][0]['inlineData']
    pcm = base64.b64decode(part['data']); mime = part['mimeType']
    rate = int(mime.split('rate=')[1].split(';')[0]) if 'rate=' in mime else 24000
    raw = out + '.pcm'; open(raw,'wb').write(pcm)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-f','s16le','-ar',str(rate),'-ac','1','-i',raw,out], check=True); os.remove(raw)
    return out
if __name__ == '__main__':
    m = sys.argv[1] if len(sys.argv)>1 else 'gemini-3.8-flash-tts'
    print(tts("This is the Debt Payoff Tracker: one file, for Excel or Google Sheets, that plans your payoff and tracks what you actually pay.", f'test-{m}.wav', m))
